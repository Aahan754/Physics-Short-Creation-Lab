# Physics Shorts Studio

Cloud-first daily physics Shorts pipeline with agent handoffs, source retrieval, scientific review, persistent duplicate protection, cinematic story animation, technical QA, and guarded YouTube upload.

## Operating mode

- GitHub Actions schedule: daily at 15:00 UTC.
- Model routing: Gemini, then Groq, then OpenRouter (configured providers only). Gemini defaults to `gemini-3.5-flash-lite`; override with the `GEMINI_MODEL` Actions variable if needed.
- Source verification: retrieves HTTPS source pages from an allowlist of scientific and educational domains before the science-review agent sees evidence.
- Duplicate protection: SHA-256 fingerprint of normalized topic, title, and narration, stored in a tracked JSON ledger committed back to the repository after each run; a serialized workflow prevents concurrent ledger writes. SQLite remains the run-message log.
- Publishing: disabled unless the repository Actions variable PUBLISH_TO_YOUTUBE is explicitly set to true.
- YouTube privacy defaults to private.

## Required setup

Add GEMINI_API_KEY as a GitHub Actions repository secret. The default Gemini model is `gemini-3.5-flash-lite` (configurable with the `GEMINI_MODEL` Actions variable). Optional provider secrets are GROQ_API_KEY and OPENROUTER_API_KEY.

For YouTube upload, add YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, and YOUTUBE_REFRESH_TOKEN as repository secrets, then set PUBLISH_TO_YOUTUBE=true as a repository Actions variable. Keep privacy set to private while validating. Never put credentials in source control or chat.

## Run and inspect

Run Actions → Daily Physics Short → Run workflow. Download the physics-short artifact and inspect episode.json, qa.json, and physics-short.mp4.

## Important limitations

The agents are separate model calls coordinated through SQLite messages and artifacts, not continuously running autonomous processes. Scientific review combines retrieved source excerpts with an independent model reviewer; it is not a formal proof system or a guarantee of correctness. The source allowlist is conservative and may reject valid sources outside approved domains. The renderer is a deterministic, offline Pillow/FFmpeg procedural animation engine. It creates original cartoon characters with articulated action poses, expressive faces, animated props, environment-specific backgrounds (space, lab, city, ocean, desert), motion streaks, physics callouts, camera push-ins, scene progress, and cinematic captions. The writer is prompted to produce a 5–7 beat mini-story with distinct physical actions and a visual payoff. This is a substantial step beyond the original white-canvas stickman prototype, but it is still procedural 2D animation—not a full 3D character rig, generative video model, or physically accurate simulation engine. Review rendered artifacts for visual quality before enabling publishing. The tracked JSON episode ledger is committed to the repository after each run; SQLite cache is only for run-message history. Repository ledger writes are serialized by the workflow concurrency group. Free quotas and runner availability are limited, so a zero-dollar target is not a zero-cost service guarantee.

Publishing remains disabled by default. Do not enable unattended public uploads until multiple complete runs have been manually reviewed.

## Story-first animation studio

The renderer now compiles narration-linked story beats with explicit visual proof, stable actor roles, props, physics demonstrations, camera shot/move instructions, depth layers, parallax cues, and moving dissolves. See [docs/ANIMATION_STUDIO.md](docs/ANIMATION_STUDIO.md). The renderer remains a deterministic 2.5D Pillow engine—not full 3D—and requires manual visual review before publishing.

## Experimental 3D episode engine

A separate Blender-based story renderer is under active development in studio/blender/. It includes an original stickman character bible, a validated beat-to-frame contract, procedural 3D sets/characters/props/camera moves, neural narration, a review contact sheet, and a real Blender runtime smoke test on pull requests. It is intentionally isolated from the daily production renderer until full videos are manually reviewed against the 8/10 quality rubric in studio/blender/ENGINE_DESIGN.md. Do not enable public publishing based on CI success alone.

## Free Google Flow handoff

Google Flow has no published public API, so this project does not use an API key or automate private browser endpoints. The optional free/manual bridge creates compact shot prompts, reuses master character references, estimates daily credits, and assembles clips downloaded from Flow.

The default is Veo 3.1 Lite at 720p (currently 10 credits per generation for non-Ultra users; five shots fit the documented 50-credit free daily allowance). Optional Omni Flash 1.2 profiles trade resolution for credit efficiency. The generated credit plan assigns shots to daily batches and warns that live Flow prices must be checked before each generation.

See [docs/FLOW_BRIDGE.md](docs/FLOW_BRIDGE.md). Start with:

    python -m studio.flow_bridge prepare output/episode.json --out output/flow-job

For the lowest-credit 360p option:

    python -m studio.flow_bridge prepare output/episode.json --out output/flow-job --profile omni_flash_1_2_360p

After manually generating and downloading clips into output/flow-job/clips/, assemble:

    python -m studio.flow_bridge assemble --job output/flow-job --audio output/voice.mp3

This does not publish videos; human review and existing publishing gates remain required.
