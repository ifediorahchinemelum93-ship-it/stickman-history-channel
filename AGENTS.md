# Stickman History Channel — Agent Rules

## Engine & Stack
- Use **stickman-kino** (`dsauce/stickman-kino`) as the rendering engine (HyperFrames + paused GSAP timeline + headless Chrome). No paid video APIs or external video models.
- Audio: Use built-in Kokoro TTS narration, procedural music, and synthesized SFX so all audio is royalty-free.
- Deterministic code only: Do **not** use `Math.random()`, live clocks, or network calls inside `scenes.js`.

## Formats
- Every episode folder goes under `episodes/epXXX-short-slug/`.
- **Long-form (`16:9`)**: Inside `long/`, divided into clear 60–90s narrative beats (split into `ch01`, `ch02`, etc. if longer than 6 minutes).
- **Shorts (`9:16`)**: Inside `short/`, 45–58s standalone hook pointing viewers to the full episode.

## Choreography & Pacing Rules
- **Narration drives timing:** Synthesize the voiceover first so clip durations come from real audio, then place animations on words using `sc.cue(...)`.
- **Keep it moving:** Something changes every 2–3 seconds (camera push, blink/nod, prop pop, or text highlight).
- **Clear layout:** Keep text away from character heads and screen edges (rule of thirds in `16:9`; stacked layout in `9:16`).
- **Color meaning:** Use `a1` for conflict/problem, `a2` for turning point/solution, `a3` for outcome/reward.

## Historical Accuracy & QA Gate
- Include a `sources.md` file in each episode folder with at least 2 historical sources for quick fact-checking before publishing.
- Before opening a PR, run `stickman check` (must pass with zero errors) and `stickman snapshot` to inspect the contact sheet for overlapping labels, clipped text, or floating figures.
