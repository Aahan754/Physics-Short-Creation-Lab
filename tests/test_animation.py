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


def test_storyboard_compiles_scene_actions_and_camera_timeline():
    from studio.storyboard import compile_storyboard
    plan = compile_storyboard({"title": "The falling ball", "scenes": [
        {"visual": "A ball falls from a tower", "action": "fall", "seconds": 2, "physics_visual": "gravity", "story_purpose": "hook", "camera": {"shot": "wide", "move": "track"}},
        {"visual": "A scientist compares the fall", "action": "point", "seconds": 3, "physics_visual": "air_resistance", "story_purpose": "reveal", "camera": {"shot": "close", "move": "push_in"}}
    ]}, seconds=5, fps=10)
    assert plan["total_frames"] == 50
    assert plan["scenes"][0]["start_frame"] == 0
    assert plan["scenes"][-1]["end_frame"] == 50
    assert plan["scenes"][0]["physics_visual"] == "gravity"
    assert plan["scenes"][1]["camera"]["move"] == "push_in"
    assert plan["quality"]["distinct_shot_sizes"] == 2


def test_storyboard_keeps_multiple_actor_roles_and_physics_mode():
    from studio.storyboard import normalize_scene
    scene = normalize_scene({"visual": "A student demonstrates a pendulum", "physics_visual": "energy",
        "actors": [{"role": "student", "action": "demonstrate", "emotion": "focused", "x": 0.3},
                   {"role": "teacher", "action": "react", "emotion": "surprised", "x": 0.7}],
        "props": [{"kind": "pendulum", "motion": "swing", "x": 0.6, "y": 0.5}],
        "camera": {"shot": "over_shoulder", "move": "orbit"}}, 0)
    assert [a["role"] for a in scene["actors"]] == ["student", "teacher"]
    assert scene["physics_visual"] == "energy"
    assert scene["camera"]["shot"] == "over_shoulder"


def test_story_renderer_exports_reviewable_storyboard_and_contact_sheet(tmp_path):
    script = {"title": "Physics story", "scenes": [
        {"visual": "A ball falls", "caption": "THE DROP", "seconds": 1, "action": "fall", "physics_visual": "gravity"},
        {"visual": "A scientist reacts", "caption": "THE RESULT", "seconds": 1, "action": "point", "physics_visual": "gravity"},
    ]}
    frames = tmp_path / "frames"
    render_story_frames(script, str(frames), seconds=2, fps=2)
    assert (tmp_path / "storyboard.json").exists()
    assert (tmp_path / "contact-sheet.jpg").exists()


def test_character_color_is_stable_for_role_across_scene_order():
    from studio.storyboard import normalize_scene
    first = normalize_scene({"actors": [{"role": "hero", "action": "run"}]}, 0)
    later = normalize_scene({"actors": [{"role": "witness", "action": "react"}, {"role": "hero", "action": "jump"}]}, 3)
    hero_first = next(a for a in first["actors"] if a["role"] == "hero")
    hero_later = next(a for a in later["actors"] if a["role"] == "hero")
    assert hero_first["color"] == hero_later["color"]
    assert later["camera"]["move"] in {"track", "push_in", "pull_out", "pan", "orbit", "crane", "tilt", "reveal", "follow"}


def test_physics_overlay_is_reserved_for_experiment_and_reveal_beats():
    from studio.animation import should_draw_physics_overlay
    assert should_draw_physics_overlay({"story_purpose": "experiment"})
    assert should_draw_physics_overlay({"story_purpose": "reveal"})
    assert should_draw_physics_overlay({"story_purpose": "payoff"})
    assert not should_draw_physics_overlay({"story_purpose": "hook"})
    assert not should_draw_physics_overlay({"story_purpose": "setup"})
    assert not should_draw_physics_overlay({"story_purpose": "escalation"})
