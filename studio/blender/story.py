"""Blender-independent storyboard validation and frame scheduling.

The same scene contract used by studio.storyboard is accepted here, but this
module deliberately uses only the Python standard library so CI can test it
without installing Blender.
"""
from __future__ import annotations

import math
import copy

ACTIONS = {"walk", "run", "jump", "fall", "push", "pull", "point", "think",
           "throw", "catch", "brace", "react", "demonstrate", "celebrate", "stumble"}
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
        actors = copy.deepcopy(raw.get("actors", []))
        props = copy.deepcopy(raw.get("props", []))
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
            actor_x = float(actor.get("x", 0.3))
            actor_scale = float(actor.get("scale", 1.0))
            if not math.isfinite(actor_x) or not math.isfinite(actor_scale):
                raise ValueError(f"Scene {index + 1} actor position and scale must be finite")
            actor["x"] = max(0.08, min(0.92, actor_x))
            actor["scale"] = max(0.55, min(1.25, actor_scale))
        for prop in beat["props"]:
            prop_x = float(prop.get("x", 0.65))
            prop_y = float(prop.get("y", 0.5))
            if not math.isfinite(prop_x) or not math.isfinite(prop_y):
                raise ValueError(f"Scene {index + 1} prop position must be finite")
            prop["x"] = max(0.08, min(0.92, prop_x))
            prop["y"] = max(0.15, min(0.85, prop_y))
        clean.append(beat)
        total_seconds += duration

    # Require an actual story arc, not a collection of unrelated animated shots.
    purposes = {beat["story_purpose"] for beat in clean}
    if "hook" not in purposes or "reveal" not in purposes or "payoff" not in purposes:
        raise ValueError("Episode must contain hook, reveal, and payoff beats")

    episode_physics = payload.get("physics")
    if episode_physics is not None and not isinstance(episode_physics, dict):
        raise ValueError("episode physics must be an object")
    if episode_physics is not None:
        for beat in clean:
            beat["physics"] = copy.deepcopy(episode_physics)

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


def bounce_peak_heights(beat_index, base_peaks=(2.65, 1.85, 1.30, 0.92, 0.66),
                        height_retention=0.82):
    """Return lower rebound heights as the same experiment progresses across beats.

    Height retention is an authored visual parameter (not a universal material
    constant); it keeps the teaching sequence visibly cumulative instead of
    resetting every scene to the same first-bounce height.
    """
    if not isinstance(beat_index, int) or beat_index < 0:
        raise ValueError("beat_index must be a non-negative integer")
    retention = float(height_retention)
    if not math.isfinite(retention) or not 0.0 < retention <= 1.0:
        raise ValueError("height_retention must be in (0, 1]")
    return [round(float(peak) * retention ** beat_index, 4) for peak in base_peaks]
