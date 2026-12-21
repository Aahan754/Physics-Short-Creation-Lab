"""Headless Blender prototype: a polished 3D stickman reacts to a bouncing ball.

Run with:
  blender --background --python studio/blender/prototype_scene.py -- --frames-dir output/blender_frames
The workflow encodes the rendered PNG sequence into a vertical MP4.
"""
import argparse
import math
import os
import sys

import bpy
from mathutils import Vector


def arguments():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames-dir", default="output/blender_frames")
    parser.add_argument("--width", type=int, default=720)
    parser.add_argument("--height", type=int, default=1280)
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--seconds", type=int, default=8)
    return parser.parse_args(args)


def material(name, color, metallic=0.0, roughness=0.55):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def cube(name, location, scale, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("Soft rounded edges", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    return obj


def sphere(name, location, scale, mat, segments=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=20, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return obj


def cylinder_between(name, start, end, radius, mat):
    a, b = Vector(start), Vector(end)
    direction = b - a
    midpoint = (a + b) / 2
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=radius, depth=direction.length, location=midpoint)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = direction.to_track_quat("Z", "Y")
    obj.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    bevel = obj.modifiers.new("Rounded limb edges", "BEVEL")
    bevel.width = radius * 0.45
    bevel.segments = 3
    obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return obj


def key(obj, frame, location=None, rotation=None):
    if location is not None:
        obj.location = location
        obj.keyframe_insert(data_path="location", frame=frame)
    if rotation is not None:
        obj.rotation_euler = rotation
        obj.keyframe_insert(data_path="rotation_euler", frame=frame)


def smooth_animation(obj):
    """Keep Blender's default Bezier interpolation across legacy and layered Actions.

    Blender 5.0 replaced the old Action.fcurves API with layered Actions.
    Keyframe insertion already defaults to Bezier interpolation, so there is
    no need to traverse version-specific F-Curve collections here.
    """
    return None


def look_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def area_light(name, location, energy, color, size, target):
    bpy.ops.object.light_add(type="AREA", location=location)
    light = bpy.context.object
    light.name = name
    light.data.energy = energy
    light.data.color = color
    light.data.shape = "DISK"
    light.data.size = size
    look_at(light, target)
    return light


def build_character(mats):
    # Deliberately unmistakable stickman silhouette: oversized round head,
    # narrow torso, thin articulated-looking limbs, simple expressive face.
    x, y = -0.72, -0.05
    torso = cylinder_between("Stickman | hoodie torso", (x, y, 1.0), (x, y, 2.0), 0.29, mats["hoodie"])
    head = sphere("Stickman | oversized rounded head", (x, y, 2.48), (0.62, 0.54, 0.62), mats["skin"])
    sphere("Stickman | hair cap", (x, y + 0.015, 2.91), (0.60, 0.53, 0.22), mats["hair"])
    # Eyes and smile face the front camera (negative Y).
    for eye_x in (x - 0.20, x + 0.20):
        sphere("Stickman | eye", (eye_x, y - 0.515, 2.52), (0.055, 0.035, 0.075), mats["ink"], 20)
    # Smile as a short curved bevelled line.
    curve = bpy.data.curves.new("Friendly smile", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = 0.018
    curve.bevel_resolution = 3
    spline = curve.splines.new("POLY")
    spline.points.add(8)
    for i, p in enumerate(spline.points):
        t = i / 8
        p.co = (x - 0.13 + 0.26 * t, y - 0.548, 2.31 + 0.07 * math.sin(math.pi * t), 1)
    smile = bpy.data.objects.new("Stickman | smile", curve)
    bpy.context.collection.objects.link(smile)
    smile.data.materials.append(mats["ink"])

    # Arms and legs are separate rounded 3D segments. Shoulder/hip pivots
    # are animated so gestures visibly explain the character's reaction.
    arm_pivots, leg_pivots = [], []
    for side in (-1, 1):
        shoulder = bpy.data.objects.new("Shoulder pivot", None)
        bpy.context.collection.objects.link(shoulder)
        shoulder.location = (x + side * 0.28, y, 1.88)
        arm = cylinder_between("Stickman | upper arm", (0, 0, 0), (0, 0, -0.68), 0.075, mats["skin"])
        arm.parent = shoulder
        arm.location = (0, 0, -0.34)
        hand = sphere("Stickman | hand", (0, 0, -0.70), (0.105, 0.105, 0.105), mats["skin"])
        hand.parent = shoulder
        hand.location = (0, 0, -0.70)
        arm_pivots.append((shoulder, side))

        hip = bpy.data.objects.new("Hip pivot", None)
        bpy.context.collection.objects.link(hip)
        hip.location = (x + side * 0.14, y, 1.03)
        leg = cylinder_between("Stickman | leg", (0, 0, 0), (0, 0, -0.82), 0.09, mats["pants"])
        leg.parent = hip
        leg.location = (0, 0, -0.41)
        foot = sphere("Stickman | shoe", (0, 0, -0.84), (0.22, 0.13, 0.10), mats["shoe"])
        foot.parent = hip
        foot.location = (0, -0.035, -0.84)
        leg_pivots.append((hip, side))

    # Small hoodie pocket makes the torso read as clothing, not a human body.
    cube("Hoodie pocket", (x, y - 0.292, 1.35), (0.28, 0.025, 0.20), mats["hoodie_detail"], 0.045)

    # Surprise reaction: arms lift as the ball approaches, then settle.
    for pivot, side in arm_pivots:
        key(pivot, 1, rotation=(0, 0, side * 0.12))
        key(pivot, 34, rotation=(0, side * 0.15, side * -0.35))
        key(pivot, 52, rotation=(0, side * 0.15, side * -1.05))
        key(pivot, 86, rotation=(0, side * 0.05, side * -0.18))
        smooth_animation(pivot)
    for pivot, side in leg_pivots:
        key(pivot, 1, rotation=(0, side * 0.025, 0))
        key(pivot, 52, rotation=(0, side * 0.07, 0))
        key(pivot, 86, rotation=(0, side * 0.025, 0))
        smooth_animation(pivot)
    key(head, 1, location=(x, y, 2.48))
    key(head, 34, location=(x, y, 2.52))
    key(head, 52, location=(x, y, 2.60))
    key(head, 86, location=(x, y, 2.48))
    smooth_animation(head)
    return torso


def build_scene(args):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    mats = {
        "skin": material("Warm porcelain", (0.91, 0.78, 0.66), roughness=0.38),
        "hair": material("Deep charcoal hair", (0.025, 0.035, 0.055), roughness=0.32),
        "hoodie": material("Teal hoodie", (0.035, 0.36, 0.39), roughness=0.48),
        "hoodie_detail": material("Hoodie pocket", (0.025, 0.27, 0.30)),
        "pants": material("Dark trousers", (0.10, 0.14, 0.22)),
        "shoe": material("Sneakers", (0.90, 0.91, 0.87), roughness=0.4),
        "ink": material("Facial details", (0.018, 0.022, 0.03), roughness=0.3),
        "wall": material("Warm classroom wall", (0.66, 0.73, 0.72)),
        "floor": material("Polished floor", (0.25, 0.32, 0.34), roughness=0.3),
        "wood": material("Desk wood", (0.34, 0.19, 0.11)),
        "metal": material("Dark metal", (0.09, 0.13, 0.17), metallic=0.45),
        "ball": material("Bright orange ball", (1.0, 0.22, 0.035), roughness=0.28),
        "glass": material("Blue window glass", (0.12, 0.40, 0.56), metallic=0.1, roughness=0.22),
    }
    cube("Classroom floor", (0, 0.8, -0.18), (12, 12, 0.35), mats["floor"], 0.08)
    cube("Back wall", (0, 3.2, 3.0), (12, 0.35, 6.4), mats["wall"], 0.08)
    cube("Window", (2.4, 2.99, 3.75), (2.7, 0.035, 2.2), mats["glass"], 0.04)
    cube("Window frame vertical", (2.4, 2.94, 3.75), (0.07, 0.08, 2.3), mats["shoe"], 0.015)
    cube("Window frame horizontal", (2.4, 2.94, 3.75), (2.8, 0.08, 0.07), mats["shoe"], 0.015)
    # A desk and books give the scene scale and a recognisable setting.
    cube("Desk top", (1.55, 0.15, 1.05), (2.0, 1.0, 0.16), mats["wood"], 0.08)
    for lx in (0.78, 2.32):
        cylinder_between("Desk leg", (lx, 0.15, 0.0), (lx, 0.15, 1.0), 0.055, mats["metal"])
    cube("Textbook", (1.65, -0.02, 1.17), (0.52, 0.38, 0.12), mats["hoodie"], 0.035)

    build_character(mats)
    ball = sphere("Physics prop | bouncing ball", (1.15, -0.25, 3.5), (0.34, 0.34, 0.34), mats["ball"], 40)
    bounce = [(1, 3.5), (24, 1.7), (34, 0.35), (43, 1.25), (52, 0.35), (59, 0.85), (66, 0.35), (74, 0.58), (82, 0.35), (96, 0.35), (args.seconds * args.fps, 0.35)]
    for frame, z in bounce:
        key(ball, frame, location=(1.15, -0.25, z))
    smooth_animation(ball)

    # A subtle vertical arrow makes the downward motion legible.
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.12, radius2=0, depth=0.30, location=(1.15, -0.3, 2.85), rotation=(math.pi, 0, 0))
    arrow = bpy.context.object
    arrow.name = "Downward motion cue"
    arrow.data.materials.append(mats["ball"])
    arrow.keyframe_insert(data_path="hide_render", frame=1)
    arrow.hide_render = True
    arrow.keyframe_insert(data_path="hide_render", frame=1)
    arrow.hide_render = False
    arrow.keyframe_insert(data_path="hide_render", frame=16)
    arrow.hide_render = True
    arrow.keyframe_insert(data_path="hide_render", frame=30)

    # Soft key/fill/rim lighting and a portrait camera.
    area_light("Large softbox", (-4, -5, 7), 1050, (1.0, 0.82, 0.68), 5.0, (0, 0, 1.8))
    area_light("Cool window fill", (4, 1, 5), 850, (0.58, 0.78, 1.0), 4.0, (0, 0, 2))
    area_light("Warm rim", (0, 3, 5), 1100, (1.0, 0.68, 0.42), 3.0, (0, 0, 2))
    bpy.ops.object.camera_add(location=(0.15, -10.8, 3.25))
    camera = bpy.context.object
    camera.name = "Portrait story camera"
    look_at(camera, (0.15, 0.15, 2.05))
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 7.2
    bpy.context.scene.camera = camera

    scene = bpy.context.scene
    # Blender 5.0's Ubuntu package exposes the Eevee engine as BLENDER_EEVEE;
    # newer/older builds may expose Eevee Next under its own identifier.
    available_engines = {item.identifier for item in scene.render.bl_rna.properties["engine"].enum_items}
    if "BLENDER_EEVEE_NEXT" in available_engines:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    elif "BLENDER_EEVEE" in available_engines:
        scene.render.engine = "BLENDER_EEVEE"
    else:
        raise RuntimeError(f"No supported Eevee render engine found: {sorted(available_engines)}")
    if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 32
    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.height
    scene.render.resolution_percentage = 100
    scene.render.fps = args.fps
    scene.frame_start = 1
    scene.frame_end = args.seconds * args.fps
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.world.color = (0.055, 0.065, 0.085)
    scene.view_settings.view_transform = "AgX"
    scene.render.filepath = os.path.join(args.frames_dir, "frame_")
    scene.camera.data.lens = 45
    os.makedirs(args.frames_dir, exist_ok=True)
    scene.frame_set(1)
    bpy.ops.render.render(animation=True)


def main():
    args = arguments()
    build_scene(args)


if __name__ == "__main__":
    main()
