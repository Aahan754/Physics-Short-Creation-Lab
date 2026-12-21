"""Procedural cinematic 2D scene engine for physics storytelling.

The engine uses original vector-like characters and generated environments. It is
deterministic, works offline in GitHub Actions, and needs no paid rendering API.
"""
import math
import os
import random
import textwrap
from PIL import Image, ImageDraw, ImageFont

W, H = 720, 1280
INK = (24, 27, 35)
WHITE = (250, 249, 245)
PALETTES = {
    "space": ((10, 18, 42), (42, 55, 94), (255, 205, 95)),
    "lab": ((28, 43, 57), (65, 91, 105), (92, 218, 210)),
    "city": ((36, 48, 72), (104, 119, 145), (255, 174, 92)),
    "ocean": ((8, 55, 83), (30, 132, 151), (112, 225, 224)),
    "desert": ((111, 64, 45), (229, 155, 91), (255, 226, 159)),
    "default": ((34, 42, 58), (105, 116, 132), (255, 192, 105)),
}


def font(size, bold=False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def smooth(v):
    v = clamp(v)
    return v * v * (3 - 2 * v)


def scene_kind(scene):
    text = " ".join(str(scene.get(k, "")) for k in ("visual", "caption", "setting", "action")).lower()
    for key, words in {
        "space": ("space", "planet", "orbit", "moon", "rocket", "star", "gravity well"),
        "lab": ("lab", "experiment", "scientist", "quantum", "atom", "tunnel", "magnet", "electric"),
        "city": ("city", "street", "car", "train", "building", "traffic"),
        "ocean": ("ocean", "underwater", "water", "wave", "submarine"),
        "desert": ("desert", "sand", "canyon", "sun", "hot"),
    }.items():
        if any(word in text for word in words):
            return key
    return "default"


def action_kind(scene):
    text = " ".join(str(scene.get(k, "")) for k in ("visual", "action", "caption")).lower()
    for key, words in {
        "jump": ("jump", "launch", "bounce", "spring"),
        "fall": ("fall", "drop", "crash", "plunge"),
        "run": ("run", "chase", "race", "accelerat", "speed"),
        "push": ("push", "pull", "force", "shove"),
        "point": ("point", "show", "reveal", "explain"),
        "think": ("think", "wonder", "question", "imagine"),
    }.items():
        if any(word in text for word in words):
            return key
    return "walk"


def draw_gradient(im, top, bottom):
    # One horizontal Pillow primitive per row avoids a slow Python pixel loop.
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / max(1, H - 1)
        c = tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3))
        d.line((0, y, W, y), fill=c)


def star_field(draw, seed, accent, phase):
    rng = random.Random(seed)
    for i in range(70):
        x, y = rng.randrange(W), rng.randrange(30, 850)
        r = 1 + (i % 3 == 0)
        twinkle = 0.45 + 0.55 * abs(math.sin(phase * 6 + i))
        color = tuple(int(c * twinkle) for c in accent)
        draw.ellipse((x-r, y-r, x+r, y+r), fill=color)


