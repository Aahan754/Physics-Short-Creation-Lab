# Physics Shorts Studio

A cloud-first starter pipeline for generating one short physics explainer video per day, using a small sequence of AI-agent tasks and a procedural stickman renderer.

> **Status: starter project, not a deployed autonomous studio.** The workflow and pipeline need configuration and a successful end-to-end test before unattended use.

## What is included

- Model-provider fallback for Gemini, Groq, and OpenRouter.
- A sequential researcher → writer → critic pipeline, with SQLite run/message logging.
- A procedural vertical-video renderer using Pillow and FFmpeg.
- Optional Edge TTS narration.
- Basic technical video checks and a guarded YouTube Data API uploader.
- A GitHub Actions workflow scheduled daily at 15:00 UTC, plus manual dispatch.

The agent stages are sequential handoffs, not independent agents conversing in real time. The research stage asks a model to provide source URLs but does not retrieve or independently verify those sources. The critic is not a guarantee of scientific accuracy. The renderer is a simple animated stickman prototype, not a full physics simulation or cinematic animation system.

## Run in GitHub Actions

1. Add a repository Actions secret named `GEMINI_API_KEY` (recommended). Optional fallbacks: `GROQ_API_KEY` and `OPENROUTER_API_KEY`.
2. Open **Actions → Daily Physics Short → Run workflow**.
3. When the run finishes, download its `physics-short-<run>` artifact and review the video and QA output.
4. Review the generated script and verify every scientific claim and cited source before publishing.

The scheduled workflow is set for 15:00 UTC daily. GitHub scheduled runs can be delayed, and schedules in public repositories may be disabled after extended repository inactivity. Free compute and model quotas are limited; this is not guaranteed unlimited zero-cost hosting.

## YouTube publishing (disabled by default)

Publishing is intentionally off. The default is `PUBLISH_TO_YOUTUBE=false` and `YOUTUBE_PRIVACY_STATUS=private`.

To test YouTube uploads, configure Google OAuth and add the repository Actions secrets `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, and `YOUTUBE_REFRESH_TOKEN`. Then set the repository Actions variable `PUBLISH_TO_YOUTUBE` to `true`. Keep privacy set to `private` while testing; change it only after reviewing the complete workflow and accepting the risk of public uploads.

Do not put API keys, refresh tokens, or other credentials in source files or commits. Use GitHub Actions secrets.

## Local run

Requirements: Python 3.11+, FFmpeg available on `PATH`.

```bash
pip install -r requirements.txt
cp .env.example .env
# Add at least one model API key to .env
python -m studio
```

Generated files are written to `output/`.

## Before relying on automation

- Run the workflow manually and inspect the complete artifact.
- Add real source retrieval and source-level verification; model-generated URLs are not verified by this starter.
- Improve visual animation, narration timing, caption layout, and content QA.
- Add monitoring and failure notifications.
- Keep YouTube publishing private until the output has been repeatedly reviewed.

## License

MIT. See [LICENSE](LICENSE).
