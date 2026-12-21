# Production Line Standard — Physics Shorts Studio

**Status:** acceptance contract for the Blender production line. The experimental renderer is not promoted to the daily pipeline until it passes these gates and multiple episodes receive human approval.

## Creative target

Create original physics stories with a readable stickman cast in dimensional 3D worlds. Study the craft principles documented in the independent Ricks Clips frame-by-frame style kit: visual-first hooks, character intent, physical action tied to narration, escalating story beats, camera movement that reveals information, and a memorable payoff. Do not copy its characters, scripts, voice, assets, or exact shots. Keep our original Milo/Nova designs and beginner-first science mission.

Research anchors:
- Ricks Clips style-kit study (19 videos / ~33,000 frames, independent research): https://github.com/parthandparthfamily-cloud/ricksclips
- Rulebook and pre-delivery checklist: https://github.com/parthandparthfamily-cloud/ricksclips/blob/main/RULEBOOK.md
- Blender Studio editorial-centric workflow, review/approval and version control: https://studio.blender.org/tools/overview/design-principles
- Blender color-management / linear workflow: https://docs.blender.org/manual/en/4.5/render/color_management.html
- YouTube Shorts delivery requirements: https://support.google.com/youtube/answer/12779649

Competitor-specific motion statistics are diagnostics, not universal creative laws. A physics short must prioritize comprehension over copying any creator's exact pacing.

## End-to-end stages

Every episode is a versioned, immutable package. Never silently overwrite an earlier approved artifact.

1. **Intake / editorial brief:** topic, misconception, everyday relevance, one learning objective, target duration, originality and rights notes; run novelty check against episode ledger.
2. **Research / science brief:** retrieve at least two independent authoritative readable sources. Record URL, publisher, retrieval date, excerpt, supported claim, uncertainty and limits. Separate observation, model, analogy and inference. Science reviewer approves the fact sheet before script generation.
3. **Story / script:** visual cold open → familiar setup → character goal/misconception → failed prediction or escalation → concrete experiment → explanation/reveal in final third → memorable payoff or callback. Narration assumes zero physics knowledge; one new idea at a time; jargon is immediately translated. Every clause must be actable and have an observable consequence.
4. **Visual development / previs:** lock cast IDs, silhouette, costume palette, prop dimensions, set geography and screen direction. Produce beat sheet, camera path and low-cost animatic/contact sheet before full render. Each beat declares story purpose, exact narration excerpt, actor intention, physical setup/action/result, camera motivation and caption-safe area.
5. **Assets / scene assembly:** reuse approved rigs, materials, props, lights and set modules. Maintain character proportions and costume identity. Stage foreground/action/background planes. Keep camera keys inside a camera-safe set volume. Every visual effect must be motivated by an event.
6. **Animation / simulation:** blocking and readable key poses first; then timing, spacing, arcs, anticipation, follow-through, overlap, weight and facial acting. Reactions follow notice → focus → anticipate → react → recover. Prop motion must cause the actor response. Distinguish authored illustrative motion from physical simulation; disclose hand-authored trajectories and validate them against narration.
7. **Cinematography / editorial:** camera movement serves attention, reveal, comparison or spatial understanding. Preserve screen direction, eyelines, geography and prop continuity. Vary shot scale. Use continuous moves where they improve comprehension and cuts when they clarify a real change. Reject empty frames, unexplained crops, blocked faces, clipped props and camera-through-wall paths.
8. **Voice / sound / captions:** conversational, expressive, human-paced narration; audition before approval. Align beats/captions to final recorded voice, not estimated word counts. Captions are concise, high contrast, phone-readable and clear of faces/teaching objects. Maintain music/SFX rights log. Check intelligibility, loudness, true peak, clipping and speech/music balance.
9. **Lighting / render / finishing:** document one color-management configuration. Work scene-linear and use a consistent display transform. Keep proxy and final presets separate. Render numbered image sequences, validate/resume deterministically, log per-shot render settings. Inspect before denoise/upscale; filters cannot repair bad staging or animation. Preserve a high-quality image-sequence master and delivery encode.
10. **Quality control / delivery:** automated gate checks complete numbered frames, image integrity/dimensions, frame rate, duration, H.264, audio and story-to-beat coverage. Motion metrics are diagnostics only; camera drift is not acting. Human review includes a still from every shot and a full watch with sound, at phone size and on headphones. Score story, physics clarity, character acting, staging/camera, world/look, voice/edit and technical delivery. Every category must reach 8/10; never average away a science or comprehension failure.
11. **Release / learning loop:** package MP4, storyboard, narration/subtitles, contact sheet, technical report, source dossier, rights log, render settings, commit SHA and human checklist. Human sign-off required. Publishing stays disabled by default until multiple episodes are approved. After release, log retention, completion, rewatch, comments and comprehension feedback.

## Acceptance gates

| Gate | Required evidence | Failure action |
|---|---|---|
| G0 Research | 2+ independent sources; claim map | Re-research |
| G1 Script | one learning objective; beginner comprehension; story arc | Rewrite |
| G2 Previs | every line mapped to action, proof and camera | Reboard |
| G3 Assets | locked cast, prop and set continuity | Fix assets |
| G4 Animation | readable poses, causality, weight and follow-through | Reanimate |
| G5 Editorial | voice sync, captions, transitions and sound | Re-edit |
| G6 Render | complete frames, stable color, no artifacts | Rerender |
| G7 Technical QA | production_qa.py passes | Block delivery |
| G8 Human review | every creative category ≥8/10 | Revise |
| G9 Release | explicit approval and rights check | Do not publish |

## Current implementation status (honest)

Implemented: research retrieval and fact-checking with a two-source gate; story contract with narration-linked beats and visual proof; experimental Blender renderer; frame numbering/resume; contact sheet; narration; vertical encode; smoke tests; publishing disabled by default.

Still incomplete: a true artist approval/animatic workflow; production-grade character rig and full hand/facial controls; physically based simulation system; native 1080×1920 Blender render preset (current workflow renders 720×1280 internally then upscales); automated artistic/scientific comprehension certification. The Blender renderer is still a procedural prototype. The new deterministic QA is not a substitute for human creative review.

## Local use

After rendering and encoding:

```bash
python3 studio/blender/production_qa.py \
  --storyboard output/storyboard.json \
  --frames output/3d_frames \
  --video output/blender-stickman-prototype.mp4 \
  --report output/production-qa.json
```

A passing report certifies deterministic package/story/technical checks only. It does not approve the episode for publishing.