def background(kind, phase, seed):
    top, bottom, accent = PALETTES[kind]
    im = Image.new("RGB", (W, H))
    draw_gradient(im, top, bottom)
    d = ImageDraw.Draw(im, "RGBA")
    if kind == "space":
        star_field(d, seed, accent, phase)
        d.ellipse((445, 170, 810, 535), fill=(77, 108, 150, 255), outline=(190, 211, 232, 255), width=5)
        d.ellipse((490, 205, 760, 475), fill=(112, 137, 165, 255))
        for j in range(8):
            x = 500 + j * 32
            d.arc((x, 230, x+170, 440), 80, 260, fill=(45, 73, 105, 180), width=3)
    elif kind == "lab":
        for x in range(45, W, 155):
            d.rounded_rectangle((x, 170, x+118, 600), 12, fill=(205, 224, 226, 24), outline=(220, 245, 245, 65), width=2)
            d.line((x+15, 500, x+100, 500), fill=(140, 230, 223, 85), width=3)
        d.rectangle((0, 870, W, 1280), fill=(14, 25, 37, 220))
        d.line((0, 870, W, 870), fill=(130, 190, 197, 120), width=4)
    elif kind == "city":
        rng = random.Random(seed)
        for x in range(-20, W, 105):
            h = rng.randrange(220, 520)
            d.rectangle((x, 880-h, x+82, 880), fill=(18, 28, 48, 170))
            for yy in range(900-h+25, 860, 42):
                for xx in range(x+12, x+75, 24):
                    d.rectangle((xx, yy, xx+8, yy+15), fill=(255, 209, 120, 150))
        d.rectangle((0, 880, W, H), fill=(31, 38, 50, 255))
        d.line((0, 880, W, 880), fill=(255, 190, 110, 120), width=4)
    elif kind == "ocean":
        for y in range(250, 900, 115):
            pts = [(x, y + int(14*math.sin(x/60 + phase*5 + y))) for x in range(-20, W+30, 20)]
            d.line(pts, fill=(130, 239, 238, 70), width=4)
        d.ellipse((500, 260, 610, 370), fill=(255, 224, 155, 190))
        d.rectangle((0, 910, W, H), fill=(3, 38, 63, 210))
    elif kind == "desert":
        d.ellipse((500, 140, 650, 290), fill=(255, 222, 151, 240))
        d.polygon([(0, 850), (150, 590), (320, 850)], fill=(133, 77, 55, 255))
        d.polygon([(240, 870), (500, 560), (760, 870)], fill=(157, 92, 61, 255))
        d.rectangle((0, 900, W, H), fill=(112, 65, 49, 255))
    else:
        d.ellipse((500, 160, 640, 300), fill=(255, 214, 143, 190))
        d.polygon([(0, 920), (170, 650), (350, 920)], fill=(35, 62, 76, 180))
        d.polygon([(260, 920), (510, 690), (760, 920)], fill=(43, 72, 83, 190))
        d.rectangle((0, 930, W, H), fill=(30, 38, 49, 240))
    return im


