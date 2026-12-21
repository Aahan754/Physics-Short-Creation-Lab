"""Deterministic shot-level render manifest builder.

This plans work for a future renderer; it deliberately does not render or
claim that the current Blender prototype consumes this manifest yet.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from typing import Any

from .contract import load_and_validate

PROFILES = {
    "preview": {"width": 540, "height": 960, "samples": 8, "render_scale": 0.5},
    "final": {"width": 1080, "height": 1920, "samples": 32, "render_scale": 1.0},
}


def build_render_plan(package: dict[str, Any], profile: str = "preview") -> dict[str, Any]:
    """Build a reproducible manifest after the canonical contract passes."""
    from .contract import validate_episode

    errors = validate_episode(package)
    if errors:
        raise ValueError("Episode preflight failed:\n- " + "\n- ".join(errors))
    if profile not in PROFILES:
        raise ValueError(f"Unknown render profile {profile!r}; choose one of {sorted(PROFILES)}")

    fps = package.get("fps", 24)
    settings = {**PROFILES[profile], "fps": fps, "format": "PNG", "color_management": "AgX"}
    shots = []
    for shot in package["shots"]:
        start, end = shot["start_frame"], shot["end_frame"]
        shots.append({
            "shot_id": shot["id"],
            "beat_id": shot["beat_id"],
            "frame_start": start,
            "frame_end_exclusive": end,
            "frame_count": end - start,
            "output_dir": f"shots/{shot['id']}",
            "filename_pattern": "frame_{frame:06d}.png",
            "asset_refs": sorted(shot["asset_refs"]),
            "camera_intent": shot["camera_intent"],
            "focus_target": shot["focus_target"],
            "physics_model": shot["physics_model"],
            "visual_plan": shot["visual_plan"],
        })

    canonical = json.dumps(package, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    fingerprint = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    plan = {
        "manifest_schema_version": "1.0",
        "status": "planned_not_rendered",
        "episode_id": package["episode_id"],
        "episode_fingerprint_sha256": fingerprint,
        "runtime_seconds": package["target_runtime_seconds"],
        "total_frames": round(package["target_runtime_seconds"] * fps),
        "frame_numbering": "one-based; shot end_frame is exclusive",
        "profile": profile,
        "render_settings": settings,
        "shots": shots,
        "delivery_gates": {
            "science_review": "required",
            "story_review": "required",
            "animatic_approval": "required",
            "blocking_approval": "required",
            "human_final_review": "required",
            "publishing_authorized": False,
        },
    }
    plan_bytes = json.dumps(plan, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    plan["render_plan_sha256"] = hashlib.sha256(plan_bytes.encode("utf-8")).hexdigest()
    return plan



def validate_render_plan(plan: dict[str, Any]) -> list[str]:
    """Verify manifest integrity and reject unsafe or inconsistent shot tasks."""
    if not isinstance(plan, dict):
        return ["Render plan root must be an object"]
    errors: list[str] = []
    required = {"manifest_schema_version", "status", "episode_id", "episode_fingerprint_sha256",
                "runtime_seconds", "total_frames", "frame_numbering", "profile",
                "render_settings", "shots", "delivery_gates", "render_plan_sha256"}
    missing = sorted(required - plan.keys())
    if missing:
        return ["Missing render plan fields: " + ", ".join(missing)]
    if plan["manifest_schema_version"] != "1.0":
        errors.append("Unsupported render manifest schema version")
    if plan["status"] != "planned_not_rendered":
        errors.append("Render plan status must remain planned_not_rendered")
    if not isinstance(plan["profile"], str) or plan["profile"] not in PROFILES:
        errors.append("Render plan has an unknown profile")
    if not isinstance(plan["total_frames"], int) or isinstance(plan["total_frames"], bool) or plan["total_frames"] <= 0:
        errors.append("total_frames must be a positive integer")
    shots = plan["shots"]
    if not isinstance(shots, list) or not shots:
        errors.append("Render plan must contain shot tasks")
        shots = []
    expected_start = 1
    seen: set[str] = set()
    for index, shot in enumerate(shots):
        if not isinstance(shot, dict):
            errors.append(f"shots[{index}] must be an object")
            continue
        shot_id = shot.get("shot_id")
        if not isinstance(shot_id, str) or not shot_id or shot_id in seen or "/" in shot_id or "\\\\" in shot_id or shot_id in {".", ".."}:
            errors.append(f"shots[{index}] has an invalid or duplicate shot_id")
        else:
            seen.add(shot_id)
        start, end, count = shot.get("frame_start"), shot.get("frame_end_exclusive"), shot.get("frame_count")
        if not all(isinstance(v, int) and not isinstance(v, bool) for v in (start, end, count)):
            errors.append(f"shots[{index}] frame range values must be integers")
            continue
        if start != expected_start or end <= start or count != end - start:
            errors.append(f"shots[{index}] has a gap, overlap, or inconsistent frame_count")
        expected_start = end
        if shot.get("output_dir") != f"shots/{shot_id}":
            errors.append(f"shots[{index}] output_dir must be the safe shot-relative path")
        if shot.get("filename_pattern") != "frame_{frame:06d}.png":
            errors.append(f"shots[{index}] has an unsupported frame filename pattern")
        refs = shot.get("asset_refs")
        if (not isinstance(refs, list) or not refs or
                any(not isinstance(ref, str) for ref in refs) or refs != sorted(set(refs))):
            errors.append(f"shots[{index}] asset_refs must be a non-empty sorted unique list")
    if isinstance(plan["total_frames"], int) and expected_start != plan["total_frames"] + 1:
        errors.append("Shot tasks do not cover total_frames exactly")
    gates = plan["delivery_gates"]
    if not isinstance(gates, dict) or gates.get("publishing_authorized") is not False:
        errors.append("Publishing must remain explicitly unauthorized in a render plan")
    claimed_hash = plan.get("render_plan_sha256")
    unhashed = dict(plan)
    unhashed.pop("render_plan_sha256", None)
    canonical = json.dumps(unhashed, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    actual_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    if claimed_hash != actual_hash:
        errors.append("Render plan fingerprint mismatch; manifest may have been modified")
    return errors


def write_render_plan(plan: dict[str, Any], destination: str | Path) -> Path:
    """Atomically write a complete manifest; never leave a partial JSON file."""
    errors = validate_render_plan(plan)
    if errors:
        raise ValueError("Render plan validation failed:\n- " + "\n- ".join(errors))
    target = Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".tmp")
    try:
        temporary.write_text(json.dumps(plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(temporary, target)
    finally:
        if temporary.exists():
            temporary.unlink()
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a deterministic shot-level render manifest")
    parser.add_argument("episode", help="Canonical episode JSON")
    parser.add_argument("--profile", choices=sorted(PROFILES), default="preview")
    parser.add_argument("--output", default="output/render-plan.json")
    args = parser.parse_args()
    try:
        package = load_and_validate(args.episode)
        plan = build_render_plan(package, args.profile)
        path = write_render_plan(plan, args.output)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(str(exc))
        return 1
    print(f"RENDER_PLAN_READY episode={plan['episode_id']} shots={len(plan['shots'])} "
          f"frames={plan['total_frames']} profile={plan['profile']} output={path}")
    print("NOTE: this is a plan only; no frames have been rendered.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
