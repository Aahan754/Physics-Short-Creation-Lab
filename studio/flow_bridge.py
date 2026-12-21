"""Free, manual Google Flow handoff for the Physics Shorts Studio.

Flow has no published public API. This module deliberately does not automate
Google login, browser sessions, or private endpoints. It prepares scene prompts
and assembles clips that the user downloads from Flow.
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
CLIP_EXTENSIONS = {".mp4", ".mov", ".m4v", ".webm"}
GLOBAL_STYLE = (
    "Create an original, polished vertical short-form story animation. "
    "Use expressive, simple graphic stick-figure characters with clean bold "
    "silhouettes and readable poses, staged inside richly detailed dimensional "
    "environments. Use cinematic composition, motivated camera movement, "
    "clear depth separation, appealing lighting, strong visual cause-and-effect, "
    "and purposeful action. Keep character design, proportions, line weight, "
    "wardrobe, and color identity consistent across every shot. Make action "
    "physically legible and emotionally readable. No logos, copied characters, "
    "on-screen text, subtitles, watermarks, or extra limbs."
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

def _scene_seconds(scene: dict[str, Any]) -> float:
    try:
        value = float(scene.get("seconds", 4) or 4)
    except (TypeError, ValueError):
        value = 4.0
    return max(1.0, min(12.0, value))

def _actors(scene: dict[str, Any]) -> list[dict[str, Any]]:
    value = scene.get("actors")
    return [actor for actor in value if isinstance(actor, dict)][:4] if isinstance(value, list) else []

def _scene_prompt(scene: dict[str, Any], index: int, total: int, title: str) -> str:
    camera = scene.get("camera") if isinstance(scene.get("camera"), dict) else {}
    visual = str(scene.get("visual", scene.get("visual_proof", "Show the story action clearly.")))
    proof = str(scene.get("visual_proof", visual))
    cast = []
    for actor in _actors(scene):
        cast.append(
            "- Role: {role}; action: {action}; emotion: {emotion}; position: {x}; scale: {scale}.".format(
                role=str(actor.get("role", "character")),
                action=str(actor.get("action", "react")),
                emotion=str(actor.get("emotion", "curious")),
                x=actor.get("x", "center"),
                scale=actor.get("scale", 1),
            )
        )
    return (
        f"PROJECT: {title}\nSHOT: {index:02d} of {total:02d}\n"
        f"SHOT DURATION: {_scene_seconds(scene):g} seconds.\n\n"
        f"STYLE LOCK: {GLOBAL_STYLE}\n\n"
        "CHARACTER CONTINUITY: Match supplied character reference images exactly. "
        "Preserve head shape, body proportions, face, line thickness, colors, and silhouette. "
        "Do not redesign characters between shots.\n\n"
        f"SCENE PURPOSE: {scene.get('story_purpose', 'story beat')}.\n"
        f"SETTING: {scene.get('setting', 'cinematic science environment')}.\n"
        f"VISIBLE ACTION: {visual}\nVISUAL PROOF: {proof}\n"
        f"PHYSICS / OBJECT MOTION: {scene.get('physics_visual', 'Show believable, readable physical motion.')}\n"
        f"ACTOR DIRECTION: {scene.get('action', 'demonstrate')}\nCAST:\n"
        f"{chr(10).join(cast) if cast else '- Keep the same established protagonist design.'}\n"
        f"CAMERA: {camera.get('shot', 'medium')} shot, {camera.get('move', 'track')} movement, "
        f"focus on {camera.get('focus', 'main action')}. Keep important action in the central safe area of a 9:16 frame.\n"
        f"NARRATION CONTEXT (do not render as text): {scene.get('narration_line', '')}\n\n"
        "End on a clear pose or visual state that can cut cleanly into the next shot. "
        "No text, labels, captions, speech bubbles, UI, or credits."
    )

def prepare_job(episode_path: str | Path, output_dir: str | Path) -> Path:
    source = Path(episode_path)
    script = _load_script(source)
    title = str(script.get("title", script.get("topic", "Physics short")))
    destination = Path(output_dir).expanduser().resolve()
    (destination / "prompts").mkdir(parents=True, exist_ok=True)
    (destination / "reference").mkdir(parents=True, exist_ok=True)
    (destination / "clips").mkdir(parents=True, exist_ok=True)
    scene_rows = []
    roles: dict[str, dict[str, str]] = {}
    for index, raw in enumerate(script["scenes"], start=1):
        scene = raw if isinstance(raw, dict) else {}
        scene_id = f"scene_{index:02d}"
        duration = _scene_seconds(scene)
        prompt_path = destination / "prompts" / f"{scene_id}.txt"
        prompt_path.write_text(_scene_prompt(scene, index, len(script["scenes"]), title) + "\n", encoding="utf-8")
        scene_rows.append({
            "id": scene_id, "index": index, "duration_seconds": duration,
            "prompt_file": f"prompts/{scene_id}.txt",
            "expected_clip": f"clips/{scene_id}.mp4",
            "visual": str(scene.get("visual", scene.get("visual_proof", "")))[:500],
        })
        for actor in _actors(scene):
            role = re.sub(r"[^a-zA-Z0-9_-]+", "-", str(actor.get("role", "hero"))).strip("-_")[:48] or "hero"
            roles.setdefault(role, {
                "role": str(actor.get("role", role)),
                "baseline": str(actor.get("emotion", "curious")),
            })
    bible = [
        f"# Character continuity bible — {title}", "",
        "Create original character reference images in Flow before generating scenes.",
        "Attach the same approved reference image(s) to every scene.",
        "Keep proportions, face design, line weight, and colors unchanged.", "",
    ]
    for role, data in roles.items():
        bible.extend([f"## {data['role']}", f"- Baseline expression: {data['baseline']}.",
                      "- Reuse the same master reference image in every shot.", ""])
    if not roles:
        bible.extend(["## Protagonist", "- One original expressive stick-figure hero.",
                      "- Reuse the same master reference image in every shot.", ""])
    (destination / "character_bible.md").write_text("\n".join(bible), encoding="utf-8")
    manifest = {
        "schema_version": 1, "provider": "google_flow_manual", "api_mode": False,
        "title": title, "source_episode": source.name, "aspect_ratio": "9:16",
        "target_width": WIDTH, "target_height": HEIGHT, "target_fps": FPS,
        "total_duration_seconds": round(sum(x["duration_seconds"] for x in scene_rows), 2),
        "scene_count": len(scene_rows), "scenes": scene_rows,
        "publishing_authorized": False, "human_review_required": True,
    }
    (destination / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    lines = [
        f"# Google Flow scene pack — {title}", "",
        "Free/manual handoff pack; Flow has no published public API.",
        "Generate one shot per prompt, attach the same character references,",
        "download each clip, and rename it to the expected filename.", "",
        "## Generation order",
    ]
    lines.extend(f"{x['index']}. {x['id']} — {x['duration_seconds']:g}s — {x['prompt_file']}" for x in scene_rows)
    lines.extend(["", "## Assembly", "After placing clips in the clips folder, run:",
                  "python -m studio.flow_bridge assemble --job <job-dir>",
                  "", "Review the final MP4 manually. This tool never publishes it."])
    (destination / "FLOW_README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return destination

def _read_manifest(job: Path) -> dict[str, Any]:
    try:
        value = json.loads((job / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Invalid Flow job manifest in {job}: {exc}") from exc
    if not isinstance(value, dict) or value.get("schema_version") != 1:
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
            durations.append(_scene_seconds({"seconds": scene.get("duration_seconds", 4)}))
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
    parser = argparse.ArgumentParser(description="Prepare free Google Flow prompts and assemble downloaded clips.")
    sub = parser.add_subparsers(dest="command", required=True)
    prep = sub.add_parser("prepare", help="Create a Flow prompt/reference pack from episode.json.")
    prep.add_argument("episode")
    prep.add_argument("--out", default="output/flow-job")
    assembly = sub.add_parser("assemble", help="Assemble downloaded Flow clips into a vertical MP4.")
    assembly.add_argument("--job", required=True)
    assembly.add_argument("--clips-dir")
    assembly.add_argument("--audio")
    assembly.add_argument("--out")
    args = parser.parse_args(argv)
    if args.command == "prepare":
        print(f"Flow job pack created: {prepare_job(args.episode, args.out)}")
    else:
        print(f"Flow video assembled: {assemble_job(args.job, args.clips_dir, args.audio, args.out)}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