def character(draw, x, floor, phase, action="walk", color=(239, 113, 86), scale=1.0, emotion="curious"):
    s = scale
    moving = math.sin(phase * math.tau)
    jump = math.sin(math.pi * clamp(phase)) if action == "jump" else 0
    fall = math.sin(phase * math.pi / 2) if action == "fall" else 0
    yoff = -105 * jump if action == "jump" else 55 * fall
    cx, gy = int(x), int(floor + yoff)
    # Ground shadow and soft contact shadow.
    draw.ellipse((cx-76*s, floor-9*s, cx+76*s, floor+10*s), fill=(0, 0, 0, 65))
    head = 48*s
    hy = gy - 325*s
    # Shoes and articulated legs.
    stride = moving * 48*s if action in ("walk", "run") else 0
    hip = (cx, gy-150*s)
    knee1 = (cx-32*s+stride, gy-78*s)
    knee2 = (cx+30*s-stride, gy-76*s)
    foot1 = (cx-48*s+stride*1.35, gy-5*s)
    foot2 = (cx+48*s-stride*1.35, gy-5*s)
    if action == "jump":
        knee1, knee2 = (cx-48*s, gy-65*s), (cx+48*s, gy-105*s)
        foot1, foot2 = (cx-85*s, gy-105*s), (cx+85*s, gy-145*s)
    if action == "fall":
        knee1, knee2 = (cx-85*s, gy-70*s), (cx+65*s, gy-120*s)
        foot1, foot2 = (cx-125*s, gy-70*s), (cx+115*s, gy-170*s)
    lw = max(5, int(17*s))
    draw.line([hip, knee1, foot1], fill=INK, width=lw, joint="curve")
    draw.line([hip, knee2, foot2], fill=INK, width=lw, joint="curve")
    for fx, fy in (foot1, foot2):
        draw.rounded_rectangle((fx-20*s, fy-10*s, fx+22*s, fy+7*s), radius=int(8*s), fill=(245, 241, 228), outline=INK, width=max(2,int(4*s)))
    # Torso with colored jacket.
    shoulder_y = gy - 285*s
    draw.rounded_rectangle((cx-43*s, shoulder_y, cx+43*s, gy-145*s), radius=int(25*s), fill=color, outline=INK, width=max(3,int(5*s)))
    # Arms act in each beat.
    if action == "point":
        a1 = [(cx-36*s, shoulder_y+25*s), (cx-80*s, shoulder_y+75*s), (cx-95*s, shoulder_y+118*s)]
        a2 = [(cx+36*s, shoulder_y+25*s), (cx+95*s, shoulder_y-5*s), (cx+150*s, shoulder_y-32*s)]
    elif action == "push":
        a1 = [(cx-36*s, shoulder_y+25*s), (cx-85*s, shoulder_y+60*s), (cx-125*s, shoulder_y+60*s)]
        a2 = [(cx+36*s, shoulder_y+25*s), (cx+90*s, shoulder_y+45*s), (cx+135*s, shoulder_y+45*s)]
    elif action == "think":
        a1 = [(cx-36*s, shoulder_y+25*s), (cx-80*s, shoulder_y+80*s), (cx-35*s, hy+45*s)]
        a2 = [(cx+36*s, shoulder_y+25*s), (cx+72*s, shoulder_y-10*s), (cx+28*s, hy+40*s)]
    elif action == "fall":
        a1 = [(cx-36*s, shoulder_y+25*s), (cx-100*s, shoulder_y-20*s), (cx-145*s, shoulder_y-55*s)]
        a2 = [(cx+36*s, shoulder_y+25*s), (cx+100*s, shoulder_y-5*s), (cx+145*s, shoulder_y-45*s)]
    else:
        swing = 1.6 if action == "run" else 1.0
        a1 = [(cx-36*s, shoulder_y+25*s), (cx-72*s, shoulder_y+70*s+moving*25*s*swing), (cx-90*s, shoulder_y+120*s+moving*35*s*swing)]
        a2 = [(cx+36*s, shoulder_y+25*s), (cx+72*s, shoulder_y+70*s-moving*25*s*swing), (cx+90*s, shoulder_y+120*s-moving*35*s*swing)]
    draw.line(a1, fill=INK, width=max(5,int(15*s)), joint="curve")
    draw.line(a2, fill=INK, width=max(5,int(15*s)), joint="curve")
    for hx, hy2 in (a1[-1], a2[-1]):
        draw.ellipse((hx-9*s, hy2-9*s, hx+9*s, hy2+9*s), fill=(244, 194, 151), outline=INK, width=max(2,int(3*s)))
    # Large readable face.
    draw.ellipse((cx-head, hy-head, cx+head, hy+head), fill=(244, 194, 151), outline=INK, width=max(4,int(6*s)))
    eye_y = hy - 5*s
    for ex in (cx-17*s, cx+17*s):
        draw.ellipse((ex-5*s, eye_y-5*s, ex+5*s, eye_y+7*s), fill=INK)
    if emotion == "surprised":
        draw.ellipse((cx-9*s, hy+13*s, cx+9*s, hy+35*s), outline=INK, width=max(2,int(4*s)))
    elif emotion == "happy":
        draw.arc((cx-22*s, hy+8*s, cx+22*s, hy+37*s), 5, 175, fill=INK, width=max(3,int(4*s)))
    else:
        draw.arc((cx-18*s, hy+15*s, cx+18*s, hy+34*s), 195, 345, fill=INK, width=max(3,int(4*s)))


