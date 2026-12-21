# Blender 3D Stickman Prototype

This is an isolated, manually triggered rendering experiment. It does not replace the production renderer or change the daily publishing pipeline.

## Render

Run the **Blender 3D Stickman Prototype** workflow from the Actions tab. It installs Blender and FFmpeg on a GitHub-hosted runner, renders an original 3D stickman classroom scene, encodes a vertical MP4, and uploads it as an artifact.

The first scene is deliberately a small technical/visual milestone: a recognizable rounded-head stickman, a simple classroom set, a bouncing ball, a reaction gesture, soft studio lighting, and a portrait camera.

## Current limitations

- This is a prototype, not the final reusable character rig or automatic storyboard renderer.
- The first pass uses separate animated mesh parts; a proper reusable armature, richer facial controls, animation blending, camera direction, and story-to-scene compiler come later.
- The workflow is manually triggered and does not publish to YouTube.
- Keep the existing Pillow pipeline intact until the Blender renderer is proven by reviewing actual video output.
