# Story-first animation studio

## Why the old renderer fell short

The previous renderer drew a character, a prop, a generic background and a camera zoom. Those elements could move independently without advancing the narrated story. The replacement treats every scene as a dramatic beat with an explicit on-screen proof.

## Reference research

The public Ricks Clips reference is used as a study of broad production principles, not as a source of characters, scripts, voice, or shot assets. Independent public analyses describe flat expressive characters staged inside detailed dimensional environments, camera movement that carries the viewer between story moments, a delayed reveal, and narration/captions/sound tied to visible actions. The channel has not publicly confirmed its internal production pipeline.

Useful public research:
- Ricks Clips channel: https://www.youtube.com/@RicksClips3000
- Open style-kit research repository (MIT): https://github.com/Nbill27/StyleRicksClipskit
- Open pipeline research repository (CC BY 4.0): https://github.com/NurMohammadDuari/ricksclips-animation-skill
- Independent format breakdown: https://faceless3d.com/styles/story-shorts

The project does not copy the channel's exact characters, voice, scripts, or assets. It uses original physics stories, original cast designs, and an original procedural renderer.

## Production model

1. Researcher retrieves source material and the existing independent science reviewer approves the factual brief.
2. Writer creates a story arc and 6–8 narration-linked visual beats.
3. Each beat declares its story purpose, exact narration line, visual proof, physics demonstration, actors, props, and camera framing/move.
4. The storyboard compiler normalizes legacy/new scenes and assigns frame-addressable time ranges.
5. The renderer creates a deterministic 2.5D world with environment depth layers, parallax cues, consistent actor roles, physical demonstrations, camera reframing, captions, and moving dissolves.
6. FFmpeg encodes the frames with narration; existing technical QA, duplicate protection, and publishing gates remain authoritative.

## Scene contract

A scene should answer: What changes in the story? Which narration clause is being shown? What object makes that clause visible? What physical relationship is demonstrated? Who acts and who reacts? What camera shot and move direct attention? What changes by the end of the beat?

The scene contract includes story_purpose, narration_line, visual_proof, physics_visual, actors, props, and camera. Actors have stable roles, actions, expressions, positions and scale. Props have a physical motion and position. Camera has a shot size, move and focus. Legacy scenes remain supported through normalization.

## Quality gates and limitations

Automated tests validate scene normalization and frame timing, not artistic quality or scientific truth. A passing render still requires human review of the storyboard/contact sheet and final MP4. The current renderer is a deterministic 2.5D Pillow engine with layered environments and camera reframing; it is not yet a full polygonal 3D/Blender renderer. It adds no paid video service. We will not enable public YouTube publishing until multiple outputs are manually approved.