def prop(draw, kind, x, y, phase, accent):
    bob = math.sin(phase * math.tau) * 13
    x, y = int(x), int(y + bob)
    if kind in ("ball", "bounce", "collision"):
        r = 43
        draw.ellipse((x-r, y-r, x+r, y+r), fill=(255, 190, 75), outline=INK, width=5)
        draw.arc((x-r+9, y-r+9, x+r-9, y+r-9), 40, 300, fill=(255, 239, 193), width=5)
    elif kind in ("planet", "orbit", "gravity"):
        draw.ellipse((x-55, y-55, x+55, y+55), fill=(91, 160, 213), outline=INK, width=5)
        draw.arc((x-95, y-35, x+95, y+35), 185, 355, fill=accent, width=7)
    elif kind in ("magnet", "electric", "force"):
        draw.rounded_rectangle((x-65, y-48, x-10, y+55), 12, fill=(227, 75, 82), outline=INK, width=4)
        draw.rounded_rectangle((x+10, y-48, x+65, y+55), 12, fill=(69, 128, 220), outline=INK, width=4)
        draw.rectangle((x-65, y-55, x-10, y-30), fill=WHITE)
        draw.rectangle((x+10, y-55, x+65, y-30), fill=WHITE)
    elif kind in ("rocket", "launch"):
        draw.polygon([(x, y-75), (x-36, y+35), (x+36, y+35)], fill=(230, 235, 239), outline=INK)
        draw.ellipse((x-13, y-10, x+13, y+16), fill=(88, 170, 220), outline=INK, width=3)
        draw.polygon([(x-20,y+35),(x,y+90),(x+20,y+35)], fill=(255,140,55))
    else:
        draw.rounded_rectangle((x-52, y-42, x+52, y+42), 12, fill=accent, outline=INK, width=5)


def draw_caption(draw, caption, scene_index, total_scenes, phase):
    # Dark cinematic lower-third with a bright scene-progress accent.
    y0 = 1000
    draw.rounded_rectangle((34, y0, W-34, 1218), radius=28, fill=(8, 13, 22, 225), outline=(255,255,255,45), width=2)
    draw.rounded_rectangle((55, y0+22, 63, 1190), radius=4, fill=(255, 190, 80, 255))
    words = textwrap.wrap(str(caption).upper(), width=25)[:3]
    f = font(39 if len(words) <= 2 else 34, True)
    draw.multiline_text((88, y0+42), "\n".join(words), font=f, fill=WHITE, spacing=12, stroke_width=1, stroke_fill=(0,0,0,80))
    bar_x, bar_y, bar_w = 88, 1185, W-150
    draw.rounded_rectangle((bar_x,bar_y,bar_x+bar_w,bar_y+5), 3, fill=(255,255,255,55))
    progress = (scene_index + clamp(phase)) / max(1,total_scenes)
    draw.rounded_rectangle((bar_x,bar_y,bar_x+bar_w*progress,bar_y+5), 3, fill=(255,190,80,255))



def physics_visual_kind(scene):
    """Choose a teachable diagram for this physics beat."""
    allowed = {"gravity", "air_resistance", "projectile", "orbit", "wave", "refraction", "circuit", "magnetism", "collision", "generic"}
    explicit = str(scene.get("physics_visual", "")).strip().lower().replace("-", "_").replace(" ", "_")
    if explicit in allowed: return explicit
    text = " ".join(str(scene.get(k, "")) for k in ("visual", "caption", "action")).lower()
    rules = [
        ("air_resistance", ("air resistance", "drag", "terminal velocity")),
        ("refraction", ("refraction", "refract", "light bends", "snell")),
        ("circuit", ("circuit", "electric current", "voltage", "resistor", "battery")),
        ("magnetism", ("magnet", "magnetic field")),
        ("wave", ("wave", "frequency", "wavelength", "sound")),
        ("orbit", ("orbit", "satellite", "planet")),
        ("projectile", ("projectile", "trajectory", "cannon", "thrown")),
        ("collision", ("collision", "momentum", "crash", "bounce")),
        ("gravity", ("gravity", "fall", "drop", "weight", "free fall")),
    ]
    return next((kind for kind, words in rules if any(w in text for w in words)), "generic")


