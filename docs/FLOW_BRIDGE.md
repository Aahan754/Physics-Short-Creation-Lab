# Free, credit-aware Google Flow bridge

## What this is

Google Flow has no published public API. This bridge does not use an API key,
private endpoints, browser cookies, or automated Google sign-in. It prepares
short, shot-specific prompts and a credit plan, then assembles clips you
manually download from Flow.

Google currently documents 50 Flow credits per day for non-subscribers. Costs
depend on model, resolution, and duration; verify the live estimate in Flow
before every generation:
- https://support.google.com/flow/answer/16526234
- https://support.google.com/flow/answer/16352836
- https://support.google.com/flow/answer/16353333

## Credit strategy

The default profile is **Veo 3.1 Lite at 720p**:
- For non-Ultra users, Google currently lists 10 credits per generation.
- It supports 4s, 6s, and 8s clips.
- Ingredients/References-to-Video is currently listed as 8 seconds only.
- Five 8-second reference-led shots fit within the 50-credit daily allowance.

Alternative profiles:
- \`omni_flash_1_2_360p\`: 1 credit/second, 3–10 seconds. Lowest credit use, but visibly softer output.
- \`omni_flash_1_2_720p\`: 3 credits/second, 3–10 seconds. Higher resolution, faster credit burn.

The bridge defaults to Veo 3.1 Lite 720p because character consistency and
usable resolution matter more than maximizing raw seconds. For a zero-cost
preview or longer rough sequence, explicitly select Omni 360p. Google can
change prices and eligibility, so the in-product estimate always wins.

**Prompt length is not what Google bills for video generations.** The prompt
writer is concise to reduce ambiguity and conflicting instructions; credits
are charged per generation according to the selected model, resolution, and
duration. The generated \`credit_plan.json\` is an estimate, not a reservation
or a connection to your live Flow balance.

## 1. Create a scene pack

After the existing pipeline has produced \`output/episode.json\`, run:

    python -m studio.flow_bridge prepare output/episode.json --out output/flow-job

Default: Veo 3.1 Lite 720p, 50 credits/day.

For a lower-credit, lower-resolution pass:

    python -m studio.flow_bridge prepare output/episode.json --out output/flow-job --profile omni_flash_1_2_360p

For Omni at 720p:

    python -m studio.flow_bridge prepare output/episode.json --out output/flow-job --profile omni_flash_1_2_720p

The job directory contains:
- \`FLOW_README.md\` — scene order and credit-saving instructions.
- \`manifest.json\` — shot IDs, durations, and expected clip filenames.
- \`credit_plan.json\` — estimated credits and generation day per shot.
- \`character_bible.md\` — master character reference instructions.
- \`prompts/scene_XX.txt\` — compact prompts focused on one visible action.
- \`reference/\` — keep approved character reference images here.
- \`clips/\` — put downloaded Flow videos here.

## 2. Generate in Flow without wasting credits

1. Open https://flow.google.com/ in Chrome.
2. Create or open one project for the episode.
3. Create the protagonist's master reference image once; approve it before video generation.
4. Reuse the exact same reference image(s) for every shot through Ingredients/References.
5. Generate scenes in the day/scene order printed in \`credit_plan.json\`.
6. Before clicking Generate, verify the selected model, resolution, duration, and displayed credit estimate.
7. Generate one result per shot. Do not request multiple variants unless the first result is unusable.
8. Download each clip and rename it exactly \`scene_01.mp4\`, \`scene_02.mp4\`, etc.
   Put the files in the job's \`clips/\` folder.

Credit discipline:
- Approve the storyboard and reference design before generating video.
- Generate one clear action per shot; avoid combining several unrelated actions.
- Do captions, narration, timing, sound design, and transitions locally after generation.
- If one shot fails visually, revise only that shot's prompt; do not regenerate the entire episode.
- Space requests out if Flow rate-limits generation.
- Google says credits for failed or safety-filtered generations are returned within one hour; refresh Flow and check the balance before retrying.

## 3. Assemble the Short

With narration from the existing pipeline:

    python -m studio.flow_bridge assemble --job output/flow-job --audio output/voice.mp3

Or omit \`--audio\` for a silent visual preview. FFmpeg normalizes the downloaded
clips to 1080x1920 portrait, 30 fps, H.264, trims them to the planned shot
durations, and joins them in storyboard order.

## Safety and quality gates

- No YouTube or other platform uploads.
- No Google credentials or session cookies are stored.
- No private Flow endpoints or browser automation are used.
- Check character identity, anatomy, motion, transitions, narration sync,
  visual clarity, and scientific accuracy manually.
- A successful FFmpeg export is technical validation, not artistic approval.
- Publishing remains disabled until manually approved.
