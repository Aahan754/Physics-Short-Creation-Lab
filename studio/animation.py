"""Procedural cinematic 2D scene engine for physics storytelling.

The engine uses original vector-like characters and generated environments. It is
deterministic, works offline in GitHub Actions, and needs no paid rendering API.
"""
import math
import json
import os
import random
import textwrap
from PIL import Image, ImageDraw, ImageFont
from studio.storyboard import compile_storyboard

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
    elif kind in ("pendulum", "swing"):
        angle = math.radians(42) * math.sin(phase * math.tau)
        pivot = (x, y-135)
        bob = (x+int(135*math.sin(angle)), y-135+int(135*math.cos(angle)))
        draw.ellipse((x-16,y-151,x+16,y-119),fill=(220,225,232),outline=INK,width=3)
        draw.line((pivot,bob),fill=(230,232,235),width=7)
        draw.ellipse((bob[0]-30,bob[1]-30,bob[0]+30,bob[1]+30),fill=(255,190,75),outline=INK,width=5)
    elif kind in ("ramp", "incline"):
        draw.polygon([(x-130,y+75),(x+135,y+75),(x+135,y-105)],fill=(125,139,153),outline=INK)
        draw.line((x-130,y+75,x+135,y-105),fill=(245,245,240),width=6)
        bx=x-95+int(185*smooth(phase))
        by=y+48-int(125*smooth(phase))
        draw.ellipse((bx-24,by-24,bx+24,by+24),fill=(255,190,75),outline=INK,width=4)
    elif kind in ("prism", "glass"):
        draw.polygon([(x-75,y+65),(x+75,y+65),(x,y-75)],fill=(120,220,235,120),outline=(240,250,255,255),width=5)
        draw.line((x-160,y-15,x-48,y-15),fill=(255,220,95,255),width=8)
        for i,col in enumerate(((255,95,95,255),(255,180,75,255),(110,210,255,255))):
            draw.line((x+35,y-5+i*12,x+165,y-55+i*48),fill=col,width=5)
    elif kind in ("battery", "cell"):
        draw.rectangle((x-35,y-65,x+35,y+65),fill=(75,100,125),outline=INK,width=5)
        draw.rectangle((x-17,y-82,x+17,y-65),fill=(235,235,230),outline=INK,width=3)
        draw.text((x-12,y-18),"+",font=font(30,True),fill=WHITE)
    elif kind in ("spring",):
        pts=[]
        for i in range(17):
            pts.append((x+(-24 if i%2==0 else 24),y-90+i*11))
        draw.line(pts,fill=(225,230,238),width=7)
        draw.ellipse((x-38,y+95,x+38,y+125),fill=(255,190,75),outline=INK,width=4)
    else:
        draw.rounded_rectangle((x-52, y-42, x+52, y+42), 12, fill=accent, outline=INK, width=5)


