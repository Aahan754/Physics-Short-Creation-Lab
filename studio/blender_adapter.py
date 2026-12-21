"""Strict adapter from approved canonical shot plans to Blender scenes.

The canonical package must contain explicit actor actions, prop motions and
camera choices for every shot. This module intentionally performs no keyword
matching or silent defaults for visual direction.
"""
from __future__ import annotations
from typing import Any

PURPOSE_MAP = {
    "hook": "hook", "setup": "setup", "question": "escalation",
    "ridicule": "ridicule", "escalation": "escalation",
    "experiment": "experiment", "reveal": "reveal",
    "explanation": "analogy", "analogy": "analogy",
    "proof": "experiment", "payoff": "payoff", "loop": "loop",
}

def canonical_to_story(package: dict[str, Any], manifest: dict[str, Any]) -> dict[str, Any]:
    """Translate explicit canonical visual plans while preserving manifest timing."""
    beats = {beat["id"]: beat for beat in package["editorial"]["beats"]}
    scenes = []
    for task in manifest["shots"]:
        beat = beats[task["beat_id"]]
        visual = task.get("visual_plan")
        if not isinstance(visual, dict):
            raise ValueError(f"Shot {task['shot_id']} has no explicit visual_plan")
        camera = visual.get("camera")
        actors = visual.get("actors")
        props = visual.get("props")
        if not isinstance(camera, dict) or not isinstance(actors, list) or not actors or not isinstance(props, list) or not props:
            raise ValueError(f"Shot {task['shot_id']} has incomplete visual_plan")
        purpose = beat["purpose"]
        if purpose not in PURPOSE_MAP:
            raise ValueError(f"Shot {task['shot_id']} uses unsupported editorial purpose {purpose!r}")
        scene = {
            "story_purpose": PURPOSE_MAP[purpose],
            "seconds": task["frame_count"] / package.get("fps", 24),
            "narration_line": beat["narration_line"],
            "visual_proof": beat["visual_proof"],
            "caption": purpose.replace("_", " ").upper(),
            "physics_visual": visual.get("physics_visual", ""),
            "actors": actors,
            "props": props,
            "camera": camera,
        }
        if isinstance(visual.get("physics"), dict):
            scene["physics"] = visual["physics"]
        scenes.append(scene)
    return {"title": package["topic"], "narration": package["editorial"]["narration"], "scenes": scenes}
