import json
from pathlib import Path

import pytest

from studio.blender.story import compile_episode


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
