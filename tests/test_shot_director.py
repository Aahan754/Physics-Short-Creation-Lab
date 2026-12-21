import pytest
from studio.blender.shot_director import build_shot_plan

def test_shot_plan_is_contiguous_and_explicit():
    scenes=[{"seconds":2,"story_purpose":"hook","camera":{"shot":"wide","move":"push_in","focus":"ball"}},
            {"seconds":1.5,"story_purpose":"reveal","camera":{"shot":"macro","move":"track","focus":"impact"}}]
    plan=build_shot_plan(scenes,fps=24)
    assert plan[0]["frame_start"]==1
    assert plan[0]["frame_end_exclusive"]==plan[1]["frame_start"]
    assert plan[-1]["frame_count"]==36
    assert plan[1]["lens_mm"]==90

def test_shot_plan_rejects_missing_or_guessed_camera_intent():
    with pytest.raises(ValueError,match="explicit camera"): build_shot_plan([{"seconds":1}])
    with pytest.raises(ValueError,match="unsupported camera move"):
        build_shot_plan([{"seconds":1,"camera":{"shot":"wide","move":"cinematic_magic"}}])
