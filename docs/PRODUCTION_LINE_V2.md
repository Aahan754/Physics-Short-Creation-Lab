# Production Line V2 — story-first, gate-driven delivery

## Why the line is being redesigned

The earlier prototype treated a successful Blender render as the main milestone. That is not a reliable definition of a finished short. A video can render every frame and still fail because the character is unreadable, the action does not explain the physics, the narration is confusing, or the edit hides the important moment.

V2 treats the short as a small film with explicit editorial, science, animation, sound, and delivery approvals. The expensive render is deliberately placed after a cheap automated preflight.

## The production contract

Every episode is a single source of truth containing:
- one beginner-facing question and one precise learning objective;
- a sourced science explanation, including assumptions and limits;
- one narration master, with each beat linked to an exact excerpt;
- a visual cause-and-effect proof for every explanatory beat;
- stable character roles, props, screen geography, shot size, and motivated camera movement;
- a timed beat plan whose frame ranges are deterministic;
- a review package with the final MP4, contact sheet, narration, subtitles, and machine-readable QA reports.

A beat is not accepted just because it has movement. The viewer must be able to see what changed and why.

## End-to-end line

| Gate | Work | Pass condition | If it fails |
|---|---|---|---|
| G0 — brief | Choose one misconception/question and define the viewer | One sentence learning objective; beginner vocabulary | Rewrite the brief |
| G1 — science | Research the mechanism and verify claims against independent authoritative sources | Claims, sources, assumptions, and limits are recorded | Stop; correct the science |
| G2 — story | Build hook → setup → experiment → reveal → payoff → optional loop | One coherent arc; no unexplained terminology; narration is speakable | Rewrite story before assets |
| G3 — visual proof | Map every narration beat to an observable physical action | A silent viewer can infer the important change from the shot | Redesign the demonstration |
| G4 — previs | Lock cast, prop continuity, screen direction, shot list, and beat timing | Contact sheet/animatic approved before final render | Fix composition/timing |
| G5 — performance | Block poses, anticipation, contact, reaction, follow-through, and holds | Character intent is readable; object motion demonstrates the mechanism | Re-block the acting |
| G6 — camera/edit | Use wide/medium/close/macro shots only when they reveal information | Every move is motivated; no empty frames or confusing cuts | Re-edit shot plan |
| G7 — voice/sound | Generate or record voice, then align captions and effects to actual timing | Speech is clear, natural-paced, and audible; captions do not cover proof | Re-record/re-time |
| G8 — render | Render numbered frames and encode the final vertical master | Correct sequence, resolution, frame rate, streams, duration, and codec | Repair only failed stage |
| G9 — release | Watch the full short and score the actual artifact | Every creative category ≥8/10; human signoff | Hold release; revise |

## Automated checks added in V2

### Preflight (before Blender starts)

The production QA script in preflight mode compiles the actual episode contract and checks:
- the story arc starts with a hook and contains reveal and payoff;
- the master narration has enough substance for a short;
- every scene narration line is an exact excerpt of the master narration;
- every beat includes concrete visual proof, a physics visual, an actor, a teaching prop, and a camera shot/move;
- the story's frame count, timing, and duration are deterministic.

This stage is fast and runs before Blender. Invalid storyboards therefore fail before spending tens of minutes rendering.

### Delivery (after encoding)

Delivery mode checks:
- exact numbered PNG count, file integrity, and proxy-frame dimensions;
- one H.264 video stream plus an audio stream;
- final 1080×1920 dimensions, 24 fps, and duration within tolerance of the storyboard;
- machine-readable production QA records that human review is still required and publishing is not authorized.

The review artifact includes both preflight and delivery reports. A QA pass is technical evidence only; it is not an artistic or scientific approval.

## Creative review rubric

Review the actual MP4 and contact sheet, not just the JSON report. Score each category independently from 1–10:

1. **Stickman identity:** oversized expressive head, simple face, narrow stickman body, clean silhouette, recognizable hair/clothing/accessory; no drift into realistic human anatomy.
2. **Acting:** clear intention, anticipation, contact, weight, reaction, follow-through, and varied timing.
3. **Story:** immediate visual hook, escalating question, understandable experiment, satisfying reveal and payoff.
4. **Physics comprehension:** a complete beginner can explain the cause and effect after one viewing; motion is the explanation, not decoration.
5. **Cinematography:** motivated framing and camera movement, continuity, readable scale, and no dead/empty shots.
6. **World and lighting:** coherent dimensional environment, props with believable contact, controlled highlights/shadows, and consistent visual language.
7. **Voice and edit:** natural delivery, narration/action synchronization, clean sound, and captions that never obscure the demonstration.
8. **Technical finish:** no missing frames, flicker, clipping, broken geometry, audio dropouts, or subtitle timing errors.

Do not average away a weak category. Any score below 8 means the episode is not promoted. If the same failure repeats across episodes, fix the engine rather than patching only the script.

## Reliability and render economics

- Run schema/science/story checks before creating expensive frames.
- Keep renders as individually numbered PNGs so interrupted jobs can resume safely.
- Validate frames before encoding; validate the encoded file after encoding.
- Keep proxy quality explicit: current render frames are 720×1280 and are upscaled to 1080×1920. That is not native 1080p detail.
- Keep the daily 2.5D renderer isolated until the 3D engine has passed several manual reviews.
- Publishing remains disabled. CI must never turn on public uploads.

## Current honest limitations

This V2 change upgrades the workflow gates and catches invalid episodes earlier. It does not magically create a production-grade character rig, hand animation system, facial shape keys, a library of topic-specific environments, physically simulated materials, or human-quality voice acting. Current Blender character motion is procedural and authored. The renderer still needs a full visual quality pass, and the first full-length render must be watched and scored before claiming production readiness.

## Reference principles

The workflow applies general production practices: editorial-first planning, explicit review gates, versioned deliverables, repeatable technical checks, and color/delivery consistency. It studies broad public-facing Ricks Clips storytelling patterns—visual hooks, actions tied to narration, escalating demonstrations, and clear payoffs—without copying characters, voices, scripts, assets, or exact shots. Those are creative references, not substitutes for original science writing or review.
