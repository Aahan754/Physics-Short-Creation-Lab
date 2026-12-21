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


## Original creator-informed creative direction

The writer and writer-repair agent now receive a shared creative-direction module
(`studio/creative_direction.py`) based on broad public craft patterns from short-form
science creators. It combines:
- a surprising cold open and a question the viewer wants answered;
- a recurring original character and a coherent miniature world;
- fair physical tests, matched comparisons, visible cause-and-effect, and a delayed reveal;
- motivated camera moves, readable staging, purposeful captions, and a visual payoff or loop;
- beginner-first spoken language and strict scientific accuracy.

Research references that informed the high-level principles:
- Zack D. Films production artist's portfolio discussion of rapid 3D prototyping, character
  animation, compositing, and physics simulation: https://supersets.chrisreillyportfolio.com/zackdfilms.php
- QuirkScience's description of recurring cast, code-drawn frames, and sourced numbers:
  https://youtubesubhub.com/@QuirkScienceTV
- The Action Lab's question → experiment → answer storytelling analysis:
  https://creatorsdigest.beehiiv.com/p/action-lab-shorts-teaching-physics-youtube-tiktok
- Physics Today's short-form creator guidance on hooks and relatable everyday examples:
  https://physicstoday.aip.org/features/tiktok-your-science-how-to-cultivate-a-digital-audience

These are references for general storytelling craft, not templates to clone. The studio does
not use another creator's API, voice, characters, scripts, or copyrighted animation assets.
The existing Gemini API key powers the writing/review calls; no extra creator API key exists
or is required. The current Pillow renderer remains 2.5D, so prompt direction can improve
story planning and staging but cannot turn it into true 3D animation by itself.
