import pytest
from studio.blender.production_qa import validate_story


def plan():
    narration = ("Milo drops the ball. It hits the floor and bounces. Each bounce gets smaller. "
                 "Watch the ball squash. It springs back but loses some energy as sound and heat. "
                 "That is why the next bounce is lower. Milo watches the ball settle. Then he looks back at the spot where it started. The same simple experiment now makes sense. Energy moved into the floor, the sound, and the ball warming slightly during each impact.")
    lines = ["Milo drops the ball.", "It hits the floor and bounces.", "Each bounce gets smaller.",
             "Watch the ball squash.", "It springs back but loses some energy as sound and heat.",
             "That is why the next bounce is lower."]
    return {"narration": narration, "scenes": [
        {"story_purpose": purpose, "narration_line": line,
         "visual_proof": "Milo moves the ball into contact and its visible shape and path change after impact.",
         "actors": [{"role": "milo"}], "props": [{"kind": "ball"}],
         "camera": {"shot": "wide", "move": "track"}}
        for purpose, line in zip(["hook", "setup", "experiment", "escalation", "reveal", "payoff"], lines)]}


def test_complete_narration_linked_story_passes():
    result = validate_story(plan())
    assert result["passed"] and result["scene_count"] == 6


def test_unmapped_narration_fails():
    p = plan(); p["scenes"][2]["narration_line"] = "An unrelated sentence."
    with pytest.raises(ValueError, match="exact excerpt"):
        validate_story(p)


def test_vague_visual_proof_fails():
    p = plan(); p["scenes"][1]["visual_proof"] = "Shows gravity."
    with pytest.raises(ValueError, match="visual proof"):
        validate_story(p)


def test_reveal_and_payoff_are_mandatory():
    p = plan(); p["scenes"][-2]["story_purpose"] = "setup"
    with pytest.raises(ValueError, match="reveal and payoff"):
        validate_story(p)
