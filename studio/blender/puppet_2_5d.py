"""Articulated 2.5D stickman puppets for a graphic style in real 3D space."""
from __future__ import annotations

def _key(obj,frame,location=None,rotation=None,scale=None):
    if location is not None: obj.location=location; obj.keyframe_insert(data_path="location",frame=frame)
    if rotation is not None: obj.rotation_euler=rotation; obj.keyframe_insert(data_path="rotation_euler",frame=frame)
    if scale is not None: obj.scale=scale; obj.keyframe_insert(data_path="scale",frame=frame)

def _ellipsoid(bpy,name,location,scale,material,parent=None,segments=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments,ring_count=20,location=location)
    obj=bpy.context.object; obj.name=name; obj.scale=scale; obj.data.materials.append(material); bpy.ops.object.shade_smooth()
    if parent: obj.parent=parent; obj.location=location
    return obj

def _panel(bpy,name,location,dimensions,material,parent=None,bevel=0.025):
    bpy.ops.mesh.primitive_cube_add(size=1,location=location)
    obj=bpy.context.object; obj.name=name; obj.dimensions=dimensions
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); obj.data.materials.append(material)
    if bevel:
        mod=obj.modifiers.new("Graphic soft edge","BEVEL"); mod.width=bevel; mod.segments=3
        obj.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    if parent: obj.parent=parent; obj.location=location
    return obj

def _pivot(bpy,name,location,parent):
    obj=bpy.data.objects.new(name,None); bpy.context.collection.objects.link(obj); obj.parent=parent; obj.location=location
    return obj

def _capsule(bpy,name,parent,length,radius,material):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=radius,depth=length,location=(0,0,-length/2))
    obj=bpy.context.object; obj.name=name; obj.parent=parent; obj.location=(0,0,-length/2); obj.data.materials.append(material)
    bevel=obj.modifiers.new("Rounded capsule ends","BEVEL"); bevel.width=min(radius*0.8,length*0.12); bevel.segments=3
    obj.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    return obj

def build_character(role,x,materials,variant="milo"):
    """Create a shallow graphic stickman with independent head, face and joint controls."""
    import bpy
    before=set(bpy.data.objects); nova=variant=="nova"
    skin=materials["skin"]; ink=materials["ink"]; hair=materials["nova_hair"] if nova else materials["hair"]
    jacket=materials["nova_jacket"] if nova else materials["hoodie"]
    accent=materials["cyan"] if nova else materials["hoodie_detail"]
    root=bpy.data.objects.new(f"{role} | 2.5D puppet root",None); bpy.context.collection.objects.link(root); root.location=(x,0,0)
    torso=_ellipsoid(bpy,f"{role} | graphic torso",(0,0,1.55),(0.24,0.105,0.48),jacket,root)
    head=_ellipsoid(bpy,f"{role} | graphic head",(0,-0.015,2.58),(0.61,0.115,0.62),skin,root,40)
    # These are local head-space offsets, not world-space heights.
    _ellipsoid(bpy,f"{role} | hair cap",(0,-0.025,0.41),(0.62,0.12,0.27),hair,head)
    _ellipsoid(bpy,f"{role} | hair fringe",(0.25,-0.13,0.30),(0.31,0.055,0.15),hair,head)
    eyes=[]; brows=[]
    for side in (-1,1):
        eyes.append(_ellipsoid(bpy,f"{role} | eye {side}",(side*0.20,-0.118,0.055),(0.067,0.025,0.095),ink,head,20))
        brows.append(_panel(bpy,f"{role} | brow {side}",(side*0.20,-0.135,0.22),(0.18,0.035,0.045),hair,head,0.018))
    mouth=_ellipsoid(bpy,f"{role} | mouth",(0,-0.14,-0.21),(0.095,0.025,0.032),ink,head,20)
    _panel(bpy,f"{role} | chest badge",(0.12,-0.112,1.70),(0.11,0.025,0.12),accent,root,0.018)
    _panel(bpy,f"{role} | pocket",(0,-0.112,1.40),(0.22,0.025,0.14),accent,root,0.025)
    arms=[]; legs=[]
    for side in (-1,1):
        shoulder=_pivot(bpy,f"{role} | shoulder {side}",(side*0.31,0,2.00),root)
        _capsule(bpy,f"{role} | upper arm {side}",shoulder,0.62,0.052,skin)
        _ellipsoid(bpy,f"{role} | elbow {side}",(0,0,-0.62),(0.06,0.06,0.06),skin,shoulder)
        elbow=_pivot(bpy,f"{role} | elbow control {side}",(0,0,-0.62),shoulder)
        _capsule(bpy,f"{role} | forearm {side}",elbow,0.58,0.046,skin)
        hand=_ellipsoid(bpy,f"{role} | mitten hand {side}",(0,-0.01,-0.59),(0.105,0.075,0.09),skin,elbow)
        if side==1: _ellipsoid(bpy,f"{role} | wrist accent",(0,-0.01,-0.46),(0.078,0.07,0.035),accent,elbow,20)
        arms.append((shoulder,elbow,side,hand))
        hip=_pivot(bpy,f"{role} | hip {side}",(side*0.15,0,1.08),root)
        _capsule(bpy,f"{role} | upper leg {side}",hip,0.56,0.058,materials["pants"])
        _ellipsoid(bpy,f"{role} | knee {side}",(0,0,-0.56),(0.064,0.06,0.064),materials["pants"],hip)
        knee=_pivot(bpy,f"{role} | knee control {side}",(0,0,-0.76),hip)
        _capsule(bpy,f"{role} | lower leg {side}",knee,0.38,0.05,materials["pants"])
        shoe=_ellipsoid(bpy,f"{role} | shoe {side}",(0.02,-0.045,-0.38),(0.18,0.12,0.075),materials["cream"],knee)
        legs.append((hip,knee,side,shoe))
    objects=[obj for obj in bpy.data.objects if obj not in before]
    return {"style":"2.5d","root":root,"torso":torso,"head":head,"eyes":eyes,"mouth":mouth,
            "brows":brows,"arms":arms,"legs":legs,"objects":objects,"role":role}

