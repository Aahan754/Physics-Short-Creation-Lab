"""Blender-independent storyboard validation and frame scheduling.

The same scene contract used by studio.storyboard is accepted here, but this
module deliberately uses only the Python standard library so CI can test it
without installing Blender.
"""
from __future__ import annotations

import math

ACTIONS = {"walk", "run", "jump", "fall", "push", "pull", "point", "think",
           "throw", "catch", "brace", "react", "demonstrate"}
EMOTIONS = {"curious", "happy", "surprised", "worried", "confident", "angry",
            "afraid", "focused", "laughing"}
SHOTS = {"wide", "medium", "close", "macro", "low_angle", "overhead", "over_shoulder"}
MOVES = {"track", "push_in", "pull_out", "pan", "orbit", "crane", "tilt", "reveal", "follow"}
MOTIONS = {"fall", "drop", "launch", "rise", "push", "roll", "travel", "bounce", "swing", "orbit", "hold"}
PURPOSES = {"hook", "setup", "ridicule", "escalation", "experiment", "reveal", "payoff", "analogy", "loop"}


def compile_episode(payload, fps=24, minimum_scenes=3):
    """Validate an episode and return deterministic, frame-addressable beats."""
    if not isinstance(payload, dict):
        raise ValueError("Episode must be a JSON object")
    scenes = payload.get("scenes")
    if not isinstance(scenes, list) or len(scenes) < minimum_scenes or len(scenes) > 10:
        raise ValueError(f"Episode needs {minimum_scenes}-10 scenes")
    if not 12 <= int(fps) <= 60:
        raise ValueError("FPS must be between 12 and 60")

    clean, total_seconds = [], 0.0
    for index, raw in enumerate(scenes):
        if not isinstance(raw, dict):
            raise ValueError(f"Scene {index + 1} must be an object")
        duration = float(raw.get("seconds", 4))
        if not math.isfinite(duration) or not 1.0 <= duration <= 12.0:
            raise ValueError(f"Scene {index + 1} duration must be 1-12 seconds")
        purpose = str(raw.get("story_purpose", "setup")).lower()
        if purpose not in PURPOSES:
            raise ValueError(f"Scene {index + 1} has invalid story_purpose: {purpose}")
        camera = raw.get("camera") if isinstance(raw.get("camera"), dict) else {}
        shot = str(camera.get("shot", "medium")).lower()
        move = str(camera.get("move", "track")).lower()
        if shot not in SHOTS or move not in MOVES:
            raise ValueError(f"Scene {index + 1} has invalid camera direction")
        actors = raw.get("actors", [])
        props = raw.get("props", [])
        if not isinstance(actors, list) or not 1 <= len(actors) <= 2:
            raise ValueError(f"Scene {index + 1} needs 1-2 supported character roles")
        if not isinstance(props, list) or not 1 <= len(props) <= 2:
            raise ValueError(f"Scene {index + 1} needs 1-2 physical props")
        for actor in actors:
            if not isinstance(actor, dict) or actor.get("action", "react") not in ACTIONS:
                raise ValueError(f"Scene {index + 1} has an unsupported actor action")
            if actor.get("emotion", "curious") not in EMOTIONS:
                raise ValueError(f"Scene {index + 1} has an unsupported actor emotion")
        for prop in props:
            if not isinstance(prop, dict) or prop.get("motion", "hold") not in MOTIONS:
                raise ValueError(f"Scene {index + 1} has an unsupported prop motion")
        proof = str(raw.get("visual_proof", "")).strip()
        narration = str(raw.get("narration_line", "")).strip()
        if not proof or not narration:
            raise ValueError(f"Scene {index + 1} needs narration_line and visual_proof")
        beat = dict(raw)
        beat["seconds"] = duration
        beat["story_purpose"] = purpose
        beat["camera"] = {**camera, "shot": shot, "move": move}
        beat["actors"] = actors
        beat["props"] = props
        for actor in beat["actors"]:
            actor["x"] = max(0.08, min(0.92, float(actor.get("x", 0.3))))
            actor["scale"] = max(0.55, min(1.25, float(actor.get("scale", 1.0))))
        for prop in beat["props"]:
            prop["x"] = max(0.08, min(0.92, float(prop.get("x", 0.65))))
            prop["y"] = max(0.15, min(0.85, float(prop.get("y", 0.5))))
        clean.append(beat)
        total_seconds += duration

    # Require an actual story arc, not a collection of unrelated animated shots.
    purposes = {beat["story_purpose"] for beat in clean}
    if "hook" not in purposes or "reveal" not in purposes or "payoff" not in purposes:
        raise ValueError("Episode must contain hook, reveal, and payoff beats")

    total_frames = max(1, round(total_seconds * fps))
    cursor = 1
    elapsed = 0.0
    for index, beat in enumerate(clean):
        start = cursor
        elapsed += beat["seconds"]
        end = total_frames + 1 if index == len(clean) - 1 else 1 + round(elapsed * fps)
        beat["start_frame"] = start
        beat["end_frame"] = max(start + 1, end)
        cursor = beat["end_frame"]
    clean[-1]["end_frame"] = total_frames + 1
    return {
        "title": str(payload.get("title", "THE PHYSICS FILES")),
        "narration": str(payload.get("narration", "")),
        "fps": fps,
        "total_seconds": total_seconds,
        "total_frames": total_frames,
        "scenes": clean,
    }
