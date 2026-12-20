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
            f.write("\\n")
        os.replace(tmp, LEDGER)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def claim_episode(task_id, script):
    fp = fingerprint(script)
    topic_key = _normalize(script.get("topic"))
    data = _read()
    for episode in data["episodes"]:
        same_fingerprint = episode.get("fingerprint") == fp
        same_topic = bool(topic_key) and episode.get("topic_key") == topic_key
        if same_fingerprint or same_topic:
            raise RuntimeError(
                "Duplicate episode blocked: fingerprint or topic already exists "
                "in the durable repository ledger."
            )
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
