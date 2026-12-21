"""Storyboard-driven Blender 5 3D renderer for original physics Shorts.

This is a deterministic procedural renderer, not a one-off scene. The input is
the same scene contract emitted by studio.storyboard, validated by story.py.
"""
import argparse
import json
import math
import os
import sys
import time

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from story import compile_episode, bounce_peak_heights
from render_utils import is_complete_png
from physics_models import bounce_series
from shot_director import SHOT_PROFILES, build_shot_plan
from puppet_2_5d import build_character as build_25d_character, animate_character as animate_25d_character


def args_from_cli():
    raw = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--story", required=True)
    parser.add_argument("--frames-dir", default="output/3d_frames")
    parser.add_argument("--width", type=int, default=720)
    parser.add_argument("--height", type=int, default=1280)
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--samples", type=int, default=8,
                        help="Eevee temporal samples; lower values trade some antialiasing for speed")
    parser.add_argument("--render-scale", type=float, default=1.0,
                        help="Internal render scale; final encoding can upscale to delivery size")
    parser.add_argument("--character-style", choices=("2.5d", "3d"), default="2.5d", help="Graphic articulated puppet or legacy full-3D character")
    parser.add_argument("--resume", action="store_true",
                        help="Skip existing non-empty frame images")
    return parser.parse_args(raw)


def mat(name, color, roughness=0.55, metallic=0.0, emission=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*color, 1)
            bsdf.inputs["Emission Strength"].default_value = emission
    return m


def rounded_cube(name, location, dimensions, material, bevel=0.08):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    if bevel:
        mod = obj.modifiers.new("Crafted soft edges", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    return obj


def uv_sphere(name, location, scale, material, segments=40):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=24, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    return obj


def empty(name, location=(0, 0, 0), parent=None):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    if parent:
        obj.parent = parent
    return obj


def local_cylinder(name, parent, z, length, radius, material):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=radius, depth=length, location=(0, 0, 0))
    obj = bpy.context.object
    obj.name = name
    obj.parent = parent
    obj.location = (0, 0, z)
    obj.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    bevel = obj.modifiers.new("Soft capsule ends", "BEVEL")
    bevel.width = min(radius * 0.45, length * 0.08)
    bevel.segments = 2
    obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return obj


