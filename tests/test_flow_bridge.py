import json

import pytest

from studio.flow_bridge import (
    FLOW_PROFILES,
    STYLE_LOCK,
    _build_ffmpeg_command,
    _credit_plan,
    _load_script,
    _scene_prompt,
    _scene_seconds,
    assemble_job,
    prepare_job,
)


def sample_episode():
    return {
        "script": {
            "title": "Why balls bounce",
            "narration": "A dropped ball gives energy back to the floor.",
            "scenes": [
                {
                    "seconds": 6, "story_purpose": "hook",
                    "visual": "A curious stick figure drops a red ball.",
                    "visual_proof": "The ball visibly falls toward the floor.",
                    "narration_line": "Watch what happens when the ball hits.",
                    "physics_visual": "The ball accelerates downward under gravity.",
                    "actors": [{"role": "hero", "action": "drop", "emotion": "curious"}],
                    "camera": {"shot": "wide", "move": "push_in", "focus": "ball"},
                },
                {
                    "seconds": 8, "story_purpose": "payoff",
                    "visual": "The ball rebounds while the hero reacts.",
                    "actors": [{"role": "hero", "action": "react", "emotion": "surprised"}],
                    "camera": {"shot": "close", "move": "track", "focus": "rebounding ball"},
                },
            ],
        }
    }


def test_prepare_creates_credit_aware_flow_pack(tmp_path):
    source = tmp_path / "episode.json"
    source.write_text(json.dumps(sample_episode()), encoding="utf-8")
    job = prepare_job(source, tmp_path / "flow")
    manifest = json.loads((job / "manifest.json").read_text())
    credit_plan = json.loads((job / "credit_plan.json").read_text())
    assert manifest["provider"] == "google_flow_manual"
    assert manifest["api_mode"] is False
    assert manifest["flow_profile"] == "veo_3_1_lite_720p"
    assert manifest["flow_resolution"] == "720p"
    assert manifest["scene_count"] == 2
    assert manifest["estimated_credits"] == 20
    assert manifest["estimated_generation_days"] == 1
    assert credit_plan["daily_credit_budget"] == 50
    assert (job / "prompts" / "scene_01.txt").is_file()
    assert (job / "prompts" / "scene_02.txt").is_file()
    assert (job / "character_bible.md").is_file()
    assert (job / "FLOW_README.md").is_file()
    assert manifest["publishing_authorized"] is False


def test_scene_prompt_is_concise_and_action_specific():
    prompt = _scene_prompt(sample_episode()["script"]["scenes"][0], 1, 2, "Test")
    assert STYLE_LOCK in prompt
    assert "A curious stick figure drops a red ball." in prompt
    assert "The ball visibly falls toward the floor." in prompt
    assert "9:16" in prompt
    assert "No text" in prompt
    assert len(prompt.split()) < 150


def test_free_veo_lite_duration_rounds_to_supported_lengths():
    assert _scene_seconds({"seconds": 5}) == 4
    assert _scene_seconds({"seconds": 7}) == 6
    assert _scene_seconds({"seconds": 9}) == 8


def test_credit_profiles_match_published_rates():
    assert _credit_plan([{"seconds": 8}] * 5, "veo_3_1_lite_720p", 50)["estimated_total_credits"] == 50
    assert _credit_plan([{"seconds": 10}] * 5, "omni_flash_1_2_360p", 50)["estimated_total_credits"] == 50
    assert _credit_plan([{"seconds": 5}] * 3, "omni_flash_1_2_720p", 50)["estimated_total_credits"] == 45
    assert set(FLOW_PROFILES) == {
        "veo_3_1_lite_720p",
        "omni_flash_1_2_360p",
        "omni_flash_1_2_720p",
    }


def test_credit_plan_splits_scenes_across_daily_budgets():
    plan = _credit_plan([{"seconds": 8}] * 6, "veo_3_1_lite_720p", 50)
    assert [scene["generation_day"] for scene in plan["scenes"]] == [1, 1, 1, 1, 1, 2]
    assert plan["estimated_generation_days"] == 2
    assert plan["estimated_total_credits"] == 60


def test_credit_plan_rejects_invalid_budget_and_profile():
    with pytest.raises(ValueError, match="positive"):
        _credit_plan([{"seconds": 4}], "veo_3_1_lite_720p", 0)
    with pytest.raises(ValueError, match="Unknown Flow profile"):
        _credit_plan([{"seconds": 4}], "made_up_model", 50)


@pytest.mark.parametrize("payload", [[], {"script": []}, {"script": {"scenes": []}}])
def test_invalid_episode_fails_closed(tmp_path, payload):
    source = tmp_path / "bad.json"
    source.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError):
        _load_script(source)


def test_prepare_caps_scene_count(tmp_path):
    source = tmp_path / "too-many.json"
    payload = sample_episode()
    payload["script"]["scenes"] = [{}] * 31
    source.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="30 scenes"):
        prepare_job(source, tmp_path / "job")


def test_ffmpeg_command_normalizes_vertical_clips_and_audio(tmp_path):
    clips = [tmp_path / "scene_01.mp4", tmp_path / "scene_02.mp4"]
    audio = tmp_path / "voice.mp3"
    command = _build_ffmpeg_command(clips, [8.0, 8.0], tmp_path / "out.mp4", audio)
    joined = " ".join(command)
    assert command[0] == "ffmpeg"
    assert "scale=1080:1920" in joined
    assert "crop=1080:1920" in joined
    assert "concat=n=2" in joined
    assert "apad" in joined
    assert "-crf 18" in joined
    assert str(audio) in command


def test_assemble_reports_missing_clips_before_running_ffmpeg(tmp_path):
    job = tmp_path / "job"
    (job / "clips").mkdir(parents=True)
    (job / "manifest.json").write_text(json.dumps({
        "schema_version": 2,
        "scenes": [{"expected_clip": "clips/scene_01.mp4", "duration_seconds": 8}],
    }))
    with pytest.raises(FileNotFoundError, match="scene_01.mp4"):
        assemble_job(job)
