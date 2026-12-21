"""Render canonical shot-manifest tasks with the existing Blender scene engine."""
from __future__ import annotations
import argparse, json, os, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "studio" / "blender"))
from studio.production.contract import load_and_validate
from studio.production.render_plan import build_render_plan, validate_render_plan
from studio.blender_adapter import canonical_to_story
from story import compile_episode
import episode_scene as engine

def parse_args():
    raw = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--output", default="output/production-shots")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--dry-run", action="store_true", help="Build and validate the Blender scene without rendering frames")
    return parser.parse_args(raw)

def render_task(scene, task, output_root, resume):
    directory = Path(output_root) / task["output_dir"]
    directory.mkdir(parents=True, exist_ok=True)
    start, end = task["frame_start"], task["frame_end_exclusive"]
    width, height = scene.render.resolution_x, scene.render.resolution_y
    started = time.monotonic()
    rendered = skipped = 0
    print(f"SHOT_START id={task['shot_id']} frames={start}-{end-1} count={end-start}", flush=True)
    for frame in range(start, end):
        path = directory / f"frame_{frame:06d}.png"
        if resume and engine.is_complete_png(str(path), width, height):
            skipped += 1
        else:
            if path.exists(): path.unlink()
            scene.frame_set(frame)
            scene.render.filepath = str(path)
            engine.bpy.ops.render.render(write_still=True)
            if not engine.is_complete_png(str(path), width, height):
                raise RuntimeError(f"Shot {task['shot_id']} frame {frame} failed PNG integrity check")
            rendered += 1
        complete = rendered + skipped
        if complete == end-start or complete % 12 == 0:
            elapsed = max(0.001, time.monotonic()-started)
            rate = rendered/elapsed
            eta = ((end-start)-complete)/rate if rate else float("inf")
            print(f"SHOT_PROGRESS id={task['shot_id']} done={complete}/{end-start} render_fps={rate:.2f} eta_s={eta:.1f}", flush=True)
    print(f"SHOT_DONE id={task['shot_id']} rendered={rendered} skipped={skipped}", flush=True)

def main():
    args = parse_args()
    package = load_and_validate(args.episode)
    with open(args.manifest, encoding="utf-8") as handle: manifest = json.load(handle)
    errors = validate_render_plan(manifest)
    if errors: raise SystemExit("Manifest validation failed: " + "; ".join(errors))
    expected = build_render_plan(package, manifest["profile"])
    if expected["episode_fingerprint_sha256"] != manifest["episode_fingerprint_sha256"]:
        raise SystemExit("Manifest does not belong to the supplied canonical episode")
    if expected["render_plan_sha256"] != manifest["render_plan_sha256"]:
        raise SystemExit("Manifest differs from deterministic plan for this episode")
    config = compile_episode(canonical_to_story(package, manifest), fps=package.get("fps", 24))
    if config["total_frames"] != manifest["total_frames"]:
        raise SystemExit("Blender frame total differs from approved manifest")
    for task, beat in zip(manifest["shots"], config["scenes"]):
        if (beat["start_frame"], beat["end_frame"]) != (task["frame_start"], task["frame_end_exclusive"]):
            raise SystemExit(f"Blender timing differs from manifest for {task['shot_id']}")
    profile = manifest["render_settings"]
    config.update({"width": profile["width"], "height": profile["height"], "fps": profile["fps"],
                   "samples": profile["samples"], "render_scale": profile["render_scale"]})
    os.makedirs(args.output, exist_ok=True)
    scene, camera, hero, nova, materials = engine.set_up_scene(config, args.output)
    prop_groups = []
    for slot in range(max(len(beat["props"]) for beat in config["scenes"])):
        first = next(beat["props"][slot] for beat in config["scenes"] if len(beat["props"]) > slot)
        prop_groups.append(engine.build_physics_prop(materials, str(first.get("kind", "ball")), f"Story prop {slot+1}"))
    nova_aliases = {"nova", "witness", "friend", "skeptic", "sidekick", "support"}
    for index, beat in enumerate(config["scenes"]):
        start, end = beat["start_frame"], beat["end_frame"]-1
        roles = {str(actor.get("role", "milo")).lower() for actor in beat["actors"]}
        has_nova, has_hero = bool(roles & nova_aliases), bool(roles - nova_aliases)
        for rig in (hero, nova):
            active = has_hero if rig is hero else has_nova
            for obj in rig["objects"]:
                obj.hide_render = not active
                obj.keyframe_insert(data_path="hide_render", frame=max(1, start-1))
                obj.hide_render = active
                obj.keyframe_insert(data_path="hide_render", frame=start)
            if active:
                for actor in beat["actors"]:
                    role = str(actor.get("role", "milo")).lower()
                    if (rig is hero and role not in nova_aliases) or (rig is nova and role in nova_aliases):
                        actor_beat = dict(beat); actor_beat["actors"] = [actor]
                        engine.animate_character(rig, actor_beat, start, end, index)
        for slot, (prop_obj, members) in enumerate(prop_groups):
            active = slot < len(beat["props"])
            for member in members:
                member.hide_render = not active
                member.keyframe_insert(data_path="hide_render", frame=max(1, start-1))
                member.hide_render = active
                member.keyframe_insert(data_path="hide_render", frame=start)
            if active:
                prop_beat = dict(beat); prop_beat["props"] = [beat["props"][slot]]
                engine.animate_prop(prop_obj, prop_beat, start, end, index)
                if beat.get("physics_visual") in ("collision", "energy"):
                    engine.add_impact_effects(materials, beat["props"][slot], start, end, index)
        engine.animate_camera(camera, beat, start, end)
        engine.add_caption(camera, beat.get("caption", ""), start, end, materials, index)
        engine.add_physics_callout(camera, beat, start, end, materials, index)
    for obj in engine.bpy.data.objects:
        if obj.animation_data and obj.animation_data.action:
            try:
                for layer in obj.animation_data.action.layers:
                    for strip in layer.strips:
                        for bag in strip.channelbags:
                            for curve in bag.fcurves:
                                for point in curve.keyframe_points: point.interpolation = "BEZIER"
            except (AttributeError, TypeError): pass
    scene.frame_set(1)
    if args.dry_run:
        print("MANIFEST_DRY_RUN_PASS shots={} frames={} profile={}".format(len(manifest["shots"]), manifest["total_frames"], manifest["profile"]), flush=True)
        return
    for task in manifest["shots"]: render_task(scene, task, args.output, args.resume)
    print(f"MANIFEST_RENDER_DONE shots={len(manifest['shots'])} frames={manifest['total_frames']}", flush=True)

if __name__ == "__main__": main()
