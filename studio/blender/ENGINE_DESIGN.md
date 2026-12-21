# 3D Story Engine: Production Plan and 8/10 Review Gate

## What changed

The old Blender prototype was a hard-coded eight-second classroom scene. It was not a video engine. The maxxed direction now defaults to an articulated 2.5D graphic stickman puppet staged in a real 3D world, with the legacy full-3D puppet retained for side-by-side testing. Each canonical shot now carries explicit camera, actor, prop and physics instructions; keyword-based visual guessing is removed. This branch introduces a reusable episode path:

1. **Storyboard contract** — studio/blender/story.py validates story beats, acting, physical props, camera direction, narration links, and the hook/reveal/payoff arc. It allocates exact frame ranges.
2. **Reusable cast** — episode_scene.py builds Milo and Nova from a consistent stickman design system. Characters keep the oversized rounded head, slim capsule limbs, simple face, signature hair, and recognizable clothes/accessories.
3. **Procedural 3D set** — a dimensional classroom/lab set with foreground floor inlays, framed wall details, workbench, window, beveled props, contact shadows, warm key, cool fill, and rim light.
4. **Story-driven performance** — actor actions/emotions drive head, arm, leg, and root animation. The physics prop is continuous across beats. Ball bounce beats include floor contacts, decreasing rebound peaks, and squash-and-stretch.
5. **Camera direction** — each story beat controls shot size, camera move, and focus. Captions are placed in camera space so they remain legible through camera moves.
6. **Render observability and recovery** — Blender renders frames individually, emits throughput and ETA checkpoints, verifies each PNG's dimensions and end marker, and can skip intact frames when `--resume` is used. Persistent render data is enabled where supported.
7. **Post-production** — a neural narration track is generated, the vertical video is encoded to 1080×1920, and the workflow creates a contact sheet plus storyboard/QA metadata for human review. The workflow verifies every expected frame number before encoding.

## Character lock

See CHARACTER_BIBLE.md. Milo is the lead: teal hoodie, charcoal swept hair, orange accent, dark trousers, cream shoes. Nova is the skeptical friend: violet hair, mustard jacket, cyan accent. Both preserve the same graphic stickman proportions. No anime/human-body drift.

## What this is not yet

- It is not a physically simulated rigid-body solver. The first physics motions are deterministic authored curves designed to make the concept readable and repeatable.
- It is not yet a complete Blender armature with production facial shape keys, hand posing, animation blending, or per-topic environment library.
- The first 3D episode is a quality prototype, not an automatic replacement for the daily production renderer.
- The selected neural voice is a test voice. It must be listened to and approved; passing audio-stream QA does not prove natural delivery.
- A successful CI run proves the renderer executed, not that the film is entertaining or scientifically clear.

## 8/10 acceptance rubric

A rendered episode is not promoted to production unless a human review rates each category at least 8/10:

| Category | What an 8/10 looks like |
|---|---|
| Character design | Recognizable original stickman silhouette; distinct costume/hair; readable face and consistent proportions |
| Acting | Anticipation, clear gestures, expressive reactions, weight, follow-through, no robotic synchronized motion |
| Story | Strong opening question, escalating physical events, delayed reveal, memorable payoff/loop |
| Physics teaching | The object demonstrates cause → effect; comparison is fair; viewer with no physics background can explain what changed |
| Cinematography | Purposeful wide/medium/close/macro shots, clean composition, motivated camera movement, continuity |
| World/render | Detailed coherent environment, appealing materials, lighting, depth, contact shadows, no obvious geometry glitches |
| Voice/edit | Natural-paced narration, clean sync, readable captions, intentional pauses and sound design |
| Technical | Stable 1080×1920 export, 24 fps, clean audio, no clipping, missing frames, flicker, or broken transitions |

Any category below 8 means revise the engine/episode and render again. Do not average away a serious failure in physics clarity, voice, or technical quality.

## Safe rollout

The Blender workflow remains manually triggered. The existing daily Pillow renderer and YouTube publishing gate are not switched over by this change. Publishing stays disabled until several full episodes are manually reviewed and approved.


## Cloud render reliability upgrades

The render job no longer relies on Blender's opaque all-at-once animation render call. It writes one explicitly numbered PNG at a time and logs a progress checkpoint every 12 frames with elapsed time, measured render FPS, skipped frames, and an estimated remaining time. A failed or interrupted frame is not counted as complete.

With `--resume`, a frame is reused only when its PNG signature, IHDR dimensions, and IEND trailer match the requested output. Invalid or partial files are removed and rerendered. The workflow then checks that every frame from 0001 through the storyboard's exact expected frame count exists before video encoding. This makes slow renders diagnosable and protects the final MP4 from silently missing frames.

The cloud preset uses four Eevee samples and a two-thirds internal render scale (720×1280 before final upscale). This is still a render-time compromise, not native 1080×1920 detail. Review the first full-resolution render for noise, flicker, and fine-detail loss before promoting it.


## Story continuity and acting refinements

- Bounce peaks decay across successive beats, not just within a single shot. A cut to a new camera angle no longer resets the same ball to its original high rebound. The retention factor is an authored visual parameter and is explicitly not presented as a universal material constant.
- Character performances now include subtle torso compression/release, timed blinks on held beats, and dedicated fall/stumble/pull/celebrate poses. High-alert surprise/fear reactions hold their eyes open.
- These are authored animation curves, not a rigid-body simulation. Any episode-specific physical values still need science review and must agree with the narration.


## Beginner-first physics on screen

The renderer now turns the storyboard's `physics_visual` intent into brief on-screen causal callouts for collision, gravity, and energy-transfer beats. The labels are deliberately short enough for a phone screen and are paired with the corresponding authored motion. They are not a substitute for checking the actual frame composition: the review contact sheet must confirm that callouts do not cover Milo, the object, or subtitles.
