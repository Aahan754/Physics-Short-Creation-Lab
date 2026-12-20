# Physics Shorts Studio

Cloud-first daily physics Shorts pipeline with agent handoffs, source retrieval, scientific review, persistent duplicate protection, stickman rendering, technical QA, and guarded YouTube upload.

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

The agents are separate model calls coordinated through SQLite messages and artifacts, not continuously running autonomous processes. Scientific review combines retrieved source excerpts with an independent model reviewer; it is not a formal proof system or a guarantee of correctness. The source allowlist is conservative and may reject valid sources outside approved domains. The renderer is a deterministic Pillow/FFmpeg prototype following a monochrome reference style: white portrait canvas, black hand-drawn stick figures, expressive faces, simple action poses, and physics callouts inferred from each scene's visual description. It currently supports basic walk, point, think, jump, and fall poses plus simple gravity, force, motion, bounce, and orbit diagrams; it is not yet a full character-rig or physics simulation engine. The tracked JSON episode ledger is committed to the repository after each run; SQLite cache is only for run-message history. Repository ledger writes are serialized by the workflow concurrency group. Free quotas and runner availability are limited, so a zero-dollar target is not a zero-cost service guarantee.

Publishing remains disabled by default. Do not enable unattended public uploads until multiple complete runs have been manually reviewed.
