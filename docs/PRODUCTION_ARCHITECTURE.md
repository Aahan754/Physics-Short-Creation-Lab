# Complete Production System Redesign

Status: target architecture; implementation is deliberately staged.

## North star
Produce original, beginner-first physics Shorts whose story, acting, camera, and physical demonstration work as one coherent film. The current repository has two separate paths: a daily Pillow/FFmpeg renderer and an experimental Blender renderer. They use separate episode representations. The Blender prototype has a narrow procedural rig, authored scene JSON, limited prop/action vocabulary, and no real animatic approval loop. A successful render proves execution, not quality.

The new system has one canonical Episode Package and one stage graph. Renderers become replaceable backends. The daily path remains isolated as a legacy backend until the new path earns promotion. Do not route daily publishing through an unproven renderer.

## Production principles
1. Editorial owns time: every beat and shot is timed in an approved animatic before expensive rendering.
2. One source of truth: science claims, narration, beats, shots, asset references, audio, approvals, and delivery metadata live in one versioned package.
3. Science is a constraint: every teaching claim maps to evidence and a visible demonstration. The visual must not imply a stronger claim than its source supports.
4. Action carries narration: each spoken clause has a visible action, reaction, comparison, or purposeful reveal.
5. Performance before polish: block acting and camera in cheap previews; polish only approved shots.
6. Reuse assets, not scenes: characters, rigs, props, sets, materials and camera rigs are published as versioned assets.
7. Render only approved work: science, story, animatic, layout and blocking gates precede final frames.
8. Technical QA and human QA are separate. Code catches broken files; humans judge clarity, comedy, pacing and comprehension.
9. Fail closed. No final delivery or public upload when a required gate is missing. Publishing remains disabled.
10. Keep provenance: record source URLs, model/provider, prompt/template version, asset versions, render settings and approvals.

## Canonical episode package

The enforced package contract now requires unique source and claim IDs, two distinct HTTPS source domains, explicit caveats, beat-to-claim links, a versioned asset registry, cast/shot asset-version resolution, the hook/reveal/payoff arc, exact narration excerpts, contiguous shot frame ranges, and total frame coverage matching runtime × FPS. These are structural provenance checks, not proof that a source is authoritative or a claim is scientifically correct.

Each episode is one directory with a single manifest. Every stage consumes and updates it; no stage invents a competing storyboard format.

    episode/<episode_id>/
      episode.json
      research/science_brief.md
      research/sources.json
      research/claim_map.json
      editorial/script.md
      editorial/narration.txt
      editorial/storyboard.json
      editorial/animatic.mp4
      editorial/animatic_review.json
      assets/asset_manifest.json
      shots/<shot_id>/shot.json
      shots/<shot_id>/layout.blend
      shots/<shot_id>/blocking.blend
      shots/<shot_id>/preview.mp4
      shots/<shot_id>/final/frames/
      shots/<shot_id>/final/shot.mp4
      audio/voice.wav
      audio/mix.wav
      delivery/master.mp4
      delivery/captions.vtt
      delivery/contact_sheet.jpg
      delivery/technical_qa.json
      delivery/human_review.json
      delivery/provenance.json

Large media belongs in workflow artifacts/object storage, not Git. Git tracks source, contracts, manifests, scripts, tests and small review metadata. Every asset reference uses a stable ID and semantic version; every shot records the exact version it consumed.

Manifest metadata: schema version, episode ID, topic, audience, target runtime, frame rate, delivery profile, science claims/caveats/sources/reviewer decision, narration, beat IDs, shot IDs, approved animatic timing, cast IDs/versions, shot frame ranges/actions/staging/camera/physics model/asset refs, voice identity and rights provenance, gate approvals, master metadata and release authorization.

## Stage graph and hard gates

