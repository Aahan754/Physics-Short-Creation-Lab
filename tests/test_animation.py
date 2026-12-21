import os

from PIL import Image

from studio.animation import action_kind, render_story_frames, scene_kind


def test_scene_classification_selects_environment_and_action():
    scene = {"visual": "A scientist launches a rocket from a moon base"}
    assert scene_kind(scene) == "space"
    assert action_kind(scene) == "jump"


def test_story_renderer_writes_vertical_animated_frames(tmp_path):
    script = {
        "title": "Why things fall",
        "scenes": [
            {"visual": "A character drops a ball in a science lab", "caption": "THE DROP", "seconds": 1, "action": "fall"},
            {"visual": "The ball bounces and the character reacts", "caption": "THE BOUNCE", "seconds": 1, "action": "jump"},
        ],
    }
    render_story_frames(script, str(tmp_path), seconds=2, fps=2)
    frames = sorted(p for p in os.listdir(tmp_path) if p.endswith(".jpg"))
    assert len(frames) == 4
    with Image.open(tmp_path / frames[0]) as first:
        assert first.size == (720, 1280)
    with Image.open(tmp_path / frames[-1]) as last:
        assert last.size == (720, 1280)


def test_physics_visual_kind_selects_teaching_diagram():
    from studio.animation import physics_visual_kind
    assert physics_visual_kind({"physics_visual": "air_resistance"}) == "air_resistance"
    assert physics_visual_kind({"visual": "A light ray refracts in glass"}) == "refraction"
    assert physics_visual_kind({"visual": "A ball falls under gravity"}) == "gravity"
