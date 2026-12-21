import copy
import json
from pathlib import Path

import pytest

from studio.blender.production_qa import validate_story


FIXTURE = Path(__file__).parents[1] / "studio" / "blender" / "examples" / "bouncing_ball.json"


def load_story():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_real_episode_passes_preflight():
    result = validate_story(load_story())
    assert result["passed"] is True
    assert result["scene_count"] == 6
    assert result["total_frames"] == 816
    assert result["narration_words"] >= 60
    assert result["publishing_authorized"] is False


def test_preflight_does_not_mutate_story_input():
    payload = load_story()
    before = copy.deepcopy(payload)
    validate_story(payload)
    assert payload == before


def test_rejects_short_narration():
    payload = load_story()
    payload["narration"] = "A ball falls. It bounces."
    with pytest.raises(ValueError, match="at least 60 words"):
        validate_story(payload)


def test_rejects_scene_line_not_in_narration():
    payload = load_story()
    payload["scenes"][0]["narration_line"] = "A completely unrelated line."
    with pytest.raises(ValueError, match="exact excerpt"):
        validate_story(payload)


def test_rejects_vague_visual_proof():
    payload = load_story()
    payload["scenes"][0]["visual_proof"] = "A ball moves."
    with pytest.raises(ValueError, match="visual_proof"):
        validate_story(payload)


def test_rejects_missing_physics_visual():
    payload = load_story()
    payload["scenes"][0]["physics_visual"] = ""
    with pytest.raises(ValueError, match="physics_visual"):
        validate_story(payload)


def test_rejects_missing_camera_move():
    payload = load_story()
    payload["scenes"][0]["camera"]["move"] = ""
    with pytest.raises(ValueError, match="camera shot and motivated move"):
        validate_story(payload)


def test_rejects_missing_teaching_prop():
    payload = load_story()
    payload["scenes"][0]["props"] = []
    with pytest.raises(ValueError, match="at least one actor and one teaching prop"):
        validate_story(payload)


def test_rejects_story_without_hook_reveal_payoff():
    payload = load_story()
    payload["scenes"][0]["story_purpose"] = "setup"
    with pytest.raises(ValueError, match="hook, reveal, and payoff"):
        validate_story(payload)
