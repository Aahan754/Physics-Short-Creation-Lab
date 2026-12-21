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
        raise ValueError("Episode preflight failed:\\n- " + "\\n- ".join(errors))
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


def write_render_plan(plan: dict[str, Any], destination: str | Path) -> Path:
    """Atomically write a complete manifest; never leave a partial JSON file."""
    target = Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".tmp")
    try:
        temporary.write_text(json.dumps(plan, indent=2, ensure_ascii=False) + "\\n", encoding="utf-8")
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
