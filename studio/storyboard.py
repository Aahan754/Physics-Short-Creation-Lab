"""Story-first animation planning and timeline compiler.

A scene is a dramatic beat, not a decorative background. The compiler turns
agent-authored scene intent into a deterministic frame timeline with actors,
physical demonstrations, camera language, and continuity defaults.
"""
from __future__ import annotations

import re

ACTIONS = {"walk", "run", "jump", "fall", "push", "pull", "point", "think", "throw", "catch", "brace", "react", "demonstrate"}
EMOTIONS = {"curious", "happy", "surprised", "worried", "confident", "angry", "afraid", "focused", "laughing"}
SHOTS = {"wide", "medium", "close", "macro", "low_angle", "overhead", "over_shoulder"}
MOVES = {"track", "push_in", "pull_out", "pan", "orbit", "crane", "tilt", "reveal", "follow"}
PHYSICS = {"gravity", "air_resistance", "projectile", "orbit", "wave", "refraction", "circuit", "magnetism", "collision", "inertia", "pressure", "buoyancy", "energy", "generic"}
PALETTES = [(239, 113, 86), (92, 177, 218), (194, 155, 232), (238, 185, 78), (105, 190, 145)]
PURPOSES = {"hook", "setup", "ridicule", "escalation", "experiment", "reveal", "payoff", "analogy", "loop"}


def infer_physics(scene):
    explicit = str(scene.get("physics_visual", "")).lower().replace("-", "_").replace(" ", "_")
    if explicit in PHYSICS:
        return explicit
    text = " ".join(str(scene.get(k, "")) for k in ("visual", "caption", "action", "narration_line")).lower()
    rules = [
        ("air_resistance", ("air resistance", "drag", "terminal velocity")),
        ("refraction", ("refraction", "refract", "light bends", "snell")),
        ("circuit", ("circuit", "electric current", "voltage", "resistor", "battery")),
        ("magnetism", ("magnet", "magnetic field")),
        ("wave", ("wave", "frequency", "wavelength", "sound")),
        ("orbit", ("orbit", "satellite", "planet")),
        ("projectile", ("projectile", "trajectory", "thrown")),
        ("collision", ("collision", "momentum", "crash", "bounce")),
        ("inertia", ("inertia", "keeps moving", "resists change")),
        ("pressure", ("pressure", "compressed", "fluid")),
        ("buoyancy", ("buoyancy", "float", "sink")),
        ("energy", ("energy", "thermal", "heat", "work")),
        ("gravity", ("gravity", "fall", "drop", "weight", "free fall")),
    ]
    return next((kind for kind, words in rules if any(w in text for w in words)), "generic")


def _actor(value, index):
    value = value if isinstance(value, dict) else {}
    action = str(value.get("action", "react")).lower()
    emotion = str(value.get("emotion", "curious")).lower()
    role = str(value.get("role", "protagonist" if index == 0 else f"support_{index}"))[:32]
    role_color = PALETTES[sum(ord(ch) for ch in role) % len(PALETTES)]
    return {
        "role": role,
        "action": action if action in ACTIONS else "react",
        "emotion": emotion if emotion in EMOTIONS else "curious",
        "x": max(0.12, min(0.88, float(value.get("x", 0.34 if index == 0 else 0.68)))),
        "scale": max(0.45, min(1.35, float(value.get("scale", 1.0 if index == 0 else 0.72)))),
        "color": role_color,
    }


