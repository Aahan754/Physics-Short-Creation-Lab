from pathlib import Path
from studio.production.contract import load_and_validate
from studio.production.render_plan import build_render_plan
from studio.blender_adapter import canonical_to_story

ROOT = Path(__file__).parents[1]

def _inputs():
    package = load_and_validate(ROOT / "studio/production/examples/bouncing_ball.episode.json")
    return package, build_render_plan(package, "preview")

def test_adapter_preserves_shot_count_and_runtime():
    package, manifest = _inputs()
    story = canonical_to_story(package, manifest)
    assert len(story["scenes"]) == len(manifest["shots"])
    assert sum(scene["seconds"] for scene in story["scenes"]) == package["target_runtime_seconds"]

def test_adapter_maps_physics_callouts():
    package, manifest = _inputs()
    visuals = [scene["physics_visual"] for scene in canonical_to_story(package, manifest)["scenes"]]
    assert "collision" in visuals
    assert "energy" in visuals

def test_adapter_frame_ranges_match_blender_story_contract():
    from studio.blender.story import compile_episode
    package, manifest = _inputs()
    compiled = compile_episode(canonical_to_story(package, manifest), fps=package["fps"])
    assert compiled["total_frames"] == manifest["total_frames"]
    for task, scene in zip(manifest["shots"], compiled["scenes"]):
        assert (scene["start_frame"], scene["end_frame"]) == (task["frame_start"], task["frame_end_exclusive"])
