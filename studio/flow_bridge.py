"""Free, credit-aware Google Flow handoff for the Physics Shorts Studio.

Flow has no published public API. This module prepares concise scene prompts,
budgets official free-tier credits, and assembles clips downloaded manually.
"""
from __future__ import annotations
import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

WIDTH, HEIGHT, FPS = 1080, 1920, 30
FREE_DAILY_CREDITS = 50
CLIP_EXTENSIONS = {".mp4", ".mov", ".m4v", ".webm"}

# Rates documented by Google as of 2026-12-21. Always verify the live estimate
# in Flow before generation because Google can change prices and eligibility.
FLOW_PROFILES = {
    "veo_3_1_lite_720p": {
        "label": "Veo 3.1 Lite · 720p",
        "resolution": "720p",
        "pricing": "flat",
        "credits_per_generation": 10,
        "durations": [4, 6, 8],
        "default_duration": 8,
        "quality_note": "Best default for reference-led character consistency at 720p.",
    },
    "omni_flash_1_2_360p": {
        "label": "Omni Flash 1.2 · 360p",
        "resolution": "360p",
        "pricing": "per_second",
        "credits_per_second": 1,
        "min_duration": 3,
        "max_duration": 10,
        "default_duration": 6,
        "quality_note": "Lowest-credit option; expect softer detail at 360p.",
    },
    "omni_flash_1_2_720p": {
        "label": "Omni Flash 1.2 · 720p",
        "resolution": "720p",
        "pricing": "per_second",
        "credits_per_second": 3,
        "min_duration": 3,
        "max_duration": 10,
        "default_duration": 6,
        "quality_note": "Higher-resolution Omni option; consumes credits faster.",
    },
}

# Compact reusable direction. Character identity should be supplied as the
# same Flow reference image(s), rather than repeatedly describing every detail.
STYLE_LOCK = (
    "Original cinematic 2.5D stick-figure animation; bold clean silhouettes, "
    "expressive readable poses, dimensional sets, clear depth, motivated camera, "
    "controlled lighting, smooth purposeful motion. Preserve uploaded character "
    "references exactly. No text, captions, logos, watermark, or extra limbs."
)


def _load_script(source: Path) -> dict[str, Any]:
    try:
        payload = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not read episode JSON at {source}: {exc}") from exc
    if not isinstance(payload, dict):
        raise ValueError("Episode JSON must contain an object.")
    script = payload.get("script", payload)
    if not isinstance(script, dict) or not isinstance(script.get("scenes"), list) or not script["scenes"]:
        raise ValueError("Episode must contain a non-empty script.scenes list.")
    if len(script["scenes"]) > 30:
        raise ValueError("Flow bridge supports at most 30 scenes per job.")
    return script


def _profile(profile: str) -> dict[str, Any]:
    try:
        return FLOW_PROFILES[profile]
    except KeyError as exc:
        raise ValueError(f"Unknown Flow profile '{profile}'. Choose: {', '.join(FLOW_PROFILES)}") from exc


def _scene_seconds(scene: dict[str, Any], profile: str = "veo_3_1_lite_720p") -> float:
    spec = _profile(profile)
    try:
        requested = float(scene.get("seconds", spec["default_duration"]) or spec["default_duration"])
    except (TypeError, ValueError):
        requested = float(spec["default_duration"])
    if spec["pricing"] == "flat":
        return float(min(spec["durations"], key=lambda duration: abs(duration - requested)))
    return max(float(spec["min_duration"]), min(float(spec["max_duration"]), requested))


def _scene_cost(seconds: float, profile: str) -> int:
    spec = _profile(profile)
    if spec["pricing"] == "flat":
        return int(spec["credits_per_generation"])
    return int(seconds * spec["credits_per_second"])