def draw_explanatory_visual(draw, scene, phase, accent):
    """Render a labeled science diagram beside the character."""
    kind = physics_visual_kind(scene)
    x0, y0, x1, y1 = 355, 205, 675, 805
    draw.rounded_rectangle((x0,y0,x1,y1),24,fill=(8,15,28,218),outline=(*accent,220),width=3)
    titles = {"gravity":"GRAVITY","air_resistance":"TWO FORCES","projectile":"PROJECTILE PATH","orbit":"ORBIT","wave":"WAVE MOTION","refraction":"LIGHT BENDS","circuit":"CLOSED CIRCUIT","magnetism":"MAGNETIC FIELD","collision":"MOMENTUM","generic":"CAUSE AND EFFECT"}
    draw.text((x0+18,y0+18),titles[kind],font=font(22,True),fill=(255,255,255,255))
    white=(245,248,252,255); yellow=(255,204,92,255); cyan=(100,220,235,255); red=(255,125,112,255)
    def arrow(p,q,color,label):
        draw.line((p,q),fill=color,width=7)
        ang=math.atan2(q[1]-p[1],q[0]-p[0]); size=18
        l=(q[0]-size*math.cos(ang-.55),q[1]-size*math.sin(ang-.55))
        r=(q[0]-size*math.cos(ang+.55),q[1]-size*math.sin(ang+.55))
        draw.polygon((q,l,r),fill=color)
        draw.text((p[0]+5,p[1]-30),label,font=font(16,True),fill=color)
    if kind == "gravity":
        bx,by=515,350+int(190*phase*phase)
        draw.ellipse((bx-30,by-30,bx+30,by+30),fill=yellow,outline=white,width=4)
        arrow((bx+55,by-55),(bx+55,min(735,by+125)),red,"WEIGHT")
        draw.text((x0+22,y1-65),"Downward acceleration",font=font(16,True),fill=white)
    elif kind == "air_resistance":
        bx,by=515,500
        draw.ellipse((bx-30,by-30,bx+30,by+30),fill=yellow,outline=white,width=4)
        arrow((bx+55,by-65),(bx+55,by-5),cyan,"DRAG")
        arrow((bx-55,by+65),(bx-55,by+5),red,"WEIGHT")
        draw.text((x0+22,y1-65),"Opposing forces",font=font(16,True),fill=white)
    elif kind in ("projectile","collision"):
        if kind == "projectile":
            pts=[(x0+28+int(255*i/30),y0+420-int(260*4*(i/30)*(1-i/30))) for i in range(31)]
            draw.line(pts,fill=yellow,width=6)
            px,py=pts[int(30*phase)]
            draw.ellipse((px-13,py-13,px+13,py+13),fill=white)
            arrow((px,py),(min(x1-18,px+75),max(y0+90,py-40)),cyan,"VELOCITY")
            draw.text((x0+22,y1-65),"Horizontal + vertical motion",font=font(14,True),fill=white)
        else:
            left=430+int(35*math.sin(phase*math.pi)); right=600-int(35*math.sin(phase*math.pi))
            draw.ellipse((left-27,453,left+27,507),fill=cyan,outline=white,width=3)
            draw.ellipse((right-27,453,right+27,507),fill=red,outline=white,width=3)
            arrow((left+5,535),(left+85,535),cyan,"BEFORE")
            arrow((right-5,600),(right-85,600),red,"AFTER")
            draw.text((x0+22,y1-65),"Momentum is transferred",font=font(14,True),fill=white)
    elif kind == "orbit":
        cx,cy=515,505
        draw.ellipse((cx-65,cy-65,cx+65,cy+65),fill=(76,145,215,255),outline=white,width=4)
        draw.ellipse((cx-120,cy-120,cx+120,cy+120),outline=cyan,width=3)
        ang=phase*math.tau; sx,sy=cx+int(120*math.cos(ang)),cy+int(120*math.sin(ang))
        draw.ellipse((sx-15,sy-15,sx+15,sy+15),fill=yellow,outline=white,width=3)
        arrow((sx,sy),(sx-int(55*math.cos(ang)),sy-int(55*math.sin(ang))),red,"INWARD")
        draw.text((x0+22,y1-65),"Gravity bends the path",font=font(15,True),fill=white)
    elif kind == "wave":
        mid=500
        pts=[(x0+20+i*9,mid-int(85*math.sin(i/30*math.tau*1.6))) for i in range(31)]
        draw.line(pts,fill=cyan,width=6)
        draw.line((x0+20,mid,x1-20,mid),fill=(255,255,255,100),width=2)
        draw.line((x0+95,mid+120,x0+95,mid-120),fill=yellow,width=3)
        draw.text((x0+22,y1-65),"Amplitude and wavelength",font=font(14,True),fill=white)
    elif kind == "refraction":
        boundary=510
        draw.line((x0+20,boundary,x1-20,boundary),fill=white,width=4)
        draw.text((x0+22,boundary-45),"AIR",font=font(16,True),fill=white)
        draw.text((x0+22,boundary+25),"GLASS / WATER",font=font(14,True),fill=white)
        draw.line((480,320,480,boundary+210),fill=(255,255,255,120),width=2)
        draw.line((405,365,480,boundary),fill=yellow,width=7)
        draw.line((480,boundary,555,boundary+145),fill=cyan,width=7)
        draw.text((x0+22,y1-65),"Direction changes at boundary",font=font(13,True),fill=white)
    elif kind == "circuit":
        draw.line((430,390,600,390,600,650,430,650,430,390),fill=cyan,width=7)
        draw.rectangle((415,485,445,555),fill=red,outline=white,width=3)
        draw.ellipse((565,470,635,540),outline=yellow,width=6)
        draw.line((585,505,615,505),fill=yellow,width=4)
        for i in range(4):
            px=455+int(((phase+i*.25)%1)*125)
            draw.ellipse((px-7,382,px+7,398),fill=yellow)
        draw.text((x0+22,y1-65),"Charges move in a loop",font=font(15,True),fill=white)
    elif kind == "magnetism":
        draw.rounded_rectangle((460,440,570,555),12,fill=red,outline=white,width=3)
        draw.text((478,480),"N",font=font(28,True),fill=white)
        draw.text((478,515),"S",font=font(28,True),fill=white)
        for rad in (85,125):
            draw.arc((515-rad,495-rad,515+rad,495+rad),190,350,fill=cyan,width=4)
            draw.arc((515-rad,495-rad,515+rad,495+rad),10,170,fill=cyan,width=4)
        draw.text((x0+22,y1-65),"Field surrounds the magnet",font=font(14,True),fill=white)
    else:
        draw.text((x0+25,390),"CAUSE",font=font(27,True),fill=yellow)
        draw.text((x0+25,460),"↓",font=font(52,True),fill=white)
        draw.text((x0+25,545),"EFFECT",font=font(27,True),fill=cyan)
        draw.text((x0+22,y1-65),"Watch the change",font=font(16,True),fill=white)