def look_at(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()


def key(obj, frame, location=None, rotation=None, scale=None):
    if location is not None:
        obj.location = location
        obj.keyframe_insert(data_path="location", frame=frame)
    if rotation is not None:
        obj.rotation_euler = rotation
        obj.keyframe_insert(data_path="rotation_euler", frame=frame)
    if scale is not None:
        obj.scale = scale
        obj.keyframe_insert(data_path="scale", frame=frame)


def add_soft_lights(target=(0, 0, 1.8)):
    def area(name, loc, power, color, size):
        bpy.ops.object.light_add(type="AREA", location=loc)
        light = bpy.context.object
        light.name = name
        light.data.energy = power
        light.data.color = color
        light.data.shape = "DISK"
        light.data.size = size
        # Shadow maps are disproportionately expensive on software-rendered CI.
        # Keep the soft three-point lighting, but let the floor/material shading
        # carry form instead of tracing three costly shadow maps per frame.
        if hasattr(light.data, "use_shadow"):
            light.data.use_shadow = False
        look_at(light, target)
    area("Warm cinematic key", (-4.5, -5.5, 7), 1250, (1.0, 0.78, 0.62), 5.0)
    area("Cool soft fill", (4.5, -2.0, 4.5), 900, (0.56, 0.78, 1.0), 4.0)
    area("Golden rim", (0.5, 3.0, 5.5), 1500, (1.0, 0.68, 0.36), 3.0)


def build_environment(m):
    # A coherent practical set with readable depth and a clean silhouette zone.
    floor = rounded_cube("Stage | satin charcoal floor", (0, 0.8, -0.22), (14, 14, 0.4), m["floor"], 0.12)
    wall = rounded_cube("Stage | deep teal back wall", (0, 3.5, 3.2), (14, 0.35, 7), m["wall"], 0.12)
    rounded_cube("Stage | brass skirting", (0, 3.28, 0.16), (13.8, 0.10, 0.22), m["gold"], 0.04)
    # Tall luminous window, mullions and a practical lab bench.
    rounded_cube("Window | blue glass", (3.7, 3.27, 4.0), (2.6, 0.035, 2.7), m["glass"], 0.04)
    rounded_cube("Window | vertical mullion", (3.7, 3.20, 4.0), (0.07, 0.08, 2.8), m["cream"], 0.02)
    rounded_cube("Window | horizontal mullion", (3.7, 3.20, 4.0), (2.7, 0.08, 0.07), m["cream"], 0.02)
    rounded_cube("Workbench | top", (-3.3, 0.9, 1.0), (2.2, 1.0, 0.18), m["wood"], 0.08)
    for x in (-4.1, -2.5):
        rounded_cube("Workbench | leg", (x, 1.0, 0.48), (0.12, 0.16, 0.95), m["metal"], 0.035)
    rounded_cube("Wall | framed diagram", (-3.5, 3.25, 3.4), (1.6, 0.08, 1.25), m["gold"], 0.06)
    rounded_cube("Wall | diagram inset", (-3.5, 3.19, 3.4), (1.42, 0.035, 1.07), m["wall"], 0.03)
    # Foreground floor inlay gives the camera a strong perspective anchor.
    for x in (-5.2, -2.6, 0, 2.6, 5.2):
        rounded_cube("Floor | brass inlay", (x, -1.2, -0.005), (0.025, 5.5, 0.012), m["gold"], 0.004)
    return floor, wall


def build_3d_character(role, x, m, variant="milo"):
    """Reusable graphic stickman: oversized head, slim capsule limbs, signature outfit."""
    before = set(bpy.data.objects)
    root = empty(f"{role} | root", (x, 0, 0))
    is_nova = variant == "nova"
    jacket = m["nova_jacket"] if is_nova else m["hoodie"]
    hairmat = m["nova_hair"] if is_nova else m["hair"]
    skin = m["skin"]
    # Body remains intentionally narrow: no realistic human anatomy.
    torso = uv_sphere(f"{role} | narrow stickman torso", (0, 0, 1.55), (0.235, 0.19, 0.49), jacket)
    torso.parent = root
    head = uv_sphere(f"{role} | oversized head", (0, 0, 2.58), (0.61, 0.53, 0.62), skin)
    head.parent = root
    hair = uv_sphere(f"{role} | signature hair cap", (0, 0.035, 2.99), (0.62, 0.54, 0.25), hairmat)
    hair.parent = head
    hair.location = (0, 0.035, 0.41)
    # Swept fringe makes the head recognizable in silhouette.
    fringe = uv_sphere(f"{role} | hair swoop", (0.28, -0.34, 2.93), (0.31, 0.22, 0.16), hairmat)
    fringe.rotation_euler[1] = -0.22
    fringe.parent = head
    fringe.location = (0.28, -0.34, 0.35)
    # Facial features face the camera at negative Y.
    eyes = []
    brows = []
    for side in (-1, 1):
        eye = uv_sphere(f"{role} | eye", (side * 0.20, -0.555, 2.64), (0.068, 0.045, 0.095), m["ink"], 24)
        eye.parent = head
        eye.location = (side * 0.20, -0.555, 0.06)
        eyes.append(eye)
        brow = rounded_cube(f"{role} | expressive brow", (side * 0.20, -0.565, 2.80), (0.18, 0.045, 0.045), m["hair"] if not is_nova else m["nova_hair"], 0.02)
        brow.parent = head
        brow.location = (side * 0.20, -0.565, 0.22)
        brows.append(brow)
    mouth = uv_sphere(f"{role} | mouth", (0, -0.565, 2.37), (0.10, 0.025, 0.035), m["ink"], 24)
    mouth.parent = head
    mouth.location = (0, -0.565, -0.21)
    # Hoodie pocket and drawstrings are simple graphic details, not human realism.
    pocket = rounded_cube(f"{role} | hoodie pocket", (0, -0.225, 1.42), (0.25, 0.035, 0.18), m["hoodie_detail"] if not is_nova else m["gold"], 0.04)
    pocket.parent = root
    for sx in (-0.075, 0.075):
        cord = uv_sphere(f"{role} | drawstring", (sx, -0.245, 1.95), (0.018, 0.018, 0.18), m["cream"], 16)
        cord.parent = root
    # Joint controls; rods are parented in local space so posing does not shear them.
    arms, legs = [], []
    for side in (-1, 1):
        shoulder = empty(f"{role} | shoulder control", (side * 0.31, 0, 2.02), root)
        local_cylinder(f"{role} | upper arm", shoulder, -0.30, 0.62, 0.052, skin)
        elbow = uv_sphere(f"{role} | elbow", (0, 0, -0.62), (0.065, 0.065, 0.065), skin)
        elbow.parent = shoulder
        elbow.location = (0, 0, -0.62)
        elbow_control = empty(f"{role} | elbow control", (0, 0, -0.62), shoulder)
        local_cylinder(f"{role} | forearm", elbow_control, -0.30, 0.60, 0.047, skin)
        wrist = uv_sphere(f"{role} | hand", (0, -0.02, -0.60), (0.085, 0.08, 0.09), skin)
        wrist.parent = elbow_control
        wrist.location = (0, -0.02, -0.60)
        if side == 1:
            band = uv_sphere(f"{role} | signature wrist band", (0, -0.02, -0.48), (0.075, 0.065, 0.045), m["orange"] if not is_nova else m["cyan"], 20)
            band.parent = elbow_control
            band.location = (0, -0.02, -0.48)
        arms.append((shoulder, elbow_control, side))
        hip = empty(f"{role} | hip control", (side * 0.15, 0, 1.08), root)
        local_cylinder(f"{role} | upper leg", hip, -0.40, 0.78, 0.060, m["pants"])
        knee = uv_sphere(f"{role} | knee", (0, 0, -0.79), (0.068, 0.068, 0.068), m["pants"], 20)
        knee.parent = hip
        knee.location = (0, 0, -0.79)
        knee_control = empty(f"{role} | knee control", (0, 0, -0.79), hip)
        local_cylinder(f"{role} | lower leg", knee_control, -0.30, 0.58, 0.052, m["pants"])
        shoe = uv_sphere(f"{role} | sneaker", (0, -0.08, -0.59), (0.18, 0.11, 0.085), m["cream"])
        shoe.parent = knee_control
        shoe.location = (0, -0.08, -0.59)
        legs.append((hip, knee_control, side))
    created = [obj for obj in bpy.data.objects if obj not in before]
    return {"root": root, "torso": torso, "head": head, "eyes": eyes,
            "mouth": mouth, "brows": brows, "arms": arms, "legs": legs,
            "objects": created, "role": role}


def animate_3d_character(rig, beat, start, end, index):
    root, torso, head = rig["root"], rig["torso"], rig["head"]
    actor = beat["actors"][0]
    action = str(actor.get("action", "react"))
    emotion = str(actor.get("emotion", "curious"))
    x = (float(actor.get("x", 0.3)) - 0.5) * 5.2
    scale = float(actor.get("scale", 1.0))
    span = max(4, end-start)
    anticipation = start + span//4
    action_frame = start + span//2
    recovery = start + (span*3)//4
    # Stagger body systems instead of moving like a single mechanical puppet:
    # gaze/head leads, shoulders follow, elbows finish the gesture, feet settle.
    head_action_frame = max(start, action_frame - max(1, span // 12))
    arm_action_frame = max(start, action_frame - max(0, span // 24))
    leg_action_frame = min(end, action_frame + max(1, span // 14))

    # Root motion gives actions weight: compress, act, overshoot, settle.
    travel = 0.42 if action == "run" else 0.20 if action == "walk" else 0.16 if action == "stumble" else 0.0
    jump_height = 0.78 if action == "jump" else 0.24 if action == "celebrate" else 0.0
    key(root, start, location=(x-travel, 0, 0), scale=(scale, scale, scale))
    key(root, anticipation, location=(x-travel*0.45, 0, -0.06 if jump_height else 0),
        scale=(scale*1.02, scale*1.02, scale*0.94 if jump_height else scale))
    key(root, action_frame, location=(x+travel*0.35, 0, jump_height),
        scale=(scale*0.98, scale*0.98, scale*1.08 if jump_height else scale))
    key(root, recovery, location=(x+travel, 0, jump_height*0.22),
        scale=(scale, scale, scale))
    key(root, end, location=(x+travel, 0, 0), scale=(scale, scale, scale))
    key(root, start, rotation=(0, 0, 0))
    lean = 0.42 if action == "fall" else 0.28 if action == "stumble" else 0.0
    side_lean = -0.24 if action == "stumble" else 0.0
    key(root, anticipation, rotation=(lean * 0.2, 0, side_lean * 0.2))
    key(root, action_frame, rotation=(lean, 0, side_lean))
    key(root, recovery, rotation=(lean * 0.35, 0, side_lean * 0.35))
    key(root, end, rotation=(0, 0, 0))

    # A small torso compression/release gives actions weight without changing
    # the deliberately simple stickman silhouette.
    torso_base = (0.235, 0.19, 0.49)
    key(torso, start, scale=torso_base)
    key(torso, anticipation, scale=(0.245, 0.195, 0.465))
    key(torso, action_frame, scale=(0.240, 0.190, 0.505))
    key(torso, recovery, scale=(0.238, 0.192, 0.497))
    key(torso, end, scale=torso_base)

    head_tilt = {"worried":0.16, "curious":-0.10, "surprised":-0.18,
                 "confident":0.08, "focused":0.04}.get(emotion, 0.0)
    prop_x = (float(beat["props"][0].get("x", 0.65)) - 0.5) * 5.0 if beat.get("props") else x + 0.5
    gaze_turn = max(-0.18, min(0.18, (prop_x - x) * 0.055))
    for frame, angle, gaze in (
        (start, 0.0, 0.0),
        (anticipation, head_tilt*0.35, gaze_turn*0.45),
        (head_action_frame, head_tilt, gaze_turn),
        (recovery, -head_tilt*0.25, gaze_turn*0.35),
        (end, 0.0, 0.0),
    ):
        key(head, frame, location=(0, 0, 2.58 + (0.10 if emotion == "surprised" and frame == head_action_frame else 0)))
        head.rotation_euler = (angle, 0, gaze)
        head.keyframe_insert(data_path="rotation_euler", frame=frame)

    for pivot, elbow_control, side in rig["arms"]:
        # Two-segment arms: shoulder establishes the gesture, elbow adds a
        # readable bend so pointing, catching and bracing are not rigid sticks.
        gesture = {
            "point": 1.05 if side == 1 else 0.08,
            "demonstrate": 0.85 if side == 1 else 0.18,
            "throw": 0.90 if side == 1 else 0.12,
            "catch": 0.95, "brace": 0.58, "push": 0.52,
            "react": 0.92 if emotion in ("surprised","worried","afraid") else 0.35,
            "think": 0.45 if side == 1 else 0.12,
            "celebrate": 1.15, "jump": 1.0, "stumble": 0.88,
        }.get(action, 0.16)
        if action in ("push", "brace", "throw", "pull"):
            forward = (0.62 if action == "pull" else -0.95 if action == "throw" and side == 1 else (-0.78 if action == "push" else -0.58))
            start_rot = (0, 0, 0)
            action_rot = (forward, 0, 0)
        else:
            start_rot = (0, 0, 0)
            action_rot = (0, -side*gesture, 0)
        key(pivot, start, rotation=start_rot)
        key(pivot, anticipation, rotation=tuple(v*0.25 for v in action_rot))
        key(pivot, arm_action_frame, rotation=action_rot)
        key(pivot, recovery, rotation=tuple(v*0.78 for v in action_rot))
        key(pivot, end, rotation=(0, 0, 0))
        elbow_bend = 0.0 if action in ("throw", "push") else (0.72 if action in ("catch", "brace", "react", "think") else 0.34)
        key(elbow_control, start, rotation=(0, 0, 0))
        key(elbow_control, anticipation, rotation=(elbow_bend*0.25, 0, 0))
        key(elbow_control, min(end, arm_action_frame + max(1, span // 18)), rotation=(elbow_bend, 0, 0))
        key(elbow_control, recovery, rotation=(elbow_bend*0.45, 0, 0))
        key(elbow_control, end, rotation=(0, 0, 0))
    for pivot, knee_control, side in rig["legs"]:
        swing = 0.42 if action in ("walk", "run", "jump", "stumble") else 0.08
        key(pivot, start, rotation=(0, side*swing, 0))
        key(pivot, anticipation, rotation=(0, -side*swing*0.55, 0))
        key(pivot, leg_action_frame, rotation=(0, side*swing, 0))
        key(pivot, end, rotation=(0, 0, 0))
        knee_bend = 0.82 if action in ("jump", "fall", "stumble", "catch") else (0.34 if action in ("walk", "run") else 0.06)
        key(knee_control, start, rotation=(0, 0, 0))
        key(knee_control, anticipation, rotation=(knee_bend*0.35, 0, 0))
        key(knee_control, min(end, leg_action_frame + max(1, span // 20)), rotation=(knee_bend, 0, 0))
        key(knee_control, recovery, rotation=(knee_bend*0.25, 0, 0))
        key(knee_control, end, rotation=(0, 0, 0))

    # A quick, deterministic blink adds life during held beats; skip high-alert
    # expressions so surprise and fear remain visually sustained.
    if emotion not in ("surprised", "afraid", "angry"):
        blink_frame = start + round(span * 0.68)
        if blink_frame + 2 < end:
            for eye in rig["eyes"]:
                eye_base = (0.068, 0.045, 0.095)
                key(eye, start, scale=eye_base)
                key(eye, blink_frame, scale=(0.068, 0.045, 0.008))
                key(eye, blink_frame + 1, scale=(0.068, 0.045, 0.008))
                key(eye, blink_frame + 2, scale=eye_base)

    # Expression controls keep the face readable even in close shots.
    mouth_scale = {
        "surprised":(0.055,0.035,0.085), "happy":(0.13,0.03,0.055),
        "worried":(0.09,0.03,0.025), "laughing":(0.14,0.04,0.09),
    }.get(emotion, (0.10,0.025,0.035))
    key(rig["mouth"], start, scale=(0.10,0.025,0.035))
    key(rig["mouth"], action_frame, scale=mouth_scale)
    key(rig["mouth"], end, scale=(0.10,0.025,0.035))
    for brow, side in zip(rig["brows"], (-1, 1)):
        brow_lift = 0.075 if emotion == "surprised" else 0.035 if emotion == "worried" else 0.0
        key(brow, start, location=(side*0.20,-0.565,0.22))
        key(brow, action_frame, location=(side*0.20,-0.565,0.22+brow_lift))
        key(brow, end, location=(side*0.20,-0.565,0.22))


def build_character(role, x, m, variant="milo", style="2.5d"):
    if style == "2.5d":
        return build_25d_character(role, x, m, variant)
    return build_3d_character(role, x, m, variant)


def animate_character(rig, beat, start, end, index):
    if rig.get("style") == "2.5d":
        return animate_25d_character(rig, beat, start, end, index)
    return animate_3d_character(rig, beat, start, end, index)


def build_physics_prop(m, kind, name):
    if kind in ("ball", "bounce", "collision", "gravity", "energy", "inertia", "air_resistance", "buoyancy"):
        obj = uv_sphere(name, (0, 0, 0), (0.36, 0.36, 0.36), m["orange"], 32)
        # Thin seam makes rotation readable in close shots.
        bpy.ops.mesh.primitive_torus_add(major_radius=0.29, minor_radius=0.018, major_segments=32, minor_segments=8)
        seam = bpy.context.object
        seam.name = name + " | seam"
        seam.parent = obj
        seam.location = (0, 0, 0)
        seam.data.materials.append(m["cream"])
        return obj, [obj, seam]
    if kind in ("magnet", "magnetism", "electric", "circuit"):
        obj = rounded_cube(name + " | red pole", (0, 0, 0), (0.32, 0.32, 0.8), m["red"], 0.06)
        return obj, [obj]
    if kind in ("planet", "orbit"):
        obj = uv_sphere(name, (0, 0, 0), (0.56, 0.56, 0.56), m["blue"])
        return obj, [obj]
    obj = uv_sphere(name, (0, 0, 0), (0.42, 0.42, 0.42), m["orange"])
    return obj, [obj]


def animate_prop(obj, beat, start, end, index):
    prop = beat["props"][0]
    x = (float(prop.get("x", 0.65)) - 0.5) * 5.0
    y = -0.55
    motion = prop.get("motion", "hold")
    base = 0.40
    duration = max(2, end-start)
    mid = start + duration//2
    if motion in ("bounce",):
        # Each cycle has a visible floor contact and a lower rebound peak.
        # Each later story beat starts lower: the same experiment must not reset
        # to a full-height bounce every time the camera cuts.
        physics = beat.get("physics", {})
        if physics.get("model") == "vertical_bounce":
            base_height = float(physics.get("drop_height_m", 2.65))
            continuity = float(physics.get("continuity_retention", 0.82))
            restitution = float(physics.get("restitution", 0.84))
            gravity = float(physics.get("gravity_m_s2", 9.81))
            model = bounce_series(base_height * continuity ** index, restitution, bounces=5, gravity=gravity)
            rows = model["bounces"]
            peaks = [rows[0]["drop_height_m"]] + [row["next_peak_height_m"] for row in rows[:-1]]
        else:
            peaks = bounce_peak_heights(index)
        contacts = []
        for n, peak in enumerate(peaks):
            peak_frame = start + round((duration-1) * n / len(peaks))
            contact_frame = start + round((duration-1) * (n + 0.52) / len(peaks))
            key(obj, peak_frame, location=(x, y, base + peak), scale=(0.36, 0.36, 0.36))
            if contact_frame < end:
                key(obj, contact_frame, location=(x, y, base), scale=(0.44, 0.44, 0.22))
                contacts.append(contact_frame)
                key(obj, min(end, contact_frame + 2), scale=(0.36, 0.36, 0.36))
        key(obj, end, location=(x + 0.25, y, base + 0.36), scale=(0.36, 0.36, 0.36))
    elif motion in ("fall", "drop"):
        key(obj, start, location=(x, y, 4.0))
        key(obj, mid, location=(x, y, base))
        key(obj, end, location=(x, y, base+0.1))
    elif motion in ("launch", "rise"):
        key(obj, start, location=(x, y, base))
        key(obj, end, location=(x+0.8, y, 3.6))
    elif motion in ("roll", "travel", "push"):
        key(obj, start, location=(x-0.8, y, base))
        key(obj, end, location=(x+1.0, y, base), rotation=(0, 0, math.tau))
    elif motion in ("swing", "orbit"):
        key(obj, start, location=(x-1.1, y, 2.0))
        key(obj, mid, location=(x, y, 0.8))
        key(obj, end, location=(x+1.1, y, 2.0))
    else:
        key(obj, start, location=(x, y, base+0.8))
        key(obj, end, location=(x, y, base+0.8))
    # Tie character intent to the prop trajectory. A catch ends in the
    # character's reach; a throw visibly departs from the character rather
    # than moving as an unrelated floating object.
    actors = beat.get("actors", [])
    if actors:
        actor = actors[0]
        actor_x = (float(actor.get("x", 0.3)) - 0.5) * 5.2
        action = str(actor.get("action", ""))
        if action == "catch":
            key(obj, max(start, end - max(2, duration // 5)),
                location=(actor_x + 0.42, y, 1.72), scale=(0.36, 0.36, 0.36))
            key(obj, end, location=(actor_x + 0.34, y, 1.58),
                scale=(0.36, 0.36, 0.36))
        elif action == "throw":
            key(obj, start, location=(actor_x + 0.48, y, 2.05))
            key(obj, start + duration // 3,
                location=(actor_x + 0.95, y, 2.75))
            key(obj, end, location=(actor_x + 1.65, y, 2.15),
                rotation=(0, 0, math.tau))
        elif action == "push":
            key(obj, start, location=(actor_x + 0.55, y, base))
            key(obj, end, location=(actor_x + 1.75, y, base),
                rotation=(0, 0, math.tau))

    # Impact squash is keyed with the contacts above; all other motion stays round.



def add_impact_effects(m, prop, start, end, index):
    """Make energy transfer visible: expanding contact waves and fading warm particles."""
    if prop.get("motion") != "bounce":
        return
    x = (float(prop.get("x", 0.65)) - 0.5) * 5.0
    y = -0.55
    duration = max(2, end-start)
    for n in range(4):
        impact = start + round((duration-1) * (n + 0.52) / 5)
        if impact + 10 >= end:
            continue
        bpy.ops.mesh.primitive_torus_add(major_radius=0.28, minor_radius=0.018,
                                         major_segments=24, minor_segments=6,
                                         location=(x, y, 0.035))
        ring = bpy.context.object
        ring.name = f"Impact wave | beat {index+1} | {n+1}"
        ring.data.materials.append(m["energy_glow"])
        key(ring, impact, scale=(0.001,0.001,0.001))
        key(ring, impact+4, scale=(1.1,1.1,0.5))
        key(ring, impact+9, scale=(2.0,2.0,0.5))
        key(ring, impact+11, scale=(0.001,0.001,0.001))
        for particle_index, offset in enumerate((-0.18, 0.0, 0.18)):
            particle = uv_sphere(
                f"Energy particle | beat {index+1} | {n+1} | {particle_index+1}",
                (x+offset, y, 0.12), (0.055,0.055,0.055), m["energy_glow"], 12
            )
            key(particle, impact, location=(x+offset,y,0.12), scale=(0.001,0.001,0.001))
            key(particle, impact+2, location=(x+offset,y,0.18), scale=(0.065,0.065,0.065))
            key(particle, impact+9, location=(x+offset*1.8,y,0.58+particle_index*0.08),
                scale=(0.018,0.018,0.018))
            key(particle, impact+11, scale=(0.001,0.001,0.001))


def camera_pose(shot, move, target, phase):
    profile = SHOT_PROFILES.get(shot, SHOT_PROFILES["medium"])
    distance = profile["camera_distance"]
    height = 13.0 if shot == "overhead" else profile["target_height"] + 1.5
    drift = {"push_in":-1.2, "pull_out":1.5, "crane":-0.6, "orbit":0.7,
             "pan":0.8, "track":0.5, "follow":0.9, "reveal":-0.7}.get(move, 0.0)
    if shot == "overhead":
        return (target[0], target[1]-0.01, height)
    if move == "orbit":
        angle = -0.22 + phase*0.44
        return (target[0] + distance*0.34*math.sin(angle),
                target[1] - distance*math.cos(angle),
                height + target[2]*0.12)
    crane = drift*phase if move == "crane" else 0.0
    return (target[0] + math.sin(phase*math.pi/2)*drift, -distance,
            height + target[2]*0.12 + crane)


def animate_camera(camera, beat, start, end):
    shot = beat["camera"]["shot"]
    move = beat["camera"]["move"]
    actor_xs = [(float(actor.get("x", 0.3))-0.5)*5.2 for actor in beat["actors"]]
    prop_xs = [(float(prop.get("x", 0.65))-0.5)*5.0 for prop in beat["props"]]
    focus = beat["camera"].get("focus", "hero")
    if focus in ("ball", "impact", "prop"):
        target_x = sum(prop_xs) / max(1, len(prop_xs))
    elif focus == "full_demo":
        points = actor_xs + prop_xs
        target_x = (min(points) + max(points)) / 2 if points else 0.0
    else:
        target_x = sum(actor_xs) / max(1, len(actor_xs))
    target = (target_x, 0, 1.75 if shot not in ("macro","close") else 1.2)
    # Portrait composite shots widen to contain every teaching subject.
    profile = SHOT_PROFILES[shot]
    framing = profile["ortho_scale"]
    camera.data.lens = profile["lens_mm"]
    if focus == "full_demo":
        points = actor_xs + prop_xs
        spread = max(points) - min(points) if len(points) > 1 else 0.0
        framing = max(framing, 3.8 + spread * 0.72)
    zoom = {"push_in":-0.22,"pull_out":0.22,"reveal":-0.14,"orbit":-0.06,
            "track":-0.03,"follow":-0.08,"crane":0.04}.get(move,0.0)
    for frame, phase in ((start,0.0),(start+(end-start)//2,0.5),(end,1.0)):
        camera.location = camera_pose(shot, move, target, phase)
        look_at(camera, target)
        camera.keyframe_insert(data_path="location", frame=frame)
        camera.keyframe_insert(data_path="rotation_euler", frame=frame)
        camera.data.ortho_scale = framing * (1.0 + zoom*phase)
        camera.data.keyframe_insert(data_path="ortho_scale", frame=frame)


def add_caption(camera, caption, start, end, m, index):
    text = bpy.data.curves.new(f"Beat {index+1} caption", "FONT")
    text.body = str(caption or "").upper()[:64]
    text.align_x = "CENTER"
    text.size = 0.20
    text.extrude = 0.001
    obj = bpy.data.objects.new(f"Caption | beat {index+1}", text)
    bpy.context.collection.objects.link(obj)
    obj.parent = camera
    obj.location = (0, -3.05, -8.0)
    text.materials.append(m["cream"])
    # Pop in, hold, and fade out with scale animation in camera space.
    key(obj, start, scale=(0.001, 0.001, 0.001))
    key(obj, start+3, scale=(1, 1, 1))
    key(obj, max(start+4, end-3), scale=(1, 1, 1))
    key(obj, end, scale=(0.001, 0.001, 0.001))


def add_physics_callout(camera, beat, start, end, m, index):
    """Put the key causal idea on screen, not just decorative motion."""
    visual = str(beat.get("physics_visual", "")).lower()
    callouts = {
        "collision": ("IMPACT: THE BALL SQUASHES", "CONTACT CHANGES ITS MOTION"),
        "gravity": ("GRAVITY PULLS DOWN", "THE FLOOR PUSHES BACK"),
        "energy": ("ENERGY LEAVES THE BALL", "SOUND + HEAT + FLOOR"),
    }
    lines = callouts.get(visual)
    if not lines:
        return
    for line_index, line in enumerate(lines):
        curve = bpy.data.curves.new(
            f"Physics explanation | beat {index+1} | line {line_index+1}", "FONT"
        )
        curve.body = line
        curve.align_x = "CENTER"
        curve.size = 0.205 if line_index == 0 else 0.145
        curve.extrude = 0.0
        obj = bpy.data.objects.new(
            f"Physics callout | beat {index+1} | line {line_index+1}", curve
        )
        bpy.context.collection.objects.link(obj)
        obj.parent = camera
        obj.location = (0, 1.42 - line_index * 0.30, -8.0)
        curve.materials.append(m["energy_glow"] if visual == "energy" else m["cyan"])
        key(obj, start, scale=(0.001, 0.001, 0.001))
        key(obj, start + 3, scale=(1, 1, 1))
        key(obj, max(start + 4, end - 3), scale=(1, 1, 1))
        key(obj, end, scale=(0.001, 0.001, 0.001))


def set_up_scene(config, frames_dir):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    m = {
        "skin": mat("Milo | warm skin", (0.93, 0.73, 0.58), 0.42),
        "hair": mat("Milo | charcoal hair", (0.025, 0.032, 0.048), 0.35),
        "hoodie": mat("Milo | signature teal hoodie", (0.025, 0.34, 0.37), 0.5),
        "hoodie_detail": mat("Milo | orange pocket detail", (0.95, 0.27, 0.07), 0.42),
        "pants": mat("Shared | deep navy trousers", (0.075, 0.10, 0.16), 0.65),
        "cream": mat("Shared | warm ivory", (0.93, 0.90, 0.80), 0.4),
        "ink": mat("Shared | face ink", (0.012, 0.016, 0.025), 0.3),
        "orange": mat("Physics | signal orange", (1.0, 0.22, 0.035), 0.25),
        "energy_glow": mat("Physics | warm energy glow", (1.0, 0.48, 0.10), 0.3, 0.0, 1.8),
        "red": mat("Physics | signal red", (0.86, 0.08, 0.10), 0.35),
        "blue": mat("Physics | cobalt", (0.08, 0.36, 0.82), 0.3),
        "cyan": mat("Nova | cyan accent", (0.1, 0.82, 0.88), 0.35),
        "nova_jacket": mat("Nova | mustard jacket", (0.92, 0.58, 0.10), 0.48),
        "nova_hair": mat("Nova | violet hair", (0.28, 0.12, 0.42), 0.4),
        "floor": mat("Set | graphite floor", (0.075, 0.11, 0.15), 0.28),
        "wall": mat("Set | deep teal wall", (0.12, 0.23, 0.26), 0.62),
        "gold": mat("Set | brushed brass", (0.68, 0.38, 0.10), 0.32, 0.65),
        "glass": mat("Set | blue glass", (0.06, 0.35, 0.52), 0.22, 0.1),
        "wood": mat("Set | walnut", (0.22, 0.11, 0.065), 0.5),
        "metal": mat("Set | dark metal", (0.055, 0.075, 0.09), 0.28, 0.7),
    }
    build_environment(m)
    hero = build_character("Milo", -1.5, m, "milo", config.get("character_style", "2.5d"))
    # Nova is available to scenes that request a second actor; she stays hidden otherwise.
    nova = build_character("Nova", 1.8, m, "nova", config.get("character_style", "2.5d"))
    for obj in nova["objects"]:
        obj.hide_render = True

    bpy.ops.object.camera_add(location=(0, -10.5, 3.2))
    camera = bpy.context.object
    camera.name = "Story camera | portrait"
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 8.0
    look_at(camera, (0, 0, 1.8))
    bpy.context.scene.camera = camera
    add_soft_lights()
    scene = bpy.context.scene
    engines = {item.identifier for item in scene.render.bl_rna.properties["engine"].enum_items}
    if "BLENDER_EEVEE_NEXT" in engines:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    elif "BLENDER_EEVEE" in engines:
        scene.render.engine = "BLENDER_EEVEE"
    else:
        raise RuntimeError(f"No supported Eevee engine: {sorted(engines)}")
    samples = max(1, min(64, int(config.get("samples", 8))))
    if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = samples
    render_scale = float(config.get("render_scale", 1.0))
    if not 0.25 <= render_scale <= 1.0:
        raise ValueError("render_scale must be between 0.25 and 1.0")
    scene.render.resolution_x = max(2, int(round(config["width"] * render_scale)))
    scene.render.resolution_y = max(2, int(round(config["height"] * render_scale)))
    scene.render.resolution_percentage = 100
    scene.render.fps = config["fps"]
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    # Lower PNG compression spends less CPU time per frame; disk usage is
    # temporary and the final H.264 encode remains compact.
    scene.render.image_settings.compression = 0
    if hasattr(scene.render, "use_persistent_data"):
        scene.render.use_persistent_data = True
    scene.render.film_transparent = False
    # The prototype uses direct area lighting and does not need Eevee ray tracing.
    if hasattr(scene, "eevee") and hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = False
    scene.render.filepath = os.path.join(frames_dir, "frame_")
    scene.world.color = (0.025, 0.035, 0.055)
    scene.view_settings.view_transform = "AgX"
    scene.camera.data.lens = 42
    scene.frame_start = 1
    scene.frame_end = config["total_frames"]
    return scene, camera, hero, nova, m


def render_frame_sequence(scene, frames_dir, resume=False, progress_interval=12):
    """Render frames individually and report throughput plus estimated time remaining."""
    os.makedirs(frames_dir, exist_ok=True)
    total = scene.frame_end - scene.frame_start + 1
    started = time.monotonic()
    rendered = skipped = 0
    width, height = scene.render.resolution_x, scene.render.resolution_y
    print(f"RENDER_START frames={total} size={width}x{height}", flush=True)
    for frame in range(scene.frame_start, scene.frame_end + 1):
        path = os.path.join(frames_dir, f"frame_{frame:04d}.png")
        if resume and is_complete_png(path, width, height):
            skipped += 1
        else:
            if os.path.exists(path):
                os.remove(path)
            scene.frame_set(frame)
            scene.render.filepath = path
            bpy.ops.render.render(write_still=True)
            if not is_complete_png(path, width, height):
                raise RuntimeError(f"Frame {frame} failed PNG integrity/dimension validation: {path}")
            rendered += 1
        completed = rendered + skipped
        if completed == total or completed % max(1, progress_interval) == 0:
            elapsed = max(0.001, time.monotonic() - started)
            rate = rendered / elapsed
            eta = (total - completed) / rate if rate > 0 else float("inf")
            print(f"RENDER_PROGRESS frame={frame}/{scene.frame_end} complete={completed}/{total} rendered={rendered} skipped={skipped} elapsed_s={elapsed:.1f} render_fps={rate:.2f} eta_s={eta:.1f}", flush=True)
    print(f"RENDER_DONE rendered={rendered} skipped={skipped} total={total} elapsed_s={time.monotonic()-started:.1f}", flush=True)


def render_episode(payload, config, frames_dir, resume=False):
    os.makedirs(frames_dir, exist_ok=True)
    scene, camera, hero, nova, m = set_up_scene(config, frames_dir)
    # Validate the full explicit camera grammar before keyframing.
    shot_plan = build_shot_plan(config["scenes"], fps=config["fps"])
    with open(os.path.join(os.path.dirname(frames_dir) or ".", "shot-plan.json"), "w", encoding="utf-8") as handle:
        json.dump(shot_plan, handle, indent=2)
    # Continuous prop slots preserve screen-space and causal continuity.
    prop_groups = []
    prop_slots = max(len(beat["props"]) for beat in config["scenes"])
    for slot in range(prop_slots):
        first = next(beat["props"][slot] for beat in config["scenes"] if len(beat["props"]) > slot)
        group = build_physics_prop(m, str(first.get("kind", "ball")), f"Story prop {slot+1}")
        prop_groups.append(group)

    nova_aliases = {"nova", "witness", "friend", "skeptic", "sidekick", "support"}
    for index, beat in enumerate(config["scenes"]):
        start, end = beat["start_frame"], beat["end_frame"] - 1
        if end <= start:
            end = start + 1
        active_roles = {str(actor.get("role", "milo")).lower() for actor in beat["actors"]}
        has_nova = bool(active_roles & nova_aliases)
        has_hero = bool(active_roles - nova_aliases)
        for rig in (hero, nova):
            is_active = has_hero if rig is hero else has_nova
            for obj in rig["objects"]:
                obj.hide_render = not is_active
                obj.keyframe_insert(data_path="hide_render", frame=max(1, start - 1))
                obj.hide_render = is_active
                obj.keyframe_insert(data_path="hide_render", frame=start)
            if is_active:
                for actor in beat["actors"]:
                    role = str(actor.get("role", "milo")).lower()
                    if (rig is hero and role not in nova_aliases) or (rig is nova and role in nova_aliases):
                        actor_beat = dict(beat)
                        actor_beat["actors"] = [actor]
                        animate_character(rig, actor_beat, start, end, index)
        for slot, (prop_obj, members) in enumerate(prop_groups):
            is_active = slot < len(beat["props"])
            for member in members:
                member.hide_render = not is_active
                member.keyframe_insert(data_path="hide_render", frame=max(1, start - 1))
                member.hide_render = is_active
                member.keyframe_insert(data_path="hide_render", frame=start)
            if is_active:
                prop_beat = dict(beat)
                prop_beat["props"] = [beat["props"][slot]]
                animate_prop(prop_obj, prop_beat, start, end, index)
                if beat.get("physics_visual") in ("collision", "energy"):
                    add_impact_effects(m, beat["props"][slot], start, end, index)
        animate_camera(camera, beat, start, end)
        add_caption(camera, beat.get("caption", ""), start, end, m, index)
        add_physics_callout(camera, beat, start, end, m, index)

    # Smooth easing keeps character/camera acting alive; collision keyframes
    # still pin the contact and rebound moments to explicit frames.
    for obj in bpy.data.objects:
        if obj.animation_data and obj.animation_data.action:
            try:
                for layer in obj.animation_data.action.layers:
                    for strip in layer.strips:
                        for bag in strip.channelbags:
                            for curve in bag.fcurves:
                                for point in curve.keyframe_points:
                                    point.interpolation = "BEZIER"
            except (AttributeError, TypeError):
                pass
    scene.frame_set(1)
    render_frame_sequence(scene, frames_dir, resume=resume)


def main():
    cli = args_from_cli()
    with open(cli.story, "r", encoding="utf-8") as handle:
        payload = json.load(handle)
    config = compile_episode(payload, fps=cli.fps)
    config["width"] = cli.width
    config["height"] = cli.height
    config["samples"] = cli.samples
    config["render_scale"] = cli.render_scale
    config["character_style"] = cli.character_style
    os.makedirs("output", exist_ok=True)
    with open("output/storyboard.json", "w", encoding="utf-8") as handle:
        json.dump(config, handle, indent=2)
    with open("output/narration.txt", "w", encoding="utf-8") as handle:
        handle.write(config["narration"].strip() + "\n")
    render_episode(payload, config, cli.frames_dir, resume=cli.resume)


if __name__ == "__main__":
    main()
