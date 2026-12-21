# Blender 3D Stickman Episode Engine

This is a manually triggered, isolated renderer. It does not replace the daily production pipeline or publish to YouTube.

## Run a complete episode

From GitHub Actions, run **Blender 3D Stickman Prototype**. It validates the example story, renders a storyboard-driven 3D episode, creates a neural narration track, encodes a 1080×1920 MP4, and uploads a review package containing the video, contact sheet, storyboard, narration text/audio, and FFprobe metadata.

The episode fixture is at studio/blender/examples/bouncing_ball.json. The renderer consumes the same beat-level concepts as the existing story planner: narration line, visible proof, actors, props, story purpose, camera shot/move/focus, and duration.

## Runtime safety

Pull requests run two gates:
- Python compilation and unit tests for the storyboard contract.
- A real Blender headless smoke render on the runner's installed Blender version, followed by FFmpeg/FFprobe checks.

This catches Blender API/runtime problems before a full-length render is attempted.

## Character and visual direction

- Read `CHARACTER_BIBLE.md` for the locked original designs for Milo and Nova.
- Read `ENGINE_DESIGN.md` for architecture, limitations, and the review rubric.
- The new default is an articulated 2.5D graphic stickman puppet in a real 3D environment. Independent head, face, torso, arm, hand, leg and foot controls preserve the graphic silhouette while enabling acting.
- The legacy fully 3D character remains available with `--character-style 3d` for controlled A/B comparison.
- Do not drift into anime or realistic human proportions.

## Compare character styles

Run the manual **Character Style A-B Preview** workflow in GitHub Actions to render the same 3-second scene with both the articulated 2.5D puppet and the legacy fully 3D character. It uploads MP4 previews, contact sheets and technical QA reports. Use this comparison to choose the visual direction before committing to a longer pilot.

## Maxxed engine modules

- `puppet_2_5d.py`: articulated graphic puppet, layered face and staggered acting.
- `physics_models.py`: deterministic SI-unit free-fall, projectile, bounce, energy and impulse models with explicit assumptions.
- `shot_director.py`: validated camera grammar from explicit shot intent; no narration-keyword guessing.
- `visual_qa.py`: frame integrity, portrait dimensions, duplicate-frame and luminance-jump warnings.
- See `MAXXED_ENGINE.md` for usage, assumptions and limitations.

## Honest limitations

The renderer is an authored procedural 3D system, not a full rigid-body simulator. Physics actions are currently deterministic keyframed demonstrations. It supports up to two character roles and two physical props per beat, with the first episode focused on one continuous bouncing ball. The first reusable rig is a hierarchy of pose controls and mesh parts, not yet a production armature with full hand posing and facial shape keys.

The neural voice is a test voice, not an approved final channel identity. A clean render or passing automated QA is not proof of an 8/10 video. Review the contact sheet and watch the complete MP4. If character acting, physics clarity, story, camera, voice, or technical quality is below 8/10, revise and render again.

The existing Pillow pipeline remains intact. YouTube publishing remains disabled until multiple full episodes have been manually approved.


## Canonical manifest-driven Blender rendering

The separate **Canonical Production Episode (Shot Manifest)** workflow is the first consumer of the canonical production package. It validates the episode and deterministic manifest, translates each editorial beat into the existing Blender story contract, checks that Blender's compiled frame ranges exactly match the manifest, then renders each shot into its own task directory. Each PNG is integrity-checked, and resume mode only reuses complete frames. The old prototype workflow remains unchanged while this integration is validated.

Run the new workflow manually from Actions. Start with the preview profile; final renders at 1080x1920 with higher samples. The uploaded artifact contains the manifest and shot folders. This milestone renders per-shot frame sequences; it does not yet assemble a final MP4, generate approved narration/audio, or certify creative quality. Human review remains mandatory.