def render_scene_frame(scene, phase, scene_index, total_scenes, title, seed=0):
    kind = scene_kind(scene)
    action = action_kind(scene)
    top, bottom, accent = PALETTES[kind]
    im = background(kind, phase, seed + scene_index * 17)
    d = ImageDraw.Draw(im, "RGBA")
    # Camera movement: a gentle push-in and lateral drift, with per-scene reframing.
    zoom = 1.0 + 0.14 * smooth(phase)
    drift = math.sin(phase * math.pi * 2) * 58
    camera_bob = math.sin(phase * math.tau * 1.5) * (12 if action in ('run', 'jump', 'fall') else 4)
    floor = 930 + int(camera_bob)
    # Draw animated set dressing and one or two acting characters.
    visual = " ".join(str(scene.get(k, "")) for k in ("visual","action")).lower()
    prop_kind = next((k for k in ("rocket","magnet","electric","force","ball","bounce","collision","planet","orbit","gravity") if k in visual), "object")
    px = 500 + int(95 * math.sin(phase * math.tau))
    py = 680 + int(42 * math.sin(phase * math.tau * 2))
    if action == 'push':
        px = 500 - int(115 * smooth(phase))
    elif action == 'fall':
        py += int(110 * smooth(phase))
    elif action == 'jump':
        py -= int(150 * math.sin(math.pi * phase))
    prop(d, prop_kind, px, py, phase, accent)
    draw_explanatory_visual(d, scene, phase, accent)
    emotion = "surprised" if action in ("fall","jump") else "happy" if action == "run" else "curious"
    cx = 245 + drift if action != 'run' else 145 + 300 * smooth(phase)
    palette = [(239,113,86),(92,177,218),(194,155,232),(238,185,78)]
    character(d, cx, floor, phase, action, palette[scene_index % len(palette)], 1.0, emotion)
    # Give every other beat a visible supporting character to create interaction.
    if scene_index % 2 == 1 or any(w in visual for w in ('two','friend','collision','meet','together','both','they')):
        second_action = 'fall' if action == 'fall' else 'jump' if action == 'jump' else 'point'
        character(d, 565-drift, floor, 1-phase, second_action, palette[(scene_index+1) % len(palette)], 0.76, 'surprised' if action in ('fall','jump') else 'happy')
    # Motion streaks and force/trajectory graphics are animated with the action.
    if action in ('run','fall','jump','push'):
        for j in range(6):
            yy = 570 + j*34
            x0 = int(35 + ((j*47 + phase*230) % 180))
            d.line((x0, yy, x0+95, yy), fill=(*accent, 155), width=5)
    # A scene-specific impact flash makes the physical event read clearly.
    if action in ('push','fall','jump') and 0.35 < phase < 0.72:
        fx, fy = int(px), int(py)
        for radius in (34, 58, 82):
            d.arc((fx-radius,fy-radius,fx+radius,fy+radius), 195, 345, fill=(*accent,180), width=5)
    if any(w in visual for w in ("gravity","orbit","force","velocity","speed","acceleration")):
        ax, ay = 505, 470
        d.line((ax,ay,ax+int(85*math.cos(phase*math.tau)),ay+int(85*math.sin(phase*math.tau))), fill=(*accent,235), width=8)
        d.ellipse((ax-9,ay-9,ax+9,ay+9), fill=(*accent,255))
    # Header, chapter marker, and caption.
    d.rounded_rectangle((34, 35, W-34, 105), 18, fill=(8,13,22,150))
    d.text((58, 55), "THE PHYSICS FILES", font=font(22, True), fill=WHITE)
    d.text((W-155, 57), f"{scene_index+1:02d} / {total_scenes:02d}", font=font(19, True), fill=accent)
    draw_caption(d, scene.get("caption") or title, scene_index, total_scenes, phase)
    if abs(zoom-1.0) > 0.001:
        nw, nh = int(W*zoom), int(H*zoom)
        im = im.resize((nw,nh), Image.Resampling.LANCZOS)
        left = max(0, min(nw-W, (nw-W)//2 + int(drift*0.35)))
        topcrop = max(0, min(nh-H, (nh-H)//2))
        im = im.crop((left, topcrop, left+W, topcrop+H))
    return im


def render_story_frames(script, folder, seconds, fps):
    os.makedirs(folder, exist_ok=True)
    scenes = script.get("scenes") or [{"visual":"A curious character discovers a physics mystery","caption":"PHYSICS IS STRANGER THAN YOU THINK","action":"think","setting":"cinematic science lab"}]
    total_frames = max(1, int(seconds * fps))
    weights = [max(1.0, float(s.get("seconds", 1) or 1)) for s in scenes]
    total_weight = sum(weights)
    boundaries = []
    cursor = 0.0
    for weight in weights:
        boundaries.append((int(round(cursor * total_frames / total_weight)),
                           int(round((cursor + weight) * total_frames / total_weight))))
        cursor += weight
    boundaries = [(a, max(a + 1, b)) for a, b in boundaries]
    boundaries[-1] = (min(boundaries[-1][0], total_frames - 1), total_frames)
    for frame in range(total_frames):
        idx = next((i for i,(a,b) in enumerate(boundaries) if a <= frame < b), len(scenes)-1)
        start, end = boundaries[idx]
        phase = (frame-start) / max(1,end-start-1)
        im = render_scene_frame(scenes[idx], phase, idx, len(scenes), script.get("title","A PHYSICS MYSTERY"), seed=idx)
        im.save(os.path.join(folder, f"{frame:06d}.jpg"), quality=92, optimize=True)