def normalize_scene(scene, index, previous_cast=None):
    scene = scene if isinstance(scene, dict) else {}
    text = " ".join(str(scene.get(k, "")) for k in ("visual", "action", "caption"))
    action = str(scene.get("action", "walk")).lower()
    if action not in ACTIONS:
        action = "walk"
    camera = scene.get("camera") if isinstance(scene.get("camera"), dict) else {}
    shot = str(camera.get("shot", ["wide", "medium", "close", "overhead", "low_angle"][index % 5])).lower()
    move = str(camera.get("move", ["track", "push_in", "pan", "orbit", "follow"][index % 5])).lower()
    actors = scene.get("actors") if isinstance(scene.get("actors"), list) else []
    if not actors:
        actors = [{"role": "hero", "action": action, "emotion": "surprised" if action in {"fall", "jump"} else "curious", "x": 0.34, "scale": 1.0}]
        if any(word in text.lower() for word in ("crowd", "they", "friend", "rival", "scientist", "people", "laugh", "watch")) or index % 2 == 1:
            actors.append({"role": "witness", "action": "react", "emotion": "surprised", "x": 0.72, "scale": 0.72})
    actors = [_actor(a, i) for i, a in enumerate(actors[:4])]
    props = scene.get("props") if isinstance(scene.get("props"), list) else []
    if not props:
        props = [{"kind": infer_physics(scene), "motion": "demonstrate", "x": 0.60, "y": 0.57}]
    normalized_props = []
    for p in props[:4]:
        p = p if isinstance(p, dict) else {}
        normalized_props.append({
            "kind": str(p.get("kind", infer_physics(scene))).lower()[:32],
            "motion": str(p.get("motion", "demonstrate")).lower()[:32],
            "x": max(0.15, min(0.88, float(p.get("x", 0.60)))),
            "y": max(0.22, min(0.76, float(p.get("y", 0.57)))),
        })
    camera["shot"] = shot if shot in SHOTS else "medium"
    camera["move"] = move if move in MOVES else "track"
    camera["focus"] = str(camera.get("focus", "hero"))[:32]
    purpose = str(scene.get("story_purpose", ["hook", "setup", "escalation", "experiment", "reveal", "payoff"][min(index, 5)])).lower()
    if purpose not in PURPOSES:
        purpose = "hook" if index == 0 else "payoff" if index == 5 else "escalation"
    return {
        **scene,
        "action": action,
        "actors": actors,
        "props": normalized_props,
        "physics_visual": infer_physics(scene),
        "camera": camera,
        "story_purpose": purpose,
        "narration_line": str(scene.get("narration_line", scene.get("visual", "")))[:320],
        "visual_proof": str(scene.get("visual_proof", scene.get("visual", "")))[:240],
        "seconds": max(1.0, min(12.0, float(scene.get("seconds", 4) or 4))),
        "setting": str(scene.get("setting", "cinematic science environment"))[:120],
    }


def compile_storyboard(script, seconds, fps):
    """Return a validated, frame-addressable storyboard while preserving legacy scene JSON."""
    raw = script.get("scenes") if isinstance(script, dict) else None
    if not isinstance(raw, list) or not raw:
        raw = [{"visual": "A curious scientist discovers a physics mystery", "caption": "THE MYSTERY", "action": "think", "setting": "science laboratory"}]
    scenes = [normalize_scene(s, i) for i, s in enumerate(raw[:10])]
    total_frames = max(1, int(seconds * fps))
    total_weight = sum(s["seconds"] for s in scenes)
    cursor = 0
    for i, scene in enumerate(scenes):
        start = cursor
        end = total_frames if i == len(scenes) - 1 else min(total_frames, start + max(1, round(total_frames * scene["seconds"] / total_weight)))
        scene["start_frame"] = start
        scene["end_frame"] = max(start + 1, end)
        cursor = scene["end_frame"]
    scenes[-1]["end_frame"] = total_frames
    shots = {s["camera"]["shot"] for s in scenes}
    physics = {s["physics_visual"] for s in scenes}
    purposes = {s["story_purpose"] for s in scenes}
    camera_moves = {s["camera"]["move"] for s in scenes}
    return {
        "title": str(script.get("title", "A PHYSICS MYSTERY")),
        "scenes": scenes,
        "total_frames": total_frames,
        "fps": fps,
        "quality": {
            "scene_count": len(scenes),
            "distinct_shot_sizes": len(shots),
            "physics_modes": sorted(physics),
            "camera_moves": sorted(camera_moves),
            "story_purposes": sorted(purposes),
            "has_story_purposes": all(s["story_purpose"] in PURPOSES for s in scenes),
            "has_visual_proofs": all(bool(s["visual_proof"]) for s in scenes),
            "has_hook_reveal_payoff": {"hook", "reveal", "payoff"}.issubset(purposes),
        },
    }
