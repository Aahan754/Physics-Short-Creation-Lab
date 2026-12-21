"""Deterministic shot grammar: explicit editorial intent, never keyword guessing."""
from __future__ import annotations
import math
SHOT_PROFILES={
"wide":{"ortho_scale":6.4,"camera_distance":13.5,"lens_mm":35.0,"target_height":1.8},
"medium":{"ortho_scale":4.8,"camera_distance":10.5,"lens_mm":50.0,"target_height":1.8},
"close":{"ortho_scale":3.4,"camera_distance":7.5,"lens_mm":70.0,"target_height":1.45},
"macro":{"ortho_scale":2.5,"camera_distance":5.5,"lens_mm":90.0,"target_height":1.2},
"low_angle":{"ortho_scale":4.8,"camera_distance":10.0,"lens_mm":45.0,"target_height":1.0},
"overhead":{"ortho_scale":6.0,"camera_distance":12.0,"lens_mm":40.0,"target_height":0.0},
"over_shoulder":{"ortho_scale":4.4,"camera_distance":9.0,"lens_mm":55.0,"target_height":1.7}}
MOVE_AMPLITUDES={"track":0.25,"push_in":-0.65,"pull_out":0.85,"pan":0.55,"orbit":0.38,"crane":0.45,"tilt":0.25,"reveal":-0.4,"follow":0.5}

def build_shot_plan(scenes:list[dict],fps:int=24)->list[dict]:
    """Compile approved scene camera fields into stable shot instructions."""
    if not isinstance(scenes,list) or not scenes: raise ValueError("scenes must be a non-empty list")
    if not isinstance(fps,int) or isinstance(fps,bool) or not 1<=fps<=120: raise ValueError("fps must be an integer between 1 and 120")
    plan=[]; cursor=1
    for index,scene in enumerate(scenes):
        if not isinstance(scene,dict): raise ValueError(f"scene {index+1} must be an object")
        camera=scene.get("camera")
        if not isinstance(camera,dict): raise ValueError(f"scene {index+1} needs explicit camera intent")
        shot,move=camera.get("shot"),camera.get("move")
        if shot not in SHOT_PROFILES: raise ValueError(f"scene {index+1} has unsupported shot size")
        if move not in MOVE_AMPLITUDES: raise ValueError(f"scene {index+1} has unsupported camera move")
        seconds=float(scene.get("seconds",0))
        if not math.isfinite(seconds) or not 0.25<=seconds<=30: raise ValueError(f"scene {index+1} seconds must be between 0.25 and 30")
        frames=max(1,round(seconds*fps)); profile=dict(SHOT_PROFILES[shot])
        profile.update({"shot":shot,"move":move,"move_amplitude":MOVE_AMPLITUDES[move],
                        "focus":str(camera.get("focus","hero")),"frame_start":cursor,
                        "frame_end_exclusive":cursor+frames,"frame_count":frames,
                        "editorial_purpose":str(scene.get("story_purpose","setup"))})
        plan.append(profile); cursor+=frames
    return plan
