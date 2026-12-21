"""Canonical episode package contract and pre-render gate."""
from __future__ import annotations
import json
import re
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "1.0"
REQUIRED = {"schema_version", "episode_id", "topic", "target_audience",
            "target_runtime_seconds", "science", "editorial", "cast", "shots"}
TRANSITIONS = {
    "intake": {"research"}, "research": {"editorial"},
    "editorial": {"storyboard"}, "storyboard": {"animatic"},
    "animatic": {"assets"}, "assets": {"layout"}, "layout": {"blocking"},
    "blocking": {"animation"}, "animation": {"sound"}, "sound": {"lighting"},
    "lighting": {"final_edit"}, "final_edit": {"release_review"},
    "release_review": {"released"},
}

def nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())

def validate_episode(package: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    missing = sorted(REQUIRED - package.keys())
    if missing:
        return ["Missing required fields: " + ", ".join(missing)]
    if package["schema_version"] != SCHEMA_VERSION:
        errors.append("Unsupported schema_version")
    for field in ("episode_id", "topic", "target_audience"):
        if not nonempty(package[field]):
            errors.append(field + " must be non-empty")
    runtime = package["target_runtime_seconds"]
    if not isinstance(runtime, (int, float)) or isinstance(runtime, bool) or not 15 <= runtime <= 180:
        errors.append("target_runtime_seconds must be between 15 and 180")

    science = package["science"]
    if not isinstance(science, dict):
        errors.append("science must be an object")
    else:
        if not nonempty(science.get("learning_objective")):
            errors.append("science.learning_objective is required")
        claims, sources = science.get("claims"), science.get("sources")
        if not isinstance(claims, list) or not claims:
            errors.append("science.claims must contain at least one claim")
        if not isinstance(sources, list) or len(sources) < 2:
            errors.append("science.sources must contain at least two sources")
        else:
            domains = set()
            for i, source in enumerate(sources):
                url = source.get("url", "") if isinstance(source, dict) else ""
                match = re.match(r"https?://([^/]+)", url) if isinstance(url, str) else None
                if not match:
                    errors.append(f"science.sources[{i}] needs an http(s) URL")
                else:
                    domains.add(match.group(1).lower().removeprefix("www."))
            if len(domains) < 2:
                errors.append("science.sources must span two distinct domains")
        if isinstance(claims, list):
            known_source_ids = {s.get("id") for s in sources if isinstance(s, dict)} if isinstance(sources, list) else set()
            for i, claim in enumerate(claims):
                if not isinstance(claim, dict) or not nonempty(claim.get("text")):
                    errors.append(f"science.claims[{i}] needs text")
                    continue
                if not isinstance(claim.get("source_ids"), list) or not claim["source_ids"]:
                    errors.append(f"science.claims[{i}] needs source_ids")
                elif any(not isinstance(source_id, str) or source_id not in known_source_ids for source_id in claim["source_ids"]):
                    errors.append(f"science.claims[{i}] references an unknown source_id")
                if not nonempty(claim.get("caveat", "")):
                    errors.append(f"science.claims[{i}] needs a caveat or 'none'")

    editorial = package["editorial"]
    if not isinstance(editorial, dict):
        errors.append("editorial must be an object")
    else:
        narration, beats = editorial.get("narration"), editorial.get("beats")
        if not nonempty(narration):
            errors.append("editorial.narration is required")
        if not isinstance(beats, list) or len(beats) < 5:
            errors.append("editorial.beats needs at least five beats")
        elif nonempty(narration):
            beat_ids = [b.get("id") for b in beats if isinstance(b, dict) and isinstance(b.get("id"), str)]
            if len(beat_ids) != len(set(beat_ids)):
                errors.append("editorial beat IDs must be unique")
            for i, beat in enumerate(beats):
                if not isinstance(beat, dict):
                    errors.append(f"editorial.beats[{i}] must be an object")
                    continue
                for field in ("id", "purpose", "narration_line", "audience_question",
                              "actor_intention", "action", "visual_proof", "change_by_end"):
                    if not nonempty(beat.get(field)):
                        errors.append(f"editorial.beats[{i}].{field} is required")
                line = beat.get("narration_line")
                if nonempty(line) and line not in narration:
                    errors.append(f"editorial.beats[{i}] narration_line must excerpt narration")
                if not isinstance(beat.get("shot_ids"), list) or not beat["shot_ids"]:
                    errors.append(f"editorial.beats[{i}] needs shot_ids")

    cast = package["cast"]
    if not isinstance(cast, list) or not cast:
        errors.append("cast needs at least one published asset")
    else:
        for i, actor in enumerate(cast):
            if not isinstance(actor, dict) or not all(nonempty(actor.get(k)) for k in ("asset_id", "version", "role")):
                errors.append(f"cast[{i}] needs asset_id, version, role")

    shots = package["shots"]
    if not isinstance(shots, list) or not shots:
        errors.append("shots needs at least one shot")
    else:
        ids, previous_end = set(), 0
        for i, shot in enumerate(shots):
            if not isinstance(shot, dict):
                errors.append(f"shots[{i}] must be an object")
                continue
            sid = shot.get("id")
            if not isinstance(sid, str) or not nonempty(sid) or sid in ids:
                errors.append(f"shots[{i}].id must be unique and non-empty")
            else:
                ids.add(sid)
            start, end = shot.get("start_frame"), shot.get("end_frame")
            if not isinstance(start, int) or not isinstance(end, int) or start < 1 or end <= start:
                errors.append(f"shots[{i}] has invalid half-open frame range")
            elif start < previous_end:
                errors.append(f"shots[{i}] overlaps the previous shot")
            else:
                previous_end = end
            for field in ("beat_id", "camera_intent", "focus_target", "blocking_action", "physics_model"):
                if not nonempty(shot.get(field)):
                    errors.append(f"shots[{i}].{field} is required")
            if not isinstance(shot.get("asset_refs"), list) or not shot["asset_refs"]:
                errors.append(f"shots[{i}] needs asset_refs")
        if isinstance(editorial, dict) and isinstance(editorial.get("beats"), list):
            known_beats = {b.get("id") for b in editorial["beats"] if isinstance(b, dict) and isinstance(b.get("id"), str)}
            for i, shot in enumerate(shots):
                if isinstance(shot, dict) and shot.get("beat_id") not in known_beats:
                    errors.append(f"shots[{i}] references unknown beat")
            for i, beat in enumerate(editorial["beats"]):
                if isinstance(beat, dict):
                    for sid in beat.get("shot_ids", []):
                        if not isinstance(sid, str) or sid not in ids:
                            errors.append(f"editorial.beats[{i}] references unknown shot {sid!r}")
    return errors

def validate_transition(current: str, target: str) -> None:
    if target not in TRANSITIONS.get(current, set()):
        raise ValueError(f"Invalid production transition: {current!r} -> {target!r}")

def load_and_validate(path: str | Path) -> dict[str, Any]:
    with Path(path).open(encoding="utf-8") as handle:
        package = json.load(handle)
    if not isinstance(package, dict):
        raise ValueError("Episode package root must be a JSON object")
    errors = validate_episode(package)
    if errors:
        raise ValueError("Episode preflight failed:\n- " + "\n- ".join(errors))
    return package

def main() -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Validate an episode before expensive rendering")
    parser.add_argument("package")
    args = parser.parse_args()
    try:
        package = load_and_validate(args.package)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(str(exc))
        return 1
    print("PREFLIGHT_PASS episode=" + package["episode_id"] + " shots=" + str(len(package["shots"])))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
