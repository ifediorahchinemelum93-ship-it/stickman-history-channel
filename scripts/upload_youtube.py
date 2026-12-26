#!/usr/bin/env python3
"""Upload a rendered Stickman episode to YouTube.

The script intentionally uses only the Python standard library so the GitHub
Actions workflow does not need a separate Python dependency install. Credentials
are read from YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, and
YOUTUBE_REFRESH_TOKEN. The refresh token must have the YouTube upload scope.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any
from urllib import error, parse, request

OAUTH_TOKEN_URL = "https://oauth2.googleapis.com/token"
YOUTUBE_UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"
CHUNK_SIZE = 8 * 1024 * 1024  # A multiple of YouTube's 256 KiB chunk unit.
REQUEST_TIMEOUT = 120


class UploadError(RuntimeError):
    """An upload error that is safe to show without a traceback."""


def _error_message(body: bytes) -> str:
    """Extract an API error without echoing credentials or raw response data."""
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return "the service returned an unreadable error response"
    if not isinstance(payload, dict):
        return "the service returned an unexpected error response"
    api_error = payload.get("error")
    if isinstance(api_error, dict):
        message = api_error.get("message") or api_error.get("status")
        if message:
            return str(message)[:500]
    elif isinstance(api_error, str):
        description = payload.get("error_description")
        return str(description or api_error)[:500]
    return "the service rejected the request"


def _send(req: request.Request, label: str) -> tuple[int, Any, bytes]:
    """Send a request, returning HTTP errors for protocol-level handling."""
    try:
        with request.urlopen(req, timeout=REQUEST_TIMEOUT) as response:
            return response.status, response.headers, response.read()
    except error.HTTPError as exc:
        return exc.code, exc.headers, exc.read()
    except error.URLError as exc:
        raise UploadError(f"{label}: network error ({exc.reason})") from None
    except TimeoutError:
        raise UploadError(f"{label}: request timed out") from None


def refresh_access_token(client_id: str, client_secret: str, refresh_token: str) -> str:
    payload = parse.urlencode(
        {
            "client_id": client_id,
            "client_secret": client_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        }
    ).encode("utf-8")
    req = request.Request(
        OAUTH_TOKEN_URL,
        data=payload,
        headers={
            "Accept": "application/json",
            "Content-Type": "application/x-www-form-urlencoded",
        },
        method="POST",
    )
    status, _, body = _send(req, "OAuth token refresh")
    if status != 200:
        raise UploadError(
            f"OAuth token refresh failed (HTTP {status}): {_error_message(body)}"
        )
    try:
        token = json.loads(body.decode("utf-8"))["access_token"]
    except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError):
        raise UploadError("OAuth token refresh returned no access token") from None
    if not isinstance(token, str) or not token:
        raise UploadError("OAuth token refresh returned an invalid access token")
    return token


def _session_url(location: str | None) -> str:
    if not location:
        raise UploadError("YouTube did not return a resumable-upload location")
    parsed = parse.urlsplit(location)
    hostname = parsed.hostname or ""
    if parsed.scheme != "https" or not (
        hostname == "googleapis.com" or hostname.endswith(".googleapis.com")
    ):
        raise UploadError("YouTube returned an invalid resumable-upload location")
    return location


def _video_resource(body: bytes) -> dict[str, Any]:
    try:
        resource = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise UploadError("YouTube returned an invalid video response") from None
    if not isinstance(resource, dict) or not isinstance(resource.get("id"), str):
        raise UploadError("YouTube returned a video response without an ID")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", resource["id"]):
        raise UploadError("YouTube returned an invalid video ID")
    return resource


def start_upload(access_token: str, metadata: dict[str, Any], size: int) -> str:
    query = parse.urlencode({"uploadType": "resumable", "part": "snippet,status"})
    req = request.Request(
        f"{YOUTUBE_UPLOAD_URL}?{query}",
        data=json.dumps(metadata, ensure_ascii=False).encode("utf-8"),
        headers={
            "Accept": "application/json",
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Length": str(size),
            "X-Upload-Content-Type": "video/mp4",
        },
        method="POST",
    )
    status, headers, body = _send(req, "YouTube upload initialization")
    if status not in (200, 201):
        raise UploadError(
            f"YouTube upload initialization failed (HTTP {status}): "
            f"{_error_message(body)}"
        )
    return _session_url(headers.get("Location"))


def _received_offset(headers: Any, fallback: int) -> int:
    range_header = headers.get("Range", "") if headers else ""
    match = re.fullmatch(r"bytes=0-(\d+)", range_header.strip())
    return int(match.group(1)) + 1 if match else fallback


def upload_chunks(
    video_path: Path, access_token: str, session_url: str
) -> dict[str, Any]:
    """Upload in resumable chunks and return the created video resource."""
    size = video_path.stat().st_size
    if size <= 0:
        raise UploadError(f"Rendered video is empty: {video_path}")

    offset = 0
    stalled_requests = 0
    with video_path.open("rb") as video:
        while offset < size:
            video.seek(offset)
            chunk = video.read(CHUNK_SIZE)
            if not chunk:
                raise UploadError("Could not read the rendered video")
            end = offset + len(chunk) - 1
            req = request.Request(
                session_url,
                data=chunk,
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "video/mp4",
                    "Content-Length": str(len(chunk)),
                    "Content-Range": f"bytes {offset}-{end}/{size}",
                },
                method="PUT",
            )
            status, headers, body = _send(req, "YouTube video upload")
            if status in (200, 201):
                if end != size - 1:
                    raise UploadError("YouTube completed the upload before all bytes were sent")
                return _video_resource(body)
            if status == 308:
                # A 308 response can acknowledge only part of a chunk. Resume at
                # the acknowledged offset; if no Range is supplied, resend the
                # same chunk a bounded number of times.
                next_offset = _received_offset(headers, offset)
                if next_offset > size:
                    raise UploadError("YouTube reported an invalid upload offset")
                if next_offset == offset:
                    stalled_requests += 1
                    if stalled_requests > 3:
                        raise UploadError("YouTube made no progress during upload")
                else:
                    stalled_requests = 0
                offset = next_offset
                continue
            if status in (408, 500, 502, 503, 504):
                raise UploadError(
                    f"YouTube upload was interrupted (HTTP {status}); "
                    "rerun the command to start a new upload"
                )
            raise UploadError(
                f"YouTube video upload failed (HTTP {status}): {_error_message(body)}"
            )

    # Some servers acknowledge the final chunk with 308 instead of returning the
    # resource. Ask for the final status using YouTube's resume protocol.
    req = request.Request(
        session_url,
        data=b"",
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "video/mp4",
            "Content-Length": "0",
            "Content-Range": f"bytes */{size}",
        },
        method="PUT",
    )
    status, _, body = _send(req, "YouTube upload status")
    if status in (200, 201):
        return _video_resource(body)
    raise UploadError(f"YouTube upload did not complete (HTTP {status})")


def _boolean_env(name: str, default: bool = False) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    normalized = value.strip().lower()
    if normalized in ("1", "true", "yes", "on"):
        return True
    if normalized in ("0", "false", "no", "off"):
        return False
    raise UploadError(f"{name} must be true or false")


def _read_film_title(episode_path: Path) -> str:
    film_path = episode_path / "film.json"
    if not film_path.is_file():
        return ""
    try:
        film = json.loads(film_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise UploadError(f"Could not read {film_path}: {exc}") from None
    title = film.get("title", "") if isinstance(film, dict) else ""
    return title if isinstance(title, str) else ""


def _metadata(
    episode_path: Path, video_path: Path, args: argparse.Namespace
) -> dict[str, Any]:
    default_title = _read_film_title(episode_path) or video_path.stem
    title = args.title or os.environ.get("YOUTUBE_TITLE") or default_title
    description = args.description or os.environ.get("YOUTUBE_DESCRIPTION") or (
        f"{title}\n\nA code-rendered Stickman history Short. "
        "Sources and editorial notes are included with the episode.\n\n#Shorts"
    )
    tags_value = os.environ.get(
        "YOUTUBE_TAGS", "history,stickman,archaeology,Ljubljana,#Shorts"
    )
    tags = [tag.strip() for tag in tags_value.split(",") if tag.strip()]
    if not title or len(title) > 100 or "<" in title or ">" in title:
        raise UploadError("YouTube title must be 1–100 characters and cannot contain < or >")
    if len(description.encode("utf-8")) > 5000 or "<" in description or ">" in description:
        raise UploadError("YouTube description must be at most 5000 bytes and cannot contain < or >")
    if len(tags) > 15 or sum(len(tag.encode("utf-8")) for tag in tags) > 500:
        raise UploadError("YouTube tags must contain at most 15 tags and 500 bytes")
    return {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": os.environ.get("YOUTUBE_CATEGORY_ID", "27"),
            "defaultLanguage": "en",
        },
        "status": {
            "privacyStatus": args.privacy_status,
            "selfDeclaredMadeForKids": _boolean_env("YOUTUBE_MADE_FOR_KIDS"),
        },
    }


def _credentials() -> tuple[str, str, str]:
    names = ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN")
    values = tuple(os.environ.get(name, "").strip() for name in names)
    missing = [name for name, value in zip(names, values) if not value]
    if missing:
        raise UploadError(
            "Missing YouTube credentials: " + ", ".join(missing) +
            ". Configure the repository secrets or use --dry-run to validate locally."
        )
    return values  # type: ignore[return-value]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode_path", type=Path, help="Episode directory or rendered MP4")
    parser.add_argument("--video", type=Path, help="Override the rendered MP4 path")
    parser.add_argument("--title", help="YouTube title (defaults to film.json title)")
    parser.add_argument("--description", help="YouTube description")
    parser.add_argument(
        "--privacy-status",
        choices=("private", "unlisted", "public"),
        default=os.environ.get("YOUTUBE_PRIVACY_STATUS", "unlisted"),
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="Validate paths and metadata without uploading"
    )
    args = parser.parse_args(argv)

    try:
        supplied_path = args.episode_path.expanduser().resolve()
        episode_path = supplied_path if supplied_path.is_dir() else supplied_path.parent
        if args.video:
            video_path = args.video.expanduser().resolve()
        elif supplied_path.suffix.lower() == ".mp4":
            video_path = supplied_path
        else:
            video_path = supplied_path / "renders" / "short.mp4"
        if not video_path.is_file():
            raise UploadError(f"Rendered video not found: {video_path}")
        metadata = _metadata(episode_path, video_path, args)
        size = video_path.stat().st_size
        if args.dry_run:
            print(f"Video: {video_path}")
            print(f"Size: {size} bytes")
            print(f"Title: {metadata['snippet']['title']}")
            print(f"Privacy: {metadata['status']['privacyStatus']}")
            print("Dry run only; no credentials or network requests used.")
            return 0

        client_id, client_secret, refresh_token = _credentials()
        access_token = refresh_access_token(client_id, client_secret, refresh_token)
        session_url = start_upload(access_token, metadata, size)
        resource = upload_chunks(video_path, access_token, session_url)
        video_id = resource["id"]
        print(f"Uploaded YouTube video: {video_id}")
        print(f"https://www.youtube.com/watch?v={video_id}")
        return 0
    except (UploadError, OSError) as exc:
        print(f"upload_youtube.py: error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
