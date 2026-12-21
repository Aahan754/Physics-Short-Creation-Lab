"""Production gates for the Blender Shorts line.

Preflight is deliberately Blender-free and runs before the expensive render.
Delivery mode validates the numbered frame sequence and encoded MP4. Neither
mode can certify visual storytelling; a human review remains mandatory.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
from pathlib import Path

try:
    from PIL import Image
except ImportError:  # preflight must work before optional image tooling is needed
    Image = None

try:
    from .story import compile_episode
except ImportError:  # direct script execution from studio/blender
    from story import compile_episode


def _normalise(text: object) -> str:
    return re.sub(r"\\s+", " ", str(text or "").strip()).casefold()


def validate_story(payload: dict) -> dict:
    plan = compile_episode(payload, fps=int(payload.get("fps", 24)))
    scenes = plan["scenes"]
    narration = _normalise(plan.get("narration", ""))
    words = narration.split()
    if len(words) < 60:
        raise ValueError("Narration must contain at least 60 words for a complete beginner-first short")
    purposes = [scene["story_purpose"] for scene in scenes]
    if purposes[0] != "hook" or "reveal" not in purposes or "payoff" not in purposes:
        raise ValueError("Story arc must start with hook and include reveal and payoff")

    missing = []
    for index, scene in enumerate(scenes, 1):
        line = _normalise(scene.get("narration_line"))
        proof = str(scene.get("visual_proof", "")).strip()
        if not line or line not in narration:
            missing.append(f"scene {index}: narration_line must be an exact excerpt of master narration")
        if len(proof.split()) < 9:
            missing.append(f"scene {index}: visual_proof needs at least 9 descriptive words")
        if not str(scene.get("physics_visual", "")).strip():
            missing.append(f"scene {index}: physics_visual is required")
        if not scene.get("actors") or not scene.get("props"):
            missing.append(f"scene {index}: at least one actor and one teaching prop are required")
        camera = scene.get("camera", {})
        if not camera.get("shot") or not camera.get("move"):
            missing.append(f"scene {index}: camera shot and motivated move are required")
    if missing:
        raise ValueError("Preflight failed: " + "; ".join(missing))

    return {
        "passed": True,
        "title": plan["title"],
        "scene_count": len(scenes),
        "duration_seconds": round(plan["total_seconds"], 3),
        "total_frames": plan["total_frames"],
        "fps": plan["fps"],
        "narration_words": len(words),
        "story_purposes": purposes,
        "human_review_required": True,
        "publishing_authorized": False,
    }


def validate_frames(directory: str, expected: int, width: int, height: int) -> dict:
    if Image is None:
        raise RuntimeError("Pillow is required for delivery frame validation")
    root = Path(directory)
    actual = list(root.glob("frame_*.png"))
    if len(actual) != expected:
        raise ValueError(f"Expected exactly {expected} frames; found {len(actual)}")
    invalid = []
    for number in range(1, expected + 1):
        path = root / f"frame_{number:04d}.png"
        if not path.is_file():
            invalid.append(number)
            continue
        try:
            with Image.open(path) as image:
                image.verify()
            with Image.open(path) as image:
                if image.format != "PNG" or image.size != (width, height):
                    invalid.append(number)
        except Exception:
            invalid.append(number)
    if invalid:
        raise ValueError(f"Missing, corrupt, or wrong-size frames: {invalid[:20]}")
    return {"passed": True, "frame_count": expected, "frame_size": [width, height]}


def validate_video(path: str, expected_seconds: float, fps: int, width: int, height: int) -> dict:
    if not os.path.isfile(path) or os.path.getsize(path) < 100_000:
        raise ValueError("Final video is missing or implausibly small")
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
        check=True, capture_output=True, text=True,
    )
    data = json.loads(result.stdout)
    streams = data.get("streams", [])
    videos = [stream for stream in streams if stream.get("codec_type") == "video"]
    audios = [stream for stream in streams if stream.get("codec_type") == "audio"]
    if len(videos) != 1 or not audios:
        raise ValueError("Delivery requires exactly one video stream and at least one audio stream")
    video = videos[0]
    if (video.get("width"), video.get("height")) != (width, height):
        raise ValueError(f"Expected {width}x{height}; got {video.get('width')}x{video.get('height')}")
    if video.get("codec_name") != "h264":
        raise ValueError(f"Expected H.264 video; got {video.get('codec_name')}")
    rate = video.get("avg_frame_rate", "0/1").split("/")
    actual_fps = float(rate[0]) / float(rate[1]) if len(rate) == 2 and float(rate[1]) else 0
    if not math.isfinite(actual_fps) or abs(actual_fps - fps) > 0.01:
        raise ValueError(f"Expected {fps} fps; got {actual_fps}")
    duration = float(data.get("format", {}).get("duration", 0))
    if abs(duration - expected_seconds) > max(1.0, expected_seconds * 0.04):
        raise ValueError(f"Video duration {duration:.2f}s differs from storyboard {expected_seconds:.2f}s")
    return {
        "passed": True, "duration_seconds": round(duration, 3),
        "width": width, "height": height, "fps": actual_fps,
        "video_codec": video.get("codec_name"),
        "audio_codecs": sorted({stream.get("codec_name", "unknown") for stream in audios}),
        "file_bytes": os.path.getsize(path),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("preflight", "delivery"), required=True)
    parser.add_argument("--story", required=True)
    parser.add_argument("--report", required=True)
    parser.add_argument("--frames", default="output/3d_frames")
    parser.add_argument("--video", default="output/blender-stickman-prototype.mp4")
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--frame-width", type=int, default=720)
    parser.add_argument("--frame-height", type=int, default=1280)
    args = parser.parse_args()

    payload = json.loads(Path(args.story).read_text(encoding="utf-8"))
    story_report = validate_story(payload)
    report = {"schema_version": 2, "mode": args.mode, "story": story_report,
              "human_review_required": True, "publishing_authorized": False}
    if args.mode == "delivery":
        report["frames"] = validate_frames(
            args.frames, story_report["total_frames"], args.frame_width, args.frame_height
        )
        report["video"] = validate_video(
            args.video, story_report["duration_seconds"], story_report["fps"],
            args.width, args.height,
        )
    Path(args.report).parent.mkdir(parents=True, exist_ok=True)
    Path(args.report).write_text(json.dumps(report, indent=2) + "\\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