def draw_caption(draw, caption, scene_index, total_scenes, phase):
    y0 = 1050
    draw.rounded_rectangle((28, y0, W-28, 1225), radius=24, fill=(8, 13, 22, 218), outline=(255,255,255,55), width=2)
    words = str(caption or "").upper().split()
    if words:
        visible = max(1, min(len(words), int(math.ceil(phase * len(words))) + 1))
        shown = " ".join(words[max(0, visible-3):visible])
    else:
        shown = "WATCH THIS"
    f = font(38 if len(shown) < 22 else 31, True)
    box = draw.textbbox((0,0), shown, font=f, stroke_width=2)
    tw = box[2]-box[0]
    draw.text(((W-tw)//2, y0+48), shown, font=f, fill=WHITE, stroke_width=2, stroke_fill=(0,0,0,255))
    bar_x, bar_y, bar_w = 45, 1205, W-90
    draw.rounded_rectangle((bar_x,bar_y,bar_x+bar_w,bar_y+5), 3, fill=(255,255,255,65))
    progress = (scene_index + clamp(phase)) / max(1,total_scenes)
    draw.rounded_rectangle((bar_x,bar_y,bar_x+bar_w*progress,bar_y+5), 3, fill=(255,190,80,255))


def draw_world_details(draw, kind, phase, seed):
    rng = random.Random(seed)
    # Three depth bands: far silhouettes, mid-ground architecture, foreground motion.
    shift_far = int(math.sin(phase*math.tau)*10)
    shift_near = int(math.sin(phase*math.tau*0.7)*24)
    if kind == "lab":
        for i,x in enumerate((65,245,500)):
            draw.rounded_rectangle((x+shift_far,220,x+115+shift_far,665),18,fill=(165,220,231,45),outline=(235,250,255,155),width=4)
            for j in range(3):
                draw.line((x+18+shift_far,300+j*105,x+95+shift_far,300+j*105),fill=(120,235,224,95),width=3)
        draw.polygon([(0,850),(720,850),(720,1280),(0,1280)],fill=(17,30,43,255))
        for x in (110,360,610):
            draw.rectangle((x-65,790,x+65,850),fill=(73,96,110,255),outline=(14,23,31,255),width=4)
            draw.line((x-48,805,x+48,805),fill=(170,220,220,180),width=4)
    elif kind == "city":
        for i in range(8):
            x=i*105-30+shift_far
            h=250+(i*73)%270
            draw.rectangle((x,850-h,x+82,850),fill=(33,47,68,255),outline=(15,25,41,255),width=3)
            for yy in range(875-h,830,48):
                for xx in range(x+12,x+72,24):
                    draw.rectangle((xx,yy,xx+9,yy+17),fill=(255,207,119,190))
        draw.polygon([(0,870),(720,870),(720,1280),(0,1280)],fill=(44,52,63,255))
        draw.line((360+shift_near,880,360+shift_near,1280),fill=(255,222,155,170),width=5)
        for y in (965,1120):
            draw.line((0,y,720,y),fill=(225,231,232,100),width=4)
    elif kind == "ocean":
        for row in range(8):
            y=330+row*78
            pts=[(x,y+int(13*math.sin(x/55+phase*5+row))) for x in range(-20,745,18)]
            draw.line(pts,fill=(145,242,239,115-row*8),width=4)
        draw.polygon([(0,900),(720,900),(720,1280),(0,1280)],fill=(4,43,69,255))
        # Foreground ship rail gives the camera a sense of depth.
        draw.line((0,870+shift_near,720,870-shift_near),fill=(122,78,48,255),width=24)
        draw.line((0,858+shift_near,720,858-shift_near),fill=(235,195,128,255),width=7)
    elif kind == "desert":
        draw.polygon([(0,820),(120,520),(270,820)],fill=(147,83,57,255))
        draw.polygon([(260,840),(520,470),(760,840)],fill=(178,105,67,255))
        draw.polygon([(0,930),(250,690),(470,930)],fill=(203,132,80,255))
        draw.polygon([(0,940),(720,900),(720,1280),(0,1280)],fill=(153,89,57,255))
        for i in range(18):
            x=(i*53+shift_near)%760
            draw.ellipse((x,940+(i%4)*55,x+5,943+(i%4)*55),fill=(244,192,125,170))
    elif kind == "space":
        for i in range(65):
            x=(rng.randrange(W)+shift_far)%W
            y=rng.randrange(90,850)
            r=1+(i%4==0)
            glow=0.5+0.5*abs(math.sin(phase*4+i))
            draw.ellipse((x-r,y-r,x+r,y+r),fill=(255,int(210*glow),int(130*glow),220))
        draw.ellipse((485+shift_far,180,830+shift_far,525),fill=(72,111,163,255),outline=(195,220,247,255),width=7)
        draw.ellipse((530+shift_far,220,780+shift_far,470),fill=(107,143,182,255))
        draw.polygon([(0,900),(140,850),(300,885),(470,835),(720,900),(720,1280),(0,1280)],fill=(78,91,112,255))
        for i in range(9):
            x=(i*91+shift_near)%760
            y=930+(i%3)*62
            draw.ellipse((x,y,x+22,y+7),fill=(42,53,69,230))
    # Foreground silhouettes move faster than the distant world (parallax cue).
    for i in range(4):
        x=(i*210-80+shift_near)%820-50
        if kind in ("lab","city"):
            draw.ellipse((x,875,x+75,1000),fill=(12,20,30,110))


def draw_physics_action(draw, kind, phase, x, y, accent):
    white=(250,250,246,255); yellow=(255,213,105,255); cyan=(96,226,236,255); red=(255,117,105,255)
    def arrow(a,b,color,label):
        draw.line((a,b),fill=color,width=7)
        ang=math.atan2(b[1]-a[1],b[0]-a[0]); n=17
        p=(b[0]-n*math.cos(ang-.55),b[1]-n*math.sin(ang-.55))
        q=(b[0]-n*math.cos(ang+.55),b[1]-n*math.sin(ang+.55))
        draw.polygon((b,p,q),fill=color)
        draw.text((a[0]+6,a[1]-28),label,font=font(17,True),fill=color)
    if kind == "gravity":
        bx=x; by=y+int(110*phase*phase)
        draw.ellipse((bx-34,by-34,bx+34,by+34),fill=yellow,outline=white,width=4)
        arrow((bx+52,by-45),(bx+52,min(910,by+145)),red,"WEIGHT")
        draw.line((bx-75,by+170,bx+75,by+170),fill=white,width=4)
    elif kind == "air_resistance":
        draw.ellipse((x-32,y-32,x+32,y+32),fill=yellow,outline=white,width=4)
        arrow((x+60,y-95),(x+60,y-28),cyan,"DRAG")
        arrow((x-60,y+95),(x-60,y+28),red,"WEIGHT")
    elif kind == "projectile":
        points=[(x-170+int(340*t/40),y+150-int(260*4*(t/40)*(1-t/40))) for t in range(41)]
        draw.line(points,fill=yellow,width=5)
        px,py=points[int(40*phase)]
        draw.ellipse((px-17,py-17,px+17,py+17),fill=white,outline=red,width=3)
        arrow((px,py),(min(690,px+95),max(180,py-45)),cyan,"VELOCITY")
    elif kind == "orbit":
        draw.ellipse((x-125,y-125,x+125,y+125),outline=cyan,width=4)
        draw.ellipse((x-48,y-48,x+48,y+48),fill=(91,151,218,255),outline=white,width=4)
        a=phase*math.tau
        sx=x+int(125*math.cos(a)); sy=y+int(125*math.sin(a))
        draw.ellipse((sx-18,sy-18,sx+18,sy+18),fill=yellow,outline=white,width=3)
        arrow((sx,sy),(sx-int(65*math.cos(a)),sy-int(65*math.sin(a))),red,"INWARD")
    elif kind == "wave":
        pts=[(x-180+i*9,y+int(78*math.sin((i/40)*math.tau*2-phase*math.tau))) for i in range(41)]
        draw.line(pts,fill=cyan,width=7)
        draw.line((x-180,y,x+180,y),fill=white,width=2)
        draw.line((x-95,y-105,x-95,y+105),fill=yellow,width=3)
        draw.text((x-175,y+120),"AMPLITUDE",font=font(16,True),fill=yellow)
    elif kind == "refraction":
        draw.line((x-180,y,x+180,y),fill=white,width=5)
        draw.text((x-170,y-42),"AIR",font=font(16,True),fill=white)
        draw.text((x-170,y+18),"GLASS",font=font(16,True),fill=white)
        draw.line((x-105,y-150,x,y),fill=yellow,width=8)
        draw.line((x,y,x+80,y+150),fill=cyan,width=8)
        draw.line((x,y-165,x,y+165),fill=(255,255,255,110),width=2)
    elif kind == "circuit":
        draw.line((x-115,y-105,x+115,y-105,x+115,y+105,x-115,y+105,x-115,y-105),fill=cyan,width=7)
        draw.rectangle((x-140,y-38,x-105,y+38),fill=red,outline=white,width=3)
        draw.ellipse((x+75,y-30,x+135,y+30),outline=yellow,width=5)
        for i in range(5):
            px=x-85+int(((phase+i*.2)%1)*170)
            draw.ellipse((px-7,y-112,px+7,y-98),fill=yellow)
    elif kind == "magnetism":
        draw.rounded_rectangle((x-52,y-65,x+52,y+65),12,fill=red,outline=white,width=4)
        draw.text((x-31,y-42),"N",font=font(26,True),fill=white)
        draw.text((x-31,y+5),"S",font=font(26,True),fill=white)
        for r in (90,140):
            draw.arc((x-r,y-r,x+r,y+r),185,355,fill=cyan,width=4)
            draw.arc((x-r,y-r,x+r,y+r),5,175,fill=cyan,width=4)
    elif kind == "collision":
        gap=int(115*(1-smooth(phase)))
        for cx,col in ((x-gap,cyan),(x+gap,red)):
            draw.ellipse((cx-28,y-28,cx+28,y+28),fill=col,outline=white,width=3)
        if phase>.45:
            arrow((x+75,y+65),(x+160,y+65),yellow,"TRANSFER")
    elif kind == "inertia":
        bx=x-100+int(200*smooth(phase))
        draw.rectangle((x-175,y+30,x+175,y+75),fill=(128,92,60,255),outline=white,width=3)
        draw.ellipse((bx-27,y-27,bx+27,y+27),fill=yellow,outline=white,width=3)
        arrow((x+80,y-65),(x+165,y-65),cyan,"MOTION")
    elif kind == "pressure":
        draw.rounded_rectangle((x-125,y-125,x+125,y+125),20,outline=white,width=5)
        for i in range(9):
            px=x-85+(i%3)*85; py=y-85+(i//3)*85
            draw.ellipse((px-8,py-8,px+8,py+8),fill=cyan)
        for dx,dy in ((-1,0),(1,0),(0,-1),(0,1)):
            arrow((x+dx*80,y+dy*80),(x+dx*125,y+dy*125),yellow,"")
    elif kind == "buoyancy":
        draw.rectangle((x-180,y,x+180,y+180),fill=(40,150,205,95),outline=cyan,width=3)
        draw.rounded_rectangle((x-45,y-70,x+45,y+70),15,fill=yellow,outline=white,width=4)
        arrow((x+75,y+75),(x+75,y-60),cyan,"UPTHRUST")
    elif kind == "energy":
        draw.ellipse((x-50,y-50,x+50,y+50),fill=yellow,outline=white,width=4)
        for i in range(8):
            a=phase*math.tau+i*math.tau/8
            ex=x+int(100*math.cos(a)); ey=y+int(100*math.sin(a))
            draw.line((x+int(55*math.cos(a)),y+int(55*math.sin(a)),ex,ey),fill=red,width=5)



def should_draw_physics_overlay(scene):
    """Keep symbolic physics overlays for teaching beats, not every decorative scene."""
    purpose = str(scene.get("story_purpose", "")).lower()
    return purpose in {"experiment", "reveal", "payoff"}


def render_scene_frame(scene, phase, scene_index, total_scenes, title, seed=0):
    # Normalize legacy and new agent scenes through the same deterministic plan.
    from studio.storyboard import normalize_scene
    scene = normalize_scene(scene, scene_index)
    kind = scene_kind(scene)
    top, bottom, accent = PALETTES[kind]
    im = background(kind, phase, seed + scene_index * 17)
    d = ImageDraw.Draw(im, "RGBA")
    draw_world_details(d, kind, phase, seed + scene_index)
    camera = scene["camera"]
    move = camera["move"]
    shot = camera["shot"]
    zoom_base = {"wide":0.84,"medium":1.0,"close":1.18,"macro":1.34,"low_angle":1.08,"overhead":1.0,"over_shoulder":1.05}.get(shot,1.0)
    move_zoom = {"push_in":0.10,"pull_out":-0.08,"reveal":0.13,"orbit":0.05,"track":0.025,"follow":0.04,"pan":0.0,"crane":0.015,"tilt":0.0}.get(move,0.02)
    zoom = zoom_base + move_zoom*smooth(phase)
    travel = math.sin(phase*math.pi/2)
    pan = {"track":-85+170*travel,"push_in":-20+40*travel,"pull_out":25-50*travel,"pan":-130+260*travel,"orbit":90*math.sin(phase*math.tau),"crane":0,"tilt":0,"reveal":-100+200*travel,"follow":-95+190*travel}.get(move,0)
    if shot == "overhead":
        d.ellipse((120,260,600,790),outline=(*accent,160),width=5)
        d.line((360,200,360,850),fill=(*accent,90),width=3)
    floor = 920 + int(math.sin(phase*math.tau*1.3)*5)
    # Physics demonstration is staged at the centre of the set; the hero physically interacts with it.
    physics_x, physics_y = 500, 575
    if shot in ("close","macro"):
        physics_x, physics_y = 500, 530
    if should_draw_physics_overlay(scene):
        draw_physics_action(d, scene["physics_visual"], phase, physics_x, physics_y, accent)
    # Props have authored world coordinates and motion; the demonstration changes over the beat.
    for i, item in enumerate(scene["props"]):
        px = int(item["x"]*W + 24*math.sin(phase*math.tau+i))
        py = int(item["y"]*H + 18*math.sin(phase*math.tau*1.4+i))
        prop_kind = item["kind"]
        if prop_kind in ("gravity","air_resistance","projectile","orbit","wave","refraction","circuit","magnetism","collision","inertia","pressure","buoyancy","energy"):
            prop_kind = {"air_resistance":"ball","projectile":"ball","wave":"object","refraction":"object","circuit":"electric","magnetism":"magnetism","inertia":"ball","pressure":"object","buoyancy":"ball","energy":"object"}.get(prop_kind, prop_kind)
        if item["motion"] in ("fall","drop"):
            py += int(150*smooth(phase))
        elif item["motion"] in ("launch","rise"):
            py -= int(175*smooth(phase))
        elif item["motion"] in ("push","roll","travel"):
            px += int(145*smooth(phase))
        elif item["motion"] in ("bounce",):
            py -= int(110*abs(math.sin(phase*math.pi*2)))
        prop(d, prop_kind, px, py, phase, accent)
    # Cast continuity is explicit: the same role keeps its colour and screen side throughout the episode.
    for actor in scene["actors"]:
        x = int(actor["x"]*W + pan*(0.5 if actor["x"] < .5 else 0.72))
        action = actor["action"]
        action = {"throw":"push", "catch":"point", "brace":"push", "pull":"push",
                  "demonstrate":"point"}.get(action, action)
        if action == "react": action = "point" if actor["emotion"] in ("surprised","worried","afraid") else "think"
        character(d, x, floor, phase, action, tuple(actor["color"]), actor["scale"], actor["emotion"])
    # Story atmosphere: particles, practical set activity, and action accents—not arbitrary wiggle.
    if kind == "ocean":
        for i in range(8):
            x=(i*107+int(phase*220))%760
            y=815+(i%3)*26
            d.arc((x,y,x+65,y+18),180,350,fill=(185,245,244,150),width=3)
    if kind == "space":
        for i in range(12):
            a=phase*math.tau+i*.52
            x=360+int(250*math.cos(a)); y=500+int(250*math.sin(a))
            d.ellipse((x-3,y-3,x+3,y+3),fill=(255,225,153,220))
    if phase > .68 and scene["story_purpose"] in ("reveal","payoff","the reveal","the payoff"):
        for i in range(10):
            a=i*math.tau/10+phase
            x=physics_x+int(95*math.cos(a)); y=physics_y+int(95*math.sin(a))
            d.ellipse((x-5,y-5,x+5,y+5),fill=(255,225,135,235))
    # Camera composition changes scale and position, then holds a living drift rather than a frozen frame.
    d.rounded_rectangle((26,30,W-26,94),16,fill=(8,13,22,145))
    d.text((48,49),"THE PHYSICS FILES",font=font(20,True),fill=WHITE)
    d.text((W-110,50),f"{scene_index+1:02d}/{total_scenes:02d}",font=font(17,True),fill=accent)
    draw_caption(d, scene.get("caption") or title, scene_index, total_scenes, phase)
    if abs(zoom-1.0)>0.001 or abs(pan)>1:
        nw,nh=max(1,int(W*zoom)),max(1,int(H*zoom))
        scaled=im.resize((nw,nh),Image.Resampling.LANCZOS)
        if zoom >= 1.0:
            left=max(0,min(nw-W,(nw-W)//2+int(pan*zoom*.35)))
            topcrop=max(0,min(nh-H,(nh-H)//2+int(math.sin(phase*math.pi)*18)))
            im=scaled.crop((left,topcrop,left+W,topcrop+H))
        else:
            canvas=Image.new("RGB",(W,H),top)
            px=(W-nw)//2+int(pan*.25)
            py=(H-nh)//2
            canvas.paste(scaled,(px,py))
            im=canvas
    return im

def render_story_frames(script, folder, seconds, fps):
    os.makedirs(folder, exist_ok=True)
    plan = compile_storyboard(script, seconds, fps)
    scenes = plan["scenes"]
    total_frames = plan["total_frames"]
    previous = None
    dissolve_frames = max(2, int(fps * 0.22))
    for idx, scene in enumerate(scenes):
        start, end = scene["start_frame"], scene["end_frame"]
        for frame in range(start, end):
            phase = (frame-start) / max(1, end-start-1)
            im = render_scene_frame(scene, phase, idx, len(scenes), plan["title"], seed=idx*37)
            # A short moving dissolve preserves spatial continuity between story beats.
            if previous is not None and frame-start < dissolve_frames:
                alpha = (frame-start+1) / (dissolve_frames+1)
                im = Image.blend(previous, im, alpha)
            im.save(os.path.join(folder, f"{frame:06d}.jpg"), quality=91, optimize=True)
            previous = im
    # Keep a human-reviewable plan and storyboard contact sheet beside the MP4 artifact.
    output_dir = os.path.dirname(folder) or folder
    with open(os.path.join(output_dir, "storyboard.json"), "w", encoding="utf-8") as handle:
        json.dump(plan, handle, indent=2)
    thumbs = []
    for scene in scenes:
        sample = min(total_frames-1, scene["start_frame"] + max(0, (scene["end_frame"]-scene["start_frame"])//2))
        path = os.path.join(folder, f"{sample:06d}.jpg")
        with Image.open(path) as frame_image:
            thumb = frame_image.convert("RGB")
            thumb.thumbnail((216, 384), Image.Resampling.LANCZOS)
            thumbs.append(thumb.copy())
    columns = 3
    rows = max(1, math.ceil(len(thumbs)/columns))
    sheet = Image.new("RGB", (columns*216, rows*384), (18, 24, 34))
    for i, thumb in enumerate(thumbs):
        sheet.paste(thumb, ((i%columns)*216, (i//columns)*384))
    sheet.save(os.path.join(output_dir, "contact-sheet.jpg"), quality=90, optimize=True)
