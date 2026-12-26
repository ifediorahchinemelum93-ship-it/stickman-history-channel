# stickman-history-channel

Automated stickman history explainer videos (Shorts and long-form), rendered locally from code.

## Stickman Kino integration

The Stickman Kino engine, CLI, local audio tools, agent skills, documentation, samples, and tests are vendored from [dsauce/stickman-kino](https://github.com/dsauce/stickman-kino) at commit [`d3d665301c0b62f04c885785e6bd6044de0785c6`](https://github.com/dsauce/stickman-kino/commit/d3d665301c0b62f04c885785e6bd6044de0785c6). The upstream MIT license is preserved in `licenses/stickman-kino/LICENSE`; bundled fonts and other notices are listed in `THIRD_PARTY_NOTICES.md`.

### Setup

```bash
npm ci
node bin/stickman.mjs setup
node bin/stickman.mjs doctor
npm test
```

### Episode QA

```bash
node bin/stickman.mjs audio episodes/ep001-the-wheel/short
node bin/stickman.mjs check episodes/ep001-the-wheel/short
node bin/stickman.mjs snapshot episodes/ep001-the-wheel/short
node bin/stickman.mjs render episodes/ep001-the-wheel/short --quality looks --low-memory
```

Generated compositions, audio, snapshots, and renders are ignored by Git. Edit `film.json`, `scenes.js`, and the episode's Markdown sources instead of generated files.

### Optional YouTube upload

The manually dispatched `Render Stickman Episode` workflow renders the selected episode and, when `YOUTUBE_REFRESH_TOKEN` is configured as a repository secret, uploads `renders/short.mp4` as an **unlisted** video. Also configure `YOUTUBE_CLIENT_ID` and `YOUTUBE_CLIENT_SECRET` for an OAuth client whose refresh token has the `https://www.googleapis.com/auth/youtube.upload` scope. Without the refresh-token secret, the upload step is skipped; rendering and QA still run.

The uploader uses only Python's standard library. Validate a local render without credentials or a network request:

```bash
python scripts/upload_youtube.py episodes/ep001-the-wheel/short --dry-run
```

For a real upload, set the three `YOUTUBE_*` credential variables in the environment and run the same command without `--dry-run`. Optional metadata variables are `YOUTUBE_TITLE`, `YOUTUBE_DESCRIPTION`, `YOUTUBE_TAGS`, `YOUTUBE_PRIVACY_STATUS`, `YOUTUBE_CATEGORY_ID`, and `YOUTUBE_MADE_FOR_KIDS` (default `false`). Review the made-for-kids declaration before uploading. Never commit credentials or generated renders.
