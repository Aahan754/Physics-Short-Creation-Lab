import json
import pytest
from studio import dedupe

def test_duplicate_fingerprint_is_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(dedupe, "LEDGER", tmp_path / "episode_ledger.json")
    script = {"title": "Why the sky is blue", "narration": "Light scatters in the atmosphere."}
    fp = dedupe.claim_episode("run-1", script)
    assert len(fp) == 64
    with pytest.raises(RuntimeError, match="Duplicate episode blocked"):
        dedupe.claim_episode("run-2", script)

def test_published_status_is_persisted(tmp_path, monkeypatch):
    monkeypatch.setattr(dedupe, "LEDGER", tmp_path / "episode_ledger.json")
    script = {"title": "Gravity", "narration": "Mass attracts mass."}
    fp = dedupe.claim_episode("run-1", script)
    dedupe.mark_published(fp, "video123")
    data = json.loads(dedupe.LEDGER.read_text())
    assert data["episodes"][0]["status"] == "published:video123"

def test_same_topic_with_reworded_script_is_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(dedupe, "LEDGER", tmp_path / "episode_ledger.json")
    dedupe.claim_episode("run-1", {"topic": "Newton's laws of motion", "title": "Why objects move", "narration": "A body resists changes."})
    with pytest.raises(RuntimeError, match="Duplicate episode blocked"):
        dedupe.claim_episode("run-2", {"topic": "Newton's laws of motion", "title": "Understanding inertia", "narration": "Objects resist acceleration."})


def test_used_topics_and_pre_render_guard(tmp_path, monkeypatch):
    monkeypatch.setattr(dedupe, "LEDGER", tmp_path / "episode_ledger.json")
    dedupe.claim_episode("run-1", {"topic": "Quantum tunneling", "title": "Quantum Tunneling", "narration": "Particles can tunnel."})
    assert dedupe.used_topics() == ["quantum tunneling"]
    with pytest.raises(RuntimeError, match="Choose a genuinely different physics topic"):
        dedupe.assert_episode_unique({"topic": "quantum tunneling", "title": "A new title", "narration": "Different words."})
    dedupe.assert_episode_unique({"topic": "Refraction", "title": "Bending light", "narration": "Light changes direction."})