def animate_character(rig,beat,start,end,index=0):
    """Animate anticipation, staggered posing, follow-through, expression and blink."""
    actor=beat["actors"][0]; action=str(actor.get("action","react")); emotion=str(actor.get("emotion","curious"))
    span=max(4,end-start); anticipation=start+span//4; peak=start+span//2; follow=start+(span*3)//4
    x=(float(actor.get("x",0.3))-0.5)*5.2; scale=float(actor.get("scale",1.0)); root=rig["root"]
    travel={"walk":0.24,"run":0.52,"stumble":0.18}.get(action,0.0); lift={"jump":0.72,"celebrate":0.20}.get(action,0.0)
    _key(root,start,location=(x-travel,0,0),scale=(scale,scale,scale))
    _key(root,anticipation,location=(x-travel*0.35,0,-0.055 if lift else 0),scale=(scale*1.015,scale*1.015,scale*(0.93 if lift else 1)))
    _key(root,peak,location=(x+travel*0.35,0,lift),scale=(scale*0.99,scale*0.99,scale*(1.07 if lift else 1)))
    _key(root,follow,location=(x+travel,0,lift*0.18),scale=(scale,scale,scale)); _key(root,end,location=(x+travel,0,0),scale=(scale,scale,scale))
    base=(0.24,0.105,0.48)
    for frame,value in ((start,base),(anticipation,(0.25,0.105,0.455)),(peak,(0.24,0.105,0.50)),(follow,(0.242,0.105,0.49)),(end,base)):
        _key(rig["torso"],frame,scale=value)
    tilt={"curious":-0.10,"surprised":-0.18,"worried":0.14,"confident":0.07,"focused":0.035,"happy":-0.06}.get(emotion,0)
    for frame,angle,turn in ((start,0,0),(anticipation,tilt*0.35,-0.04),(peak,tilt,0.08 if emotion=="surprised" else 0),(follow,-tilt*0.25,0),(end,0,0)):
        _key(rig["head"],frame,rotation=(0,angle,turn))
    for shoulder,elbow,side,hand in rig["arms"]:
        gesture={"point":0.95,"demonstrate":0.72,"throw":0.90,"catch":0.82,"brace":0.58,"push":0.52,
                 "react":0.88 if emotion in ("surprised","worried","afraid") else 0.32,"think":0.42,
                 "celebrate":1.05,"jump":0.95,"stumble":0.82,"pull":0.55}.get(action,0.14)
        signed=-side*gesture
        if action in ("push","pull","throw","brace"):
            signed=-0.75 if action in ("push","throw") else 0.55
            axis="x"
        else: axis="y"
        def arm_rotation(value):
            return (value,0,0) if axis=="x" else (0,value,0)
        for frame,value in ((start,0),(anticipation,signed*0.18),(peak-max(0,span//18),signed),(follow,signed*0.70),(end,0)):
            _key(shoulder,frame,rotation=arm_rotation(value))
        bend=0.68 if action in ("catch","brace","react","think") else 0.12 if action in ("throw","push") else 0.32
        for frame,value in ((start,0),(anticipation,bend*0.2),(peak+max(0,span//24),bend),(follow,bend*0.42),(end,0)):
            _key(elbow,frame,rotation=(0,value,0))
    for hip,knee,side,shoe in rig["legs"]:
        swing=0.38 if action in ("walk","run","jump","stumble") else 0.04
        for frame,value in ((start,side*swing),(anticipation,-side*swing*0.55),(peak,side*swing),(follow,side*swing*0.22),(end,0)):
            _key(hip,frame,rotation=(0,value,0))
        bend=0.75 if action in ("jump","fall","stumble","catch") else 0.28 if action in ("walk","run") else 0.04
        for frame,value in ((start,0),(anticipation,bend*0.35),(peak+max(0,span//20),bend),(follow,bend*0.22),(end,0)):
            _key(knee,frame,rotation=(0,value,0))
    mouth_shapes={"surprised":(0.055,0.035,0.08),"happy":(0.13,0.025,0.05),"laughing":(0.14,0.035,0.085),"worried":(0.085,0.025,0.022)}
    _key(rig["mouth"],start,scale=(0.095,0.025,0.032)); _key(rig["mouth"],peak,scale=mouth_shapes.get(emotion,(0.095,0.025,0.032)))
    _key(rig["mouth"],end,scale=(0.095,0.025,0.032))
    for brow,side in zip(rig["brows"],(-1,1)):
        lift_brow=0.055 if emotion=="surprised" else 0.025 if emotion=="worried" else 0
        for frame,z in ((start,0.22),(peak,0.22+lift_brow),(end,0.22)):
            _key(brow,frame,location=(side*0.20,-0.135,z))
    if emotion not in ("surprised","afraid","angry"):
        blink=start+round(span*0.68)
        if blink+2<end:
            for eye in rig["eyes"]:
                _key(eye,start,scale=(0.067,0.025,0.095))
                _key(eye,blink,scale=(0.067,0.025,0.006)); _key(eye,blink+1,scale=(0.067,0.025,0.006))
                _key(eye,blink+2,scale=(0.067,0.025,0.095))