| Stage | Output | Gate before next stage |
|---|---|---|
| 0 Intake | topic brief, audience, learning objective | one short can teach it |
| 1 Research | source register, claim map, caveats | material claims trace to evidence; conflicts resolved |
| 2 Editorial | hook, misconception, story arc, narration | beginner understands premise; narration is speakable |
| 3 Storyboard | visual proof, acting and shot intent | every narration beat has visible cause/effect or purposeful reaction |
| 4 Animatic | timed boards, scratch voice, rough sound | pacing and comprehension approved without final assets |
| 5 Asset prep | published cast, props, sets, rig versions | asset checks pass; silhouette and style consistent |
| 6 Layout | camera, geography, composition, shot timing | continuity, safe margins and teaching-object visibility approved |
| 7 Blocking | key poses, contact, prop path, camera timing | acting reads in silhouette; demonstration is understandable |
| 8 Animation | refined performance and secondary action | weight, anticipation, follow-through and contact reviewed |
| 9 Sound | approved voice, mix, effects, captions | intelligible, natural, synchronized and rights-cleared |
| 10 Lighting/render | approved look and final shots | render integrity and visual review pass |
| 11 Editorial finish | master, captions, mix, grade | full-film watch and technical QA pass |
| 12 Release | package, metadata, human signoff | explicit release authorization; upload off by default |

A failed gate returns work to the earliest stage that can fix it. Science error returns to research; confusing story to editorial; weak acting to blocking/animation; technical failure to the affected stage. Do not hide creative failures under a generic render retry.

## Editorial: make the lesson a story

1. Cold open: show a surprising physical outcome before explaining it.
2. Question: let Milo or Nova express the natural wrong guess a beginner might make.
3. Attempt: a character tries something with a clear goal.
4. Escalation: the result gets stranger or the first explanation fails.
5. Controlled comparison: isolate the variable; show what changed and what stayed the same.
6. Reveal: make the mechanism visible in one clean shot.
7. Payoff: character reaction plus one plain-language takeaway and optional visual loop.

Every beat records audience question, spoken clause, actor intention, action, reaction, physical object, causal relationship, what changes, shot size/move/focus, and what the viewer should notice. If a beat cannot be described as a visible change, it is not ready for animation.

Beginner-first rules: one core concept per short; define unavoidable terms in ordinary language; prefer concrete objects and comparisons; distinguish simplified models from literal simulation; use labels only to reinforce action; avoid paragraph captions. A viewer should answer what happened, why, and what changed after one watch.

## Character, rig and animation architecture

Keep the original stickman identity: oversized rounded head, very slim torso, separated thin limbs, simple readable face, signature hair/clothes/accessories. Milo and Nova remain consistent. No anime, realistic human proportions or generic toy/chibi bodies.

Rig layers: body controls (root, hips, chest, neck, head, shoulders, elbows, wrists, graphic hands, knees, ankles, feet); face controls (brows, pupils/gaze, eyelids, mouth shapes); secondary controls (hair, hoodie strings, accessories, squash/stretch); reusable actions (idle/listen, walk/run, reach, point, think, brace, push, pull, lift, throw, catch, stumble, fall, recover, celebrate); performance phases (intent, anticipation, key pose, contact, recoil, follow-through, settle, reaction hold); blend logic that preserves planted feet and prop/hand contact. Actions are reusable clips/controls with parameters, not hard-coded per-scene coordinates. Every action has a target and intention.

## Physics demonstration architecture

A physics beat declares a model, not merely a label. It includes the quantity/relationship, controlled and held-constant variables, initial conditions and units, expected result, assumptions, animation mapping from model state to prop transforms, and a visible comparison or measurement. Use deterministic calculations/simulation where useful (projectile trajectory, pendulum period, spring motion, collisions). Use authored curves for acting and stylized secondary motion. Never present an artistic curve as a physically accurate solver. A solver produces state; animation stages it for readability without changing the scientific conclusion.

## Shot production and visual language

Each shot has its own file and explicit inputs/outputs. The shot builder links published assets, applies approved frame range, camera and audio reference, and writes a self-contained package. Wide shots establish geography/compare positions; medium shots show intention/interaction; close shots show reactions; macro shots show contact/mechanisms; overhead views isolate geometry or compare paths. Camera movement is motivated by information: follow the object, reveal a mechanism, connect reaction to cause, or reframe a comparison. Avoid perpetual zoom/orbit. Preserve screen direction and spatial continuity. Keep face and teaching object inside phone-safe areas.

