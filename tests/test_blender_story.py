import json
from pathlib import Path

import pytest

from studio.blender.story import compile_episode, bounce_peak_heights


FIXTURE = Path(__file__).parents[1] / "studio" / "blender" / "examples" / "bouncing_ball.json"


def test_blender_story_fixture_has_valid_continuous_timeline():
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    plan = compile_episode(payload, fps=24)
    assert plan["total_frames"] == round(plan["total_seconds"] * 24)
    assert plan["scenes"][0]["start_frame"] == 1
    assert plan["scenes"][-1]["end_frame"] == plan["total_frames"] + 1
    assert [s["story_purpose"] for s in plan["scenes"]][0] == "hook"
    assert "reveal" in {s["story_purpose"] for s in plan["scenes"]}
    assert "payoff" in {s["story_purpose"] for s in plan["scenes"]}
    for left, right in zip(plan["scenes"], plan["scenes"][1:]):
        assert left["end_frame"] == right["start_frame"]


def test_blender_story_rejects_missing_story_arc():
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    payload["scenes"] = payload["scenes"][:3]
    payload["scenes"][0]["story_purpose"] = "setup"
    payload["scenes"][1]["story_purpose"] = "experiment"
    payload["scenes"][2]["story_purpose"] = "payoff"
    with pytest.raises(ValueError, match="hook, reveal, and payoff"):
        compile_episode(payload)


def test_blender_story_rejects_invalid_actor_action():
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    payload["scenes"][0]["actors"][0]["action"] = "teleport"
    with pytest.raises(ValueError, match="actor action"):
        compile_episode(payload)


def test_blender_story_rejects_missing_visual_proof():
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    payload["scenes"][2]["visual_proof"] = ""
    with pytest.raises(ValueError, match="narration_line and visual_proof"):
        compile_episode(payload)



def test_rebound_heights_decay_across_story_beats():
    first = bounce_peak_heights(0)
    later = bounce_peak_heights(1)
    next_later = bounce_peak_heights(2)
    assert first == [2.65, 1.85, 1.3, 0.92, 0.66]
    assert all(a > b > c for a, b, c in zip(first, later, next_later))
    assert all(a > b for a, b in zip(first, first[1:]))


def test_rebound_height_retention_must_be_physical_and_finite():
    with pytest.raises(ValueError, match="height_retention"):
        bounce_peak_heights(1, height_retention=0)
    with pytest.raises(ValueError, match="height_retention"):
        bounce_peak_heights(1, height_retention=float("nan"))
    with pytest.raises(ValueError, match="beat_index"):
        bounce_peak_heights(-1)



def test_story_compilation_does_not_mutate_the_input_payload():
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    original = json.loads(json.dumps(payload))
    compile_episode(payload, fps=24)
    assert payload == original


def test_story_rejects_non_finite_actor_coordinates():
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    payload["scenes"][0]["actors"][0]["x"] = float("nan")
    with pytest.raises(ValueError, match="actor position and scale must be finite"):
        compile_episode(payload)


def test_story_rejects_non_finite_prop_coordinates():
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    payload["scenes"][0]["props"][0]["y"] = float("inf")
    with pytest.raises(ValueError, match="prop position must be finite"):
        compile_episode(payload)


def test_episode_physics_parameters_are_carried_to_each_beat():
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    payload["physics"] = {"model": "vertical_bounce", "restitution": 0.84}
    plan = compile_episode(payload, fps=24)
    assert all(scene["physics"]["model"] == "vertical_bounce" for scene in plan["scenes"])
