# Free Google Flow bridge

## What this is

Google Flow is a creator-facing application, not a public automation API. This
project therefore does not request an API key, call undocumented endpoints,
scrape browser sessions, or automate Google sign-in. The bridge prepares a
scene-by-scene handoff pack and assembles clips that you manually download.

Google's current help documentation says non-subscribers receive 50 Flow credits
per day. Video generation may be unavailable during peak hours, and credit
cost depends on the selected model, resolution, and duration. Check the current
estimate inside Flow before each generation:
- https://support.google.com/flow/answer/16526234
- https://support.google.com/flow/answer/16353333

## 1. Create a scene pack

After the existing pipeline has produced output/episode.json, run:

    python -m studio.flow_bridge prepare output/episode.json --out output/flow-job

The job directory contains:
- FLOW_README.md — generation order and assembly instructions.
- manifest.json — scene IDs, durations, and expected filenames.
- character_bible.md — character continuity notes.
- prompts/scene_XX.txt — one detailed Flow prompt per scene.
- reference/ — put approved character reference images here.
- clips/ — put downloaded Flow videos here.

## 2. Generate in Flow

1. Open https://flow.google.com/ in a supported desktop browser.
2. Create or open a project.
3. Generate original character reference image(s) first.
4. Save approved reference image(s) into the job's reference folder.
5. Open prompts/scene_XX.txt in numerical order.
6. Attach the same character reference image(s) to every shot.
7. Generate one clip per scene, using the stated duration and 9:16 framing.
8. Download each clip and rename it exactly scene_01.mp4, scene_02.mp4, etc.
   Place the clips in the job's clips folder.

The free tier has limits and model costs can change. Prefer the lowest-cost
eligible model and check the displayed credit estimate before generating.
If video generation is unavailable during peak hours, wait for availability;
do not buy credits to continue this zero-dollar workflow.

## 3. Assemble the final Short

To assemble with narration from the existing pipeline:

    python -m studio.flow_bridge assemble --job output/flow-job --audio output/voice.mp3

Or omit --audio for a silent visual preview. FFmpeg normalizes clips to
1080x1920 portrait, 30 fps, H.264, trims them to scene durations, and joins
them in storyboard order.

## Safety and quality gates

- No YouTube or other platform uploads.
- No Google credentials or session cookies are stored.
- No private Flow endpoints or browser automation are used.
- Review character continuity, limbs, motion, scene transitions, narration sync,
  visual clarity, and scientific accuracy manually.
- A successful FFmpeg export is technical validation, not artistic approval.
- Existing publishing gates remain unchanged; public publishing stays disabled.
