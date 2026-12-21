"""Durable episode fingerprints and topic-level duplicate protection."""
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

LEDGER = Path(__file__).resolve().parent / "episode_ledger.json"


def _normalize(value):
    return re.sub(r"[^a-z0-9]+", " ", str(value or "").lower()).strip()


def fingerprint(script):
    text = " ".join(
        str(script.get(key, "")) for key in ("topic", "title", "narration")
    ).lower()
    normalized = re.sub(r"[^a-z0-9]+", " ", text).strip()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _read():
    if not LEDGER.exists():
        return {"schema_version": 1, "episodes": []}
    with LEDGER.open(encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data.get("episodes"), list):
        raise RuntimeError("Episode ledger is malformed; refusing production.")
    return data


def _write(data):
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix="episode-ledger-", dir=str(LEDGER.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
            f.write("\n")
        os.replace(tmp, LEDGER)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def used_topics():
    """Return normalized topics already present in the durable ledger."""
    return sorted({
        item.get("topic_key", "")
        for item in _read()["episodes"]
        if item.get("topic_key")
    })


def duplicate_reason(script):
    """Return a useful duplicate explanation, or None when the episode is new."""
    fp = fingerprint(script)
    topic_key = _normalize(script.get("topic"))
    for item in _read()["episodes"]:
        if item.get("fingerprint") == fp:
            return "matching episode fingerprint"
        if topic_key and item.get("topic_key") == topic_key:
            return "topic already covered: " + str(item.get("title") or item.get("topic_key"))
    return None


def assert_episode_unique(script):
    reason = duplicate_reason(script)
    if reason:
        raise RuntimeError(
            "Duplicate episode blocked (" + reason + "). "
            "Choose a genuinely different physics topic."
        )


def claim_episode(task_id, script):
    fp = fingerprint(script)
    topic_key = _normalize(script.get("topic"))
    assert_episode_unique(script)
    data = _read()
    data["episodes"].append({
        "fingerprint": fp,
        "topic_key": topic_key,
        "task_id": task_id,
        "title": str(script.get("title", ""))[:200],
        "status": "qa_passed",
    })
    _write(data)
    return fp


def mark_published(fp, video_id):
    data = _read()
    for item in data["episodes"]:
        if item.get("fingerprint") == fp:
            item["status"] = "published:" + str(video_id)
            break
    _write(data)
