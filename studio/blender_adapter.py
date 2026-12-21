"""Translate canonical episode packages into the reusable Blender story contract."""
from __future__ import annotations
from typing import Any

ACTION_RULES = (
    (("catch", "grab"), "catch"), (("throw", "toss"), "throw"),
    (("push", "press"), "push"), (("pull", "drag"), "pull"),
    (("jump", "leap"), "jump"), (("fall", "drop", "collapse"), "stumble"),
    (("run", "chase"), "run"), (("walk", "approach", "move"), "walk"),
    (("point", "direct", "focus", "attention"), "point"),
    (("celebrate", "success", "cheer"), "celebrate"),
    (("demonstrate", "show", "reveal", "explain"), "demonstrate"),
)
CAMERA_SHOTS = (
    (("macro", "contact", "detail", "impact"), "macro"),
    (("close", "push toward", "isolate"), "close"),
    (("overhead", "above"), "overhead"),
    (("wide", "establish", "compare"), "wide"),
    (("low angle", "low-angle"), "low_angle"),
)
CAMERA_MOVES = (
    (("track", "follow"), "follow"), (("push", "toward"), "push_in"),
    (("pull", "back", "reveal"), "pull_out"), (("pan", "across"), "pan"),
    (("orbit", "around"), "orbit"), (("crane", "rise"), "crane"), (("tilt",), "tilt"),
)

def _match(text: str, rules: tuple, default: str) -> str:
    value = text.lower()
    for needles, result in rules:
        if any(needle in value for needle in needles):
            return result
    return default

def _purpose(value: str) -> str:
    allowed = {"hook", "setup", "ridicule", "escalation", "experiment", "reveal", "payoff", "analogy", "loop"}
    if value in allowed:
        return value
    if value in {"question", "challenge"}:
        return "escalation"
    if value in {"explanation", "proof"}:
        return "experiment"
    return "setup"

def _emotion(purpose: str, action: str) -> str:
    if purpose == "hook": return "surprised"
    if purpose in {"question", "escalation", "ridicule"}: return "worried"
    if purpose == "payoff": return "happy"
    if action in {"point", "demonstrate"}: return "focused"
    return "curious"

def _physics_visual(shot: dict[str, Any], beat: dict[str, Any]) -> str:
    text = " ".join(str(shot.get(k, "")) for k in ("physics_model", "focus_target", "blocking_action"))
    text += " " + " ".join(str(beat.get(k, "")) for k in ("action", "visual_proof", "narration_line"))
    lowered = text.lower()
    if any(w in lowered for w in ("impact", "collision", "squash", "compression", "contact")): return "collision"
    if any(w in lowered for w in ("energy", "sound", "heat", "transfer")): return "energy"
    if "gravity" in lowered or "fall" in lowered: return "gravity"
    return ""

def canonical_to_story(package: dict[str, Any], manifest: dict[str, Any]) -> dict[str, Any]:
    """Preserve manifest shot timing while adapting beat intent for the current renderer."""
    beats = {beat["id"]: beat for beat in package["editorial"]["beats"]}
    scenes = []
    for task in manifest["shots"]:
        beat = beats[task["beat_id"]]
        purpose = _purpose(beat["purpose"])
        action_text = " ".join(str(beat.get(k, "")) for k in ("action", "actor_intention", "visual_proof"))
        action = _match(action_text, ACTION_RULES, "react")
        shot_text = task["camera_intent"] + " " + task["focus_target"]
        shot = _match(shot_text, CAMERA_SHOTS, "medium")
        move = _match(task["camera_intent"], CAMERA_MOVES, "track")
        prop_motion = "bounce" if any(w in action_text.lower() for w in ("bounce", "rebound", "spring")) else "fall"
        scenes.append({
            "story_purpose": purpose,
            "seconds": task["frame_count"] / package.get("fps", 24),
            "narration_line": beat["narration_line"],
            "visual_proof": beat["visual_proof"],
            "caption": beat["purpose"].replace("_", " ").upper(),
            "physics_visual": _physics_visual(task, beat),
            "actors": [{"role": "milo", "action": action, "emotion": _emotion(beat["purpose"], action), "x": 0.30, "scale": 1.0}],
            "props": [{"kind": "ball", "motion": prop_motion, "x": 0.68, "y": 0.58}],
            "camera": {"shot": shot, "move": move, "focus": task["focus_target"]},
        })
    return {"title": package["topic"], "narration": package["editorial"]["narration"], "scenes": scenes}
