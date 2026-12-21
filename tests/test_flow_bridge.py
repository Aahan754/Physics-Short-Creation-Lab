import json
from pathlib import Path

import pytest

from studio.flow_bridge import GLOBAL_STYLE, _build_ffmpeg_command, _load_script, _scene_prompt, assemble_job, prepare_job


def sample_episode():
    return {
        "script": {
            "title": "Why balls bounce",
            "narration": "A dropped ball gives energy back to the floor.",
            "scenes": [
                {
                    "seconds": 3, "story_purpose": "hook",
                    "visual": "A curious stick figure drops a red ball.",
                    "visual_proof": "The ball visibly falls toward the floor.",
                    "narration_line": "Watch what happens when the ball hits.",
                    "physics_visual": "gravity",
                    "actors": [{"role": "hero", "action": "drop", "emotion": "curious"}],
                    "camera": {"shot": "wide", "move": "push_in", "focus": "ball"},
                },
                {
                    "seconds": 4, "story_purpose": "payoff",
                    "visual": "The ball rebounds while the hero reacts.",
                    "actors": [{"role": "hero", "action": "react", "emotion": "surprised"}],
                    "camera": {"shot": "close", "move": "track", "focus": "rebounding ball"},
                },
            ],
        }
    }


def test_prepare_creates_complete_manual_flow_pack(tmp_path):
    source = tmp_path / "episode.json"
    source.write_text(json.dumps(sample_episode()), encoding="utf-8")
    job = prepare_job(source, tmp_path / "flow")
    manifest = json.loads((job / "manifest.json").read_text())
    assert manifest["provider"] == "google_flow_manual"
    assert manifest["api_mode"] is False
    assert manifest["scene_count"] == 2
    assert manifest["total_duration_seconds"] == 7
    assert (job / "prompts" / "scene_01.txt").is_file()
    assert (job / "prompts" / "scene_02.txt").is_file()
    assert (job / "character_bible.md").is_file()
    assert (job / "FLOW_README.md").is_file()
    assert manifest["publishing_authorized"] is False


def test_scene_prompt_locks_identity_and_forbids_text():
    prompt = _scene_prompt(sample_episode()["script"]["scenes"][0], 1, 2, "Test")
    assert GLOBAL_STYLE in prompt
    assert "Match supplied character reference images exactly" in prompt
    assert "No text" in prompt
    assert "9:16" in prompt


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
    command = _build_ffmpeg_command(clips, [3.0, 4.0], tmp_path / "out.mp4", audio)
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
        "schema_version": 1,
        "scenes": [{"expected_clip": "clips/scene_01.mp4", "duration_seconds": 3}],
    }))
    with pytest.raises(FileNotFoundError, match="scene_01.mp4"):
        assemble_job(job)



def test_scene_duration_matches_free_flow_supported_range():
    from studio.flow_bridge import _scene_seconds
    assert _scene_seconds({"seconds": 1}) == 3
    assert _scene_seconds({"seconds": 20}) == 10
