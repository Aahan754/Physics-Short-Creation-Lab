"""Deterministic acceptance gates for Blender episode packages."""
import argparse, json, os, re, subprocess
from pathlib import Path
from PIL import Image, ImageChops, ImageStat


def validate_story(plan):
    scenes = plan.get("scenes")
    if not isinstance(scenes, list) or len(scenes) < 6:
        raise ValueError("Production episode needs at least six authored story beats")
    purposes = [s.get("story_purpose") for s in scenes]
    if purposes[0] != "hook" or "reveal" not in purposes or "payoff" not in purposes:
        raise ValueError("Story arc must open with hook and include reveal and payoff")
    narration = re.sub(r"\s+", " ", str(plan.get("narration", "")).strip()).lower()
    if len(narration.split()) < 75:
        raise ValueError("Narration is too short for a complete short-form story")
    errors, roles = [], set()
    for i, scene in enumerate(scenes, 1):
        line = re.sub(r"\s+", " ", str(scene.get("narration_line", "")).strip()).lower()
        if not line or line not in narration:
            errors.append(f"beat {i}: narration line is not an exact excerpt of master narration")
        if len(str(scene.get("visual_proof", "")).split()) < 9:
            errors.append(f"beat {i}: visual proof is too vague")
        if not scene.get("actors") or not scene.get("props"):
            errors.append(f"beat {i}: missing actor or teaching prop")
        camera = scene.get("camera", {})
        if not camera.get("move") or not camera.get("shot"):
            errors.append(f"beat {i}: missing camera direction")
        roles.update(str(a.get("role", "")) for a in scene.get("actors", []))
    if errors:
        raise ValueError("Story acceptance failed: " + "; ".join(errors))
    return {"passed": True, "scene_count": len(scenes), "story_purposes": purposes,
            "distinct_actor_roles": sorted(roles), "narration_words": len(narration.split())}


def validate_frames(directory, expected, width, height):
    root = Path(directory)
    files = list(root.glob("frame_*.png"))
    if len(files) != expected:
        raise ValueError(f"Expected {expected} frames; found {len(files)}")
    bad = []
    for n in range(1, expected + 1):
        p = root / f"frame_{n:04d}.png"
        try:
            with Image.open(p) as im:
                im.verify()
            with Image.open(p) as im:
                if im.size != (width, height):
                    bad.append(n)
        except Exception:
            bad.append(n)
    if bad:
        raise ValueError(f"Missing, corrupt, or wrong-size frames: {bad[:20]}")
    return {"passed": True, "frame_count": expected, "frame_size": [width, height]}


def validate_video(path, expected_seconds, fps, width, height):
    if not os.path.isfile(path) or os.path.getsize(path) < 100000:
        raise ValueError("Final video missing or implausibly small")
    raw = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                          "-of", "json", path], check=True, capture_output=True, text=True).stdout
    data = json.loads(raw)
    streams = data.get("streams", [])
    videos = [s for s in streams if s.get("codec_type") == "video"]
    audios = [s for s in streams if s.get("codec_type") == "audio"]
    if len(videos) != 1 or not audios:
        raise ValueError("Delivery needs exactly one video stream and at least one audio stream")
    v = videos[0]
    if (v.get("width"), v.get("height")) != (width, height):
        raise ValueError(f"Expected {width}x{height}, got {v.get('width')}x{v.get('height')}")
    if v.get("codec_name") != "h264":
        raise ValueError(f"Expected H.264, got {v.get('codec_name')}")
    rate = v.get("avg_frame_rate", "0/1").split("/")
    actual_fps = float(rate[0]) / max(1.0, float(rate[1]))
    if abs(actual_fps - fps) > 0.01:
        raise ValueError(f"Expected {fps} fps, got {actual_fps}")
    duration = float(data.get("format", {}).get("duration", 0))
    if abs(duration - expected_seconds) > max(1.0, expected_seconds * 0.04):
        raise ValueError(f"Video duration {duration:.2f}s differs from storyboard {expected_seconds:.2f}s")
    return {"passed": True, "duration_seconds": round(duration, 3), "width": width,
            "height": height, "fps": actual_fps, "video_codec": v.get("codec_name"),
            "audio_codecs": sorted({s.get("codec_name", "unknown") for s in audios}),
            "file_bytes": os.path.getsize(path)}


def motion_diagnostics(directory, expected, count=48):
    root = Path(directory)
    indices = sorted(set(round(i * (expected - 1) / max(1, count - 1)) + 1 for i in range(count)))
    frames = []
    for n in indices:
        with Image.open(root / f"frame_{n:04d}.png") as im:
            frames.append(im.convert("L").resize((96, 170)))
    changes = [sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) / 255.0
               for a, b in zip(frames, frames[1:])]
    return {"sampled_pairs": len(changes),
            "near_static_pair_fraction": round(sum(x < 0.0015 for x in changes) / max(1, len(changes)), 4),
            "mean_normalized_change": round(sum(changes) / max(1, len(changes)), 5),
            "note": "Diagnostic only; camera drift is not a substitute for acting or visual explanation."}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--storyboard", required=True); p.add_argument("--frames", required=True)
    p.add_argument("--video", required=True); p.add_argument("--report", required=True)
    p.add_argument("--width", type=int, default=1080); p.add_argument("--height", type=int, default=1920)\n    p.add_argument("--frame-width", type=int, default=720); p.add_argument("--frame-height", type=int, default=1280)
    p.add_argument("--fps", type=int, default=24); a = p.parse_args()
    plan = json.loads(Path(a.storyboard).read_text(encoding="utf-8"))
    expected, seconds = int(plan["total_frames"]), float(plan["total_seconds"])
    report = {"schema_version": 1, "story": validate_story(plan),
              "frames": validate_frames(a.frames, expected, a.frame_width, a.frame_height),
              "video": validate_video(a.video, seconds, a.fps, a.width, a.height),
              "motion_diagnostics": motion_diagnostics(a.frames, expected),
              "human_review_required": True, "publishing_authorized": False}
    Path(a.report).write_text(json.dumps(report, indent=2) + "\\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