def _credit_plan(scenes: list[dict[str, Any]], profile: str, daily_budget: int) -> dict[str, Any]:
    if daily_budget <= 0:
        raise ValueError("Daily credit budget must be a positive integer.")
    spec = _profile(profile)
    planned = []
    day = 1
    used = 0
    for index, raw in enumerate(scenes, start=1):
        scene = raw if isinstance(raw, dict) else {}
        seconds = _scene_seconds(scene, profile)
        cost = _scene_cost(seconds, profile)
        if cost > daily_budget:
            raise ValueError(
                f"Scene {index} costs {cost} credits, exceeding the daily budget of {daily_budget}."
            )
        if used + cost > daily_budget:
            day += 1
            used = 0
        used += cost
        planned.append({
            "scene_id": f"scene_{index:02d}",
            "duration_seconds": seconds,
            "estimated_credits": cost,
            "generation_day": day,
        })
    total = sum(item["estimated_credits"] for item in planned)
    return {
        "pricing_reference_date": "2026-12-21",
        "profile": profile,
        "model_label": spec["label"],
        "resolution": spec["resolution"],
        "daily_credit_budget": daily_budget,
        "estimated_total_credits": total,
        "estimated_generation_days": day,
        "scenes": planned,
        "quality_note": spec["quality_note"],
        "warning": "Estimates only. Verify model, resolution, duration, and displayed credit cost in Flow before each generation.",
    }


def _actors(scene: dict[str, Any]) -> list[dict[str, Any]]:
    value = scene.get("actors")
    return [actor for actor in value if isinstance(actor, dict)][:3] if isinstance(value, list) else []


def _scene_prompt(scene: dict[str, Any], index: int, total: int, title: str,
                  profile: str = "veo_3_1_lite_720p") -> str:
    camera = scene.get("camera") if isinstance(scene.get("camera"), dict) else {}
    visual = str(scene.get("visual", scene.get("visual_proof", "Show the story action clearly."))).strip()
    proof = str(scene.get("visual_proof", "")).strip()
    physics = str(scene.get("physics_visual", "")).strip()
    cast = []
    for actor in _actors(scene):
        cast.append(
            "{role}: {action}, {emotion}, position {x}.".format(
                role=str(actor.get("role", "character")),
                action=str(actor.get("action", "react")),
                emotion=str(actor.get("emotion", "curious")),
                x=actor.get("x", "center"),
            )
        )
    details = [
        f"Shot {index}/{total} · {title}.",
        f"{STYLE_LOCK}",
        f"Setting: {str(scene.get('setting', 'cinematic science environment')).strip()}.",
        f"Action: {visual}",
    ]
    if proof and proof != visual:
        details.append(f"Make this visible: {proof}")
    if physics:
        details.append(f"Motion: {physics}")
    if cast:
        details.append("Cast: " + " ".join(cast))
    details.extend([
        f"Camera: {camera.get('shot', 'medium')} shot, {camera.get('move', 'subtle track')}; focus on {camera.get('focus', 'the main action')}.",
        f"Performance: {str(scene.get('action', 'one clear, readable action')).strip()}.",
        "Vertical 9:16 composition; keep faces and key action inside the center safe area.",
        "One continuous, coherent shot. Finish on a stable pose suitable for a clean edit.",
    ])
    # Narration is context for action timing only; do not ask Flow to render text.
    narration = str(scene.get("narration_line", "")).strip()
    if narration:
        details.append(f"Action timing context only (never show words): {narration}")
    return "\n".join(details)


