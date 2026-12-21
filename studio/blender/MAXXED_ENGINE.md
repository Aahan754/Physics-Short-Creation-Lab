# Maxxed Animation Engine — design and operating contract

## Visual direction

The default character system is an **articulated 2.5D graphic puppet in a real 3D set**. Heads, eyes, brows, mouths, torso, upper/lower arms, hands, upper/lower legs and shoes are independent objects with named controls. The character remains a simple graphic stickman; sets, props, lights and camera remain dimensional.

The legacy full-3D character remains selectable with \`--character-style 3d\` for A/B tests. The default is \`2.5d\`; this is a testable direction, not a claim that it is already proven superior. Review a side-by-side pilot before treating it as permanent.

## Running an episode

\`\`\`bash
blender --background --python studio/blender/episode_scene.py -- \\
  --story studio/blender/examples/bouncing_ball.json \\
  --frames-dir output/frames --width 540 --height 960 --fps 24 --character-style 2.5d
\`\`\`

For the legacy full-3D character, use \`--character-style 3d\`.

Render numbered PNG frames first. Encode only after frame integrity checks and human review of the contact sheet and motion preview.

## Physics models

\`physics_models.py\` is Blender-independent and uses SI units:

- \`free_fall\`: constant-gravity vertical motion, no air resistance, ground clamp.
- \`projectile_motion\`: ideal 2D projectile motion, no air resistance.
- \`bounce_series\`: fixed floor and constant coefficient of restitution; rebound height is \`e²\` times the prior drop height.
- Kinetic energy, gravitational potential energy and impulse calculations.

The bouncing-ball example carries explicit model parameters in episode JSON. Blender stages calculated rebound heights rather than inventing an arbitrary sequence for each beat. Models state assumptions; they are not universal simulation solvers.

## Shot direction

\`shot_director.py\` converts explicit \`camera.shot\` and \`camera.move\` choices into deterministic profiles and frame ranges. It intentionally does not infer camera direction from narration keywords. Missing or unknown intent fails preflight instead of silently selecting a generic move.

## Visual QA

\`\`\`bash
python -m studio.blender.visual_qa --frames-dir output/frames \\
  --width 540 --height 960 --output output/visual-qa.json
\`\`\`

The report checks readability, frame dimensions, portrait orientation, near-duplicate frames and abrupt average-luminance jumps. Warnings require human inspection. A passing report cannot judge acting, staging, visual appeal, scientific comprehension, voice quality or publishability.

## Production rules

1. Approve science and script before animation.
2. Keep the edit and shot list as the timing source of truth.
3. Review character silhouettes and the hardest physical interaction during blocking.
4. Render a low-cost preview and inspect stills from every shot.
5. Watch the entire preview at phone size with audio.
6. Correct visual comprehension before increasing samples or resolution.
7. Render final frames to image sequences; resume only from verified complete PNGs.
8. Keep final approval and publishing separate from technical CI.

## Known limits

- The 2.5D puppet uses separate shallow meshes and transform controls, not a fully weighted production armature, motion-capture retargeter or shape-key facial rig.
- Hand poses are simplified mittens; precise finger contact and complex object manipulation need further rig work.
- Environment construction is still a procedural prototype; curated asset packs and environment templates remain future work.
- Physics models are idealized and must match each lesson's assumptions.
- Automated image metrics cannot certify an entertaining or comprehensible Short.
- The existing daily pipeline and YouTube publishing gate are unchanged. Publishing remains disabled pending manual review of multiple complete episodes.
