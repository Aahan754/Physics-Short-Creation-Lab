"""Canonical episode package contract and fail-closed pre-render gate."""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

SCHEMA_VERSION = "1.0"
REQUIRED = {"schema_version", "episode_id", "topic", "target_audience",
            "target_runtime_seconds", "science", "editorial", "assets", "cast", "shots"}
REQUIRED_PURPOSES = {"hook", "reveal", "payoff"}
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


def finite_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def validate_episode(package: dict[str, Any]) -> list[str]:
    """Return all package errors; malformed generated values fail closed."""
    if not isinstance(package, dict):
        return ["Episode package root must be an object"]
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
    if not finite_number(runtime) or not 15 <= runtime <= 180:
        errors.append("target_runtime_seconds must be a finite number between 15 and 180 seconds")
    fps = package.get("fps", 24)
    if not isinstance(fps, int) or isinstance(fps, bool) or not 12 <= fps <= 60:
        errors.append("fps must be an integer between 12 and 60")
        fps = 24
    expected_end = round(runtime * fps) + 1 if finite_number(runtime) else None

    science = package["science"]
    source_ids: set[str] = set()
    if not isinstance(science, dict):
        errors.append("science must be an object")
        science = {}
    if not nonempty(science.get("learning_objective")):
        errors.append("science.learning_objective is required")
    claim_ids: set[str] = set()
    sources = science.get("sources")
    domains: set[str] = set()
    if not isinstance(sources, list) or len(sources) < 2:
        errors.append("science.sources must contain at least two sources")
        sources = []
    for i, source in enumerate(sources):
        if not isinstance(source, dict):
            errors.append(f"science.sources[{i}] must be an object")
            continue
        sid = source.get("id")
        if not nonempty(sid):
            errors.append(f"science.sources[{i}].id is required")
        elif sid in source_ids:
            errors.append(f"science source ID {sid!r} must be unique")
        else:
            source_ids.add(sid)
        if not nonempty(source.get("title")):
            errors.append(f"science.sources[{i}].title is required")
        try:
            parsed = urlsplit(source.get("url", ""))
            host = (parsed.hostname or "").lower().removeprefix("www.")
            valid = (parsed.scheme == "https" and "." in host and
                     host not in {"localhost", "example.com", "example.org", "example.net"} and
                     not parsed.username and not parsed.password)
        except (TypeError, ValueError):
            valid, host = False, ""
        if not valid:
            errors.append(f"science.sources[{i}].url must be a valid HTTPS source URL")
        else:
            domains.add(host)
    if len(domains) < 2:
        errors.append("science.sources must span two distinct HTTPS domains")

    claims = science.get("claims")
    if not isinstance(claims, list) or not claims:
        errors.append("science.claims must contain at least one claim")
        claims = []
    for i, claim in enumerate(claims):
        if not isinstance(claim, dict):
            errors.append(f"science.claims[{i}] must be an object")
            continue
        cid = claim.get("id")
        if not nonempty(cid):
            errors.append(f"science.claims[{i}].id is required")
        elif cid in claim_ids:
            errors.append(f"science claim ID {cid!r} must be unique")
        else:
            claim_ids.add(cid)
        if not nonempty(claim.get("text")):
            errors.append(f"science.claims[{i}].text is required")
        refs = claim.get("source_ids")
        if not isinstance(refs, list) or not refs:
            errors.append(f"science.claims[{i}] needs source_ids")
        elif any(not isinstance(ref, str) or ref not in source_ids for ref in refs):
            errors.append(f"science.claims[{i}] references an unknown source_id")
        if not nonempty(claim.get("caveat")):
            errors.append(f"science.claims[{i}] needs a caveat or 'none'")

    assets = package["assets"]
    known_assets: dict[str, str] = {}
    if not isinstance(assets, list) or not assets:
        errors.append("assets must list the versioned characters, props, and sets")
        assets = []
    for i, asset in enumerate(assets):
        if not isinstance(asset, dict):
            errors.append(f"assets[{i}] must be an object")
            continue
        aid, version = asset.get("asset_id"), asset.get("version")
        if not nonempty(aid) or not nonempty(version):
            errors.append(f"assets[{i}] needs asset_id and version")
            continue
        if aid in known_assets:
            errors.append(f"asset ID {aid!r} must be unique")
        known_assets[aid] = version
        if not nonempty(asset.get("kind")):
            errors.append(f"assets[{i}].kind is required")

    cast = package["cast"]
    if not isinstance(cast, list) or not cast:
        errors.append("cast needs at least one published character")
        cast = []
    for i, actor in enumerate(cast):
        if not isinstance(actor, dict) or not all(nonempty(actor.get(k)) for k in ("asset_id", "version", "role")):
            errors.append(f"cast[{i}] needs asset_id, version, role")
        elif known_assets.get(actor["asset_id"]) != actor["version"]:
            errors.append(f"cast[{i}] references an unknown asset or version")

    editorial = package["editorial"]
    if not isinstance(editorial, dict):
        errors.append("editorial must be an object")
        editorial = {}
    narration, raw_beats = editorial.get("narration"), editorial.get("beats")
    if not nonempty(narration):
        errors.append("editorial.narration is required")
    if not isinstance(raw_beats, list) or len(raw_beats) < 5:
        errors.append("editorial.beats needs at least five beats")
        raw_beats = []
    beat_ids: set[str] = set()
    purposes: set[str] = set()
    beats: list[dict[str, Any]] = []
    for i, beat in enumerate(raw_beats):
        if not isinstance(beat, dict):
            errors.append(f"editorial.beats[{i}] must be an object")
            continue
        beats.append(beat)
        bid, purpose = beat.get("id"), beat.get("purpose")
        if not nonempty(bid):
            errors.append(f"editorial.beats[{i}].id is required")
        elif bid in beat_ids:
            errors.append(f"editorial beat ID {bid!r} must be unique")
        else:
            beat_ids.add(bid)
        if nonempty(purpose):
            purposes.add(purpose)
        for field in ("purpose", "narration_line", "audience_question", "actor_intention",
                      "action", "visual_proof", "change_by_end"):
            if not nonempty(beat.get(field)):
                errors.append(f"editorial.beats[{i}].{field} is required")
        line = beat.get("narration_line")
        if nonempty(line) and nonempty(narration) and line not in narration:
            errors.append(f"editorial.beats[{i}] narration_line must excerpt narration")
        claim_refs = beat.get("claim_ids")
        if not isinstance(claim_refs, list) or not claim_refs:
            errors.append(f"editorial.beats[{i}] needs claim_ids")
        elif any(not isinstance(ref, str) or ref not in claim_ids for ref in claim_refs):
            errors.append(f"editorial.beats[{i}] references an unknown science claim")
        if not isinstance(beat.get("shot_ids"), list) or not beat["shot_ids"]:
            errors.append(f"editorial.beats[{i}] needs shot_ids")
    if not REQUIRED_PURPOSES.issubset(purposes):
        errors.append("editorial beats must include hook, reveal, and payoff")

    shots = package["shots"]
    if not isinstance(shots, list) or not shots:
        errors.append("shots needs at least one shot")
        shots = []
    shot_ids: set[str] = set()
    shot_by_id: dict[str, dict[str, Any]] = {}
    expected_start = 1
    for i, shot in enumerate(shots):
        if not isinstance(shot, dict):
            errors.append(f"shots[{i}] must be an object")
            continue
        sid = shot.get("id")
        if not nonempty(sid) or sid in shot_ids:
            errors.append(f"shots[{i}].id must be unique and non-empty")
        else:
            shot_ids.add(sid)
            shot_by_id[sid] = shot
        start, end = shot.get("start_frame"), shot.get("end_frame")
        valid_range = (isinstance(start, int) and not isinstance(start, bool) and
                       isinstance(end, int) and not isinstance(end, bool) and
                       start >= 1 and end > start)
        if not valid_range:
            errors.append(f"shots[{i}] has invalid half-open frame range")
        else:
            if start != expected_start:
                errors.append(f"shots[{i}] must start at frame {expected_start}; gaps/overlaps are forbidden")
            expected_start = end
        for field in ("beat_id", "camera_intent", "focus_target", "blocking_action", "physics_model"):
            if not nonempty(shot.get(field)):
                errors.append(f"shots[{i}].{field} is required")
        visual = shot.get("visual_plan")
        if not isinstance(visual, dict):
            errors.append(f"shots[{i}].visual_plan is required and must be an object")
        else:
            camera = visual.get("camera")
            shot_sizes = {"wide", "medium", "close", "macro", "low_angle", "overhead", "over_shoulder"}
            moves = {"track", "push_in", "pull_out", "pan", "orbit", "crane", "tilt", "reveal", "follow"}
            if not isinstance(camera, dict) or camera.get("shot") not in shot_sizes or camera.get("move") not in moves or not nonempty(camera.get("focus")):
                errors.append(f"shots[{i}].visual_plan.camera needs valid shot, move, and focus")
            actors = visual.get("actors")
            actions = {"walk", "run", "jump", "fall", "push", "pull", "point", "think", "throw", "catch", "brace", "react", "demonstrate", "celebrate", "stumble"}
            emotions = {"curious", "happy", "surprised", "worried", "confident", "angry", "afraid", "focused", "laughing"}
            if not isinstance(actors, list) or not 1 <= len(actors) <= 2:
                errors.append(f"shots[{i}].visual_plan.actors must contain one or two actors")
            else:
                for actor_index, actor in enumerate(actors):
                    if not isinstance(actor, dict) or not nonempty(actor.get("role")) or actor.get("action") not in actions or actor.get("emotion") not in emotions:
                        errors.append(f"shots[{i}].visual_plan.actors[{actor_index}] has invalid role/action/emotion")
                    elif any(key in actor and not finite_number(actor[key]) for key in ("x", "scale")):
                        errors.append(f"shots[{i}].visual_plan.actors[{actor_index}] coordinates/scale must be finite")
            props = visual.get("props")
            motions = {"fall", "drop", "launch", "rise", "push", "roll", "travel", "bounce", "swing", "orbit", "hold"}
            if not isinstance(props, list) or not 1 <= len(props) <= 2:
                errors.append(f"shots[{i}].visual_plan.props must contain one or two props")
            else:
                for prop_index, prop in enumerate(props):
                    if not isinstance(prop, dict) or not nonempty(prop.get("kind")) or prop.get("motion") not in motions:
                        errors.append(f"shots[{i}].visual_plan.props[{prop_index}] has invalid kind/motion")
                    elif any(key in prop and not finite_number(prop[key]) for key in ("x", "y")):
                        errors.append(f"shots[{i}].visual_plan.props[{prop_index}] coordinates must be finite")
            if visual.get("physics_visual", "") not in ("", "collision", "gravity", "energy"):
                errors.append(f"shots[{i}].visual_plan.physics_visual is unsupported")
            physics = visual.get("physics")
            if physics is not None:
                if not isinstance(physics, dict) or physics.get("model") not in ("vertical_bounce", "free_fall", "projectile_motion"):
                    errors.append(f"shots[{i}].visual_plan.physics has an unsupported model")
                else:
                    for key in ("drop_height_m", "restitution", "gravity_m_s2", "continuity_retention"):
                        if key in physics and not finite_number(physics[key]):
                            errors.append(f"shots[{i}].visual_plan.physics.{key} must be finite")
                    if "restitution" in physics and not 0 <= physics["restitution"] <= 1:
                        errors.append(f"shots[{i}].visual_plan.physics.restitution must be between 0 and 1")
                    if "drop_height_m" in physics and physics["drop_height_m"] < 0:
                        errors.append(f"shots[{i}].visual_plan.physics.drop_height_m must be non-negative")
                    if "gravity_m_s2" in physics and physics["gravity_m_s2"] <= 0:
                        errors.append(f"shots[{i}].visual_plan.physics.gravity_m_s2 must be positive")
                    if "continuity_retention" in physics and not 0 <= physics["continuity_retention"] <= 1:
                        errors.append(f"shots[{i}].visual_plan.physics.continuity_retention must be between 0 and 1")
        refs = shot.get("asset_refs")
        if not isinstance(refs, list) or not refs:
            errors.append(f"shots[{i}] needs asset_refs")
        else:
            for ref in refs:
                if not isinstance(ref, str) or "@" not in ref:
                    errors.append(f"shots[{i}] asset reference {ref!r} must include asset_id@version")
                    continue
                aid, version = ref.rsplit("@", 1)
                if known_assets.get(aid) != version:
                    errors.append(f"shots[{i}] references unknown asset/version {ref!r}")

    if expected_end is not None and shots and expected_start != expected_end:
        errors.append(f"shot coverage ends at frame {expected_start - 1}; expected {expected_end - 1} frames")
    for i, shot in enumerate(shots):
        if isinstance(shot, dict):
            beat_ref = shot.get("beat_id")
            if not isinstance(beat_ref, str) or beat_ref not in beat_ids:
                errors.append(f"shots[{i}] references unknown beat")
    for i, beat in enumerate(beats):
        refs = beat.get("shot_ids", [])
        if not isinstance(refs, list):
            continue
        for sid in refs:
            if not isinstance(sid, str) or sid not in shot_ids:
                errors.append(f"editorial.beats[{i}] references unknown shot {sid!r}")
            elif shot_by_id[sid].get("beat_id") != beat.get("id"):
                errors.append(f"editorial.beats[{i}] shot {sid!r} is assigned to another beat")
    return errors


def validate_transition(current: str, target: str) -> None:
    if target not in TRANSITIONS.get(current, set()):
        raise ValueError(f"Invalid production transition: {current!r} -> {target!r}")


def load_and_validate(path: str | Path) -> dict[str, Any]:
    with Path(path).open(encoding="utf-8") as handle:
        package = json.load(handle)
    errors = validate_episode(package)
    if errors:
        raise ValueError("Episode preflight failed:\\n- " + "\\n- ".join(errors))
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