def prepare_job(episode_path: str | Path, output_dir: str | Path,
                profile: str = "veo_3_1_lite_720p",
                daily_budget: int = FREE_DAILY_CREDITS) -> Path:
    spec = _profile(profile)
    source = Path(episode_path)
    script = _load_script(source)
    title = str(script.get("title", script.get("topic", "Physics short")))
    plan = _credit_plan(script["scenes"], profile, daily_budget)
    destination = Path(output_dir).expanduser().resolve()
    (destination / "prompts").mkdir(parents=True, exist_ok=True)
    (destination / "reference").mkdir(parents=True, exist_ok=True)
    (destination / "clips").mkdir(parents=True, exist_ok=True)

    scene_rows = []
    roles: dict[str, dict[str, str]] = {}
    for index, raw in enumerate(script["scenes"], start=1):
        scene = raw if isinstance(raw, dict) else {}
        scene_id = f"scene_{index:02d}"
        plan_row = plan["scenes"][index - 1]
        duration = plan_row["duration_seconds"]
        prompt_path = destination / "prompts" / f"{scene_id}.txt"
        prompt_path.write_text(
            _scene_prompt(scene, index, len(script["scenes"]), title, profile) + "\n",
            encoding="utf-8",
        )
        scene_rows.append({
            "id": scene_id, "index": index, "duration_seconds": duration,
            "estimated_credits": plan_row["estimated_credits"],
            "generation_day": plan_row["generation_day"],
            "prompt_file": f"prompts/{scene_id}.txt",
            "expected_clip": f"clips/{scene_id}.mp4",
        })
        for actor in _actors(scene):
            role = re.sub(r"[^a-zA-Z0-9_-]+", "-", str(actor.get("role", "hero"))).strip("-_")[:48] or "hero"
            roles.setdefault(role, {
                "role": str(actor.get("role", role)),
                "baseline": str(actor.get("emotion", "curious")),
            })

    bible = [
        f"# Character reference bible — {title}", "",
        "Create one clean master reference image for each recurring character.",
        "Use Flow Ingredients/References and attach the same reference(s) to every scene.",
        "Keep head/body proportions, face, line weight, colors, and silhouette unchanged.",
        "Avoid generating a new character image for each scene.", "",
    ]
    for data in roles.values():
        bible.extend([f"## {data['role']}", f"- Baseline expression: {data['baseline']}.", ""])
    if not roles:
        bible.extend(["## Protagonist", "- One original expressive stick-figure hero.", ""])
    (destination / "character_bible.md").write_text("\n".join(bible), encoding="utf-8")

    manifest = {
        "schema_version": 2, "provider": "google_flow_manual", "api_mode": False,
        "title": title, "source_episode": source.name, "aspect_ratio": "9:16",
        "target_width": WIDTH, "target_height": HEIGHT, "target_fps": FPS,
        "flow_profile": profile, "flow_resolution": spec["resolution"],
        "estimated_credits": plan["estimated_total_credits"],
        "estimated_generation_days": plan["estimated_generation_days"],
        "scene_count": len(scene_rows), "scenes": scene_rows,
        "publishing_authorized": False, "human_review_required": True,
    }
    (destination / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (destination / "credit_plan.json").write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    lines = [
        f"# Google Flow scene pack — {title}", "",
        f"Profile: {spec['label']} ({spec['resolution']}).",
        f"Estimated cost: {plan['estimated_total_credits']} credits across {plan['estimated_generation_days']} generation day(s).",
        "The free account allowance is currently 50 credits/day; confirm current prices in Flow.",
        "Generate in the day/scene order below. Attach the same approved character references.",
        "Generate one clip per prompt, download it, and rename it to the expected filename.", "",
        "## Generation order",
    ]
    lines.extend(
        f"{row['generation_day']}. {row['id']} — {row['duration_seconds']:g}s — "
        f"~{row['estimated_credits']} credits — {row['prompt_file']}"
        for row in scene_rows
    )
    lines.extend([
        "", "## Credit-saving rules",
        "- Do not request multiple variants for a shot; the estimate is per generation.",
        "- Generate the master character reference once, then reuse it in every shot.",
        "- Review the storyboard and prompt before spending video credits.",
        "- Change only the failed shot's prompt when a retry is truly necessary.",
        "- Do not regenerate clips just to alter captions, narration, or edit timing; do that locally.",
        "", "## Assembly",
        "After placing downloaded clips in clips/, run:",
        "python -m studio.flow_bridge assemble --job <job-dir>",
        "", "Review the final MP4 manually. This tool never publishes it.",
    ])
    (destination / "FLOW_README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return destination


def _read_manifest(job: Path) -> dict[str, Any]:
    try:
        value = json.loads((job / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Invalid Flow job manifest in {job}: {exc}") from exc
    if not isinstance(value, dict) or value.get("schema_version") not in {1, 2}:
        raise ValueError("Unsupported or malformed Flow job manifest.")
    if not isinstance(value.get("scenes"), list) or not value["scenes"]:
        raise ValueError("Flow job has no scenes.")
    return value


def _build_ffmpeg_command(clips: list[Path], durations: list[float], output: Path,
                          audio: Path | None, fps: int = FPS) -> list[str]:
    cmd = ["ffmpeg", "-hide_banner", "-y"]
    for clip in clips:
        cmd.extend(["-i", str(clip)])
    audio_index = None
    if audio is not None:
        audio_index = len(clips)
        cmd.extend(["-i", str(audio)])
    filters, labels = [], []
    for i, duration in enumerate(durations):
        label = f"v{i}"
        filters.append(
            f"[{i}:v:0]scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,"
            f"crop={WIDTH}:{HEIGHT},fps={fps},tpad=stop_mode=clone:stop_duration={duration:.3f},"
            f"trim=duration={duration:.3f},setpts=PTS-STARTPTS,setsar=1[{label}]"
        )
        labels.append(f"[{label}]")
    filters.append("".join(labels) + f"concat=n={len(clips)}:v=1:a=0[outv]")
    if audio_index is not None:
        total = sum(durations)
        filters.append(
            f"[{audio_index}:a:0]aresample=48000,apad,atrim=duration={total:.3f},"
            "asetpts=PTS-STARTPTS[aout]"
        )
    cmd.extend(["-filter_complex", ";".join(filters), "-map", "[outv]"])
    if audio_index is not None:
        cmd.extend(["-map", "[aout]", "-c:a", "aac", "-b:a", "192k"])
    else:
        cmd.append("-an")
    cmd.extend(["-c:v", "libx264", "-preset", "medium", "-crf", "18",
                "-pix_fmt", "yuv420p", "-r", str(fps), "-movflags", "+faststart", str(output)])
    return cmd


def assemble_job(job_dir: str | Path, clips_dir: str | Path | None = None,
                 audio_path: str | Path | None = None, output_path: str | Path | None = None) -> Path:
    job = Path(job_dir).expanduser().resolve()
    manifest = _read_manifest(job)
    clip_root = Path(clips_dir).expanduser().resolve() if clips_dir else job / "clips"
    clips, durations, missing = [], [], []
    for scene in manifest["scenes"]:
        name = Path(str(scene.get("expected_clip", ""))).name
        if not name or name in {".", ".."}:
            raise ValueError("Manifest contains an unsafe or missing clip filename.")
        clip = clip_root / name
        if not clip.is_file() or clip.suffix.lower() not in CLIP_EXTENSIONS:
            missing.append(str(clip))
        else:
            clips.append(clip)
            durations.append(float(scene.get("duration_seconds", 4)))
    if missing:
        raise FileNotFoundError("Missing Flow clips:\n" + "\n".join(missing))
    audio = Path(audio_path).expanduser().resolve() if audio_path else None
    if audio is not None and not audio.is_file():
        raise FileNotFoundError(f"Narration audio not found: {audio}")
    output = Path(output_path).expanduser().resolve() if output_path else job / "flow-short.mp4"
    output.parent.mkdir(parents=True, exist_ok=True)
    if not shutil.which("ffmpeg"):
        raise RuntimeError("FFmpeg is required. Install FFmpeg and ensure it is on PATH.")
    subprocess.run(_build_ffmpeg_command(clips, durations, output, audio,
                                          int(manifest.get("target_fps", FPS))), check=True)
    if not output.is_file() or output.stat().st_size < 10_000:
        raise RuntimeError("FFmpeg did not produce a valid output video.")
    return output


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Prepare credit-aware Google Flow prompts and assemble downloaded clips.")
    sub = parser.add_subparsers(dest="command", required=True)
    prep = sub.add_parser("prepare", help="Create a Flow prompt/reference/credit pack from episode.json.")
    prep.add_argument("episode")
    prep.add_argument("--out", default="output/flow-job")
    prep.add_argument("--profile", choices=sorted(FLOW_PROFILES), default="veo_3_1_lite_720p")
    prep.add_argument("--daily-budget", type=int, default=FREE_DAILY_CREDITS)
    assembly = sub.add_parser("assemble", help="Assemble downloaded Flow clips into a vertical MP4.")
    assembly.add_argument("--job", required=True)
    assembly.add_argument("--clips-dir")
    assembly.add_argument("--audio")
    assembly.add_argument("--out")
    args = parser.parse_args(argv)
    if args.command == "prepare":
        print(f"Flow job pack created: {prepare_job(args.episode, args.out, args.profile, args.daily_budget)}")
    else:
        print(f"Flow video assembled: {assemble_job(args.job, args.clips_dir, args.audio, args.out)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