## Rendering and finishing

Work in scene-linear color; record Blender version, render engine, color transform, exposure, samples, resolution and render scale. Use low-cost playblasts for blocking and animatic review; final settings only for approved shots. Render numbered image sequences per shot and validate integrity, exact frame range, resolution and color metadata before encoding. Render shots independently so one failure does not restart the episode. Assemble approved shot versions; mix voice/SFX/music separately; create captions from approved voice timing. Upscaling a proxy is not equivalent to native detail; disclose actual render resolution. Produce contact sheets and shot-level previews automatically.

## Quality system

Automated checks: schema and stage transitions; claim/source references; narration/beat coverage and frame timing; asset IDs/versions; shot overlap/gaps and camera bounds; frame numbering/dimensions/integrity; duplicate/black frames; encode metadata; audio presence/clipping/duration; caption sync; package completeness and provenance.

Human review is mandatory. Score each 1–10 with 8 minimum in every category, not an average: stickman design; acting; story/hook/pacing/payoff; physics correctness and beginner comprehension; visual proof/composition; environment/lighting/materials; camera/edit continuity; voice/sound/captions; originality/rewatch value. Include notes and approve/revise/reject. A contact sheet cannot replace a full-film watch. Motion metrics cannot certify acting or comprehension.

## Reliability and operations

Run tests/preflight before Blender. Render a low-resolution animatic first and get approval before final frames. Cache deterministic work using source hash, asset versions, frame range and render settings. Resume at shot/frame granularity after validating output. Record elapsed time and throughput per shot. Keep render artifacts outside Git. Pin Blender/Python versions and smoke-test exact runtime. Daily schedule creates a candidate package only; it cannot bypass human review or publishing gates.

## Migration plan

A. Contract and preflight: canonical manifest, schema, stage graph, source/claim model, pre-render checks; renderers untouched.
B. Editorial and animatic: convert existing planner output; produce timed board/animatic with scratch voice and explicit approval.
C. Asset/shot architecture: separate reusable assets from shot files; build assembly and compatibility checks.
D. Performance and physics: reusable rig/action library and explicit physics models; validate contact, continuity and causal clarity.
E. Render and finish: independent approved shot rendering, editorial assembly and delivery bundle.
F. Pilot and promotion: make three different-topic pilot Shorts; review every category against 8/10. Only then consider daily production. Keep legacy path for rollback.

## Research basis

This architecture adapts published Blender Studio practices: editorial/previz as the reference point, review/approval, versioned assets, shot files assembled from linked assets, blocking before polish, previews returned to the edit, and final review before delivery. These practices are adapted for a one-person/AI-assisted pipeline.

Ricks Clips is used only for broad observable craft: visual-first hooks, expressive simple characters, dimensional staging, narration-linked action, motivated camera, escalation and payoff. Third-party breakdowns do not prove its private pipeline. We do not copy its characters, scripts, voices, assets or exact shots.

References:
- https://studio.blender.org/tools/overview/design-principles
- https://studio.blender.org/tools/pipeline/workflow
- https://studio.blender.org/tools/artist-guide/pre-production/storyboard
- https://studio.blender.org/tools/artist-guide/shot-production/animation
- https://studio.blender.org/blog/the-story-process-of-singularity/
- https://docs.blender.org/manual/en/latest/video_editing/storyboarding/index.html
- https://support.google.com/youtube/answer/12779649
- https://www.youtube.com/@RicksClips3000
- https://github.com/Nbill27/StyleRicksClipskit

## Honest status

This document defines the target architecture; it does not claim all phases are implemented. The Blender engine remains a procedural prototype and the daily renderer remains separate. The first implementation must add enforceable package contracts and cheap preflight, not merely rename existing code. Production readiness requires a complete pilot cycle and human review.
