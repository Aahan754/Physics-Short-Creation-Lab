import os, math, subprocess, asyncio, textwrap
from PIL import Image, ImageDraw, ImageFont
from studio.config import VIDEO_SECONDS, FPS, OUTPUT_DIR

W, H = 720, 1280
INK = (20, 20, 20)
PAPER = (255, 255, 255)

def ft(size, bold=False):
    paths = [
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
        '/System/Library/Fonts/Supplemental/Arial.ttf'
    ]
    for path in paths:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

def line(draw, points, width=8):
    draw.line(points, fill=INK, width=width, joint='curve')

def arrow(draw, start, end, width=6):
    line(draw, [start, end], width)
    angle = math.atan2(end[1]-start[1], end[0]-start[0])
    size = 22
    left = (end[0]-size*math.cos(angle-0.55), end[1]-size*math.sin(angle-0.55))
    right = (end[0]-size*math.cos(angle+0.55), end[1]-size*math.sin(angle+0.55))
    draw.polygon([end, left, right], fill=INK)

def draw_stickman(draw, cx, ground, phase, pose='walk', emotion='neutral', scale=1.0):
    s = scale
    head_r = int(57*s)
    head_y = ground - int(390*s)
    hip_y = ground - int(185*s)
    neck_y = head_y + head_r
    # Head and simple expressive face.
    draw.ellipse((cx-head_r, head_y-head_r, cx+head_r, head_y+head_r),
                 outline=INK, width=max(4, int(7*s)))
    eye_y = head_y - int(5*s)
    draw.ellipse((cx-int(19*s), eye_y-int(5*s), cx-int(8*s), eye_y+int(8*s)), fill=INK)
    draw.ellipse((cx+int(9*s), eye_y-int(5*s), cx+int(20*s), eye_y+int(8*s)), fill=INK)
    if emotion == 'happy':
        draw.arc((cx-int(20*s), head_y+int(5*s), cx+int(22*s), head_y+int(34*s)), 5, 175, fill=INK, width=max(3,int(4*s)))
    elif emotion == 'surprised':
        draw.ellipse((cx-int(8*s), head_y+int(17*s), cx+int(8*s), head_y+int(36*s)), outline=INK, width=3)
    else:
        line(draw, [(cx-int(16*s), head_y+int(27*s)), (cx+int(16*s), head_y+int(30*s))], max(3,int(4*s)))
    line(draw, [(cx, neck_y), (cx, hip_y)], max(5,int(8*s)))
    shoulder = (cx, neck_y+int(15*s))
    if pose == 'point':
        arm1=[shoulder,(cx-int(48*s), shoulder[1]+int(45*s)),(cx-int(80*s), shoulder[1]+int(12*s))]
        arm2=[shoulder,(cx+int(55*s), shoulder[1]+int(20*s)),(cx+int(112*s), shoulder[1]-int(8*s))]
    elif pose == 'think':
        arm1=[shoulder,(cx-int(55*s), shoulder[1]+int(70*s)),(cx-int(30*s), shoulder[1]+int(105*s))]
        arm2=[shoulder,(cx+int(48*s), shoulder[1]-int(18*s)),(cx+int(34*s), head_y+int(55*s))]
    elif pose == 'fall':
        arm1=[shoulder,(cx-int(65*s), shoulder[1]-int(5*s)),(cx-int(100*s), shoulder[1]-int(38*s))]
        arm2=[shoulder,(cx+int(70*s), shoulder[1]+int(5*s)),(cx+int(110*s), shoulder[1]-int(30*s))]
    elif pose == 'push':
        arm1=[shoulder,(cx+int(55*s), shoulder[1]+int(45*s)),(cx+int(112*s), shoulder[1]+int(45*s))]
        arm2=[shoulder,(cx+int(58*s), shoulder[1]+int(65*s)),(cx+int(112*s), shoulder[1]+int(65*s))]
    else:
        swing = math.sin(phase*2*math.pi)
        arm1=[shoulder,(cx-int(52*s), shoulder[1]+int((45+22*swing)*s)),(cx-int(65*s), shoulder[1]+int((95+28*swing)*s))]
        arm2=[shoulder,(cx+int(52*s), shoulder[1]+int((45-22*swing)*s)),(cx+int(65*s), shoulder[1]+int((95-28*swing)*s))]
    line(draw, arm1, max(4,int(7*s)))
    line(draw, arm2, max(4,int(7*s)))
    if pose == 'jump':
        legs=[(cx,hip_y),(cx-int(55*s),ground-int(95*s)),(cx-int(88*s),ground-int(125*s))]
        legs2=[(cx,hip_y),(cx+int(45*s),ground-int(135*s)),(cx+int(80*s),ground-int(95*s))]
    elif pose == 'fall':
        legs=[(cx,hip_y),(cx-int(55*s),ground-int(80*s)),(cx-int(95*s),ground-int(75*s))]
        legs2=[(cx,hip_y),(cx+int(45*s),ground-int(145*s)),(cx+int(80*s),ground-int(155*s))]
    else:
        swing = math.sin(phase*2*math.pi)
        legs=[(cx,hip_y),(cx-int((35+35*swing)*s),ground-int(75*s)),(cx-int((55+35*swing)*s),ground)]
        legs2=[(cx,hip_y),(cx+int((35-35*swing)*s),ground-int(75*s)),(cx+int((55-35*swing)*s),ground)]
    line(draw, legs, max(4,int(8*s)))
    line(draw, legs2, max(4,int(8*s)))
    # Small oval feet echo the reference drawing.
    for foot_x in (legs[-1][0], legs2[-1][0]):
        draw.ellipse((foot_x-int(13*s), ground-int(4*s), foot_x+int(13*s), ground+int(4*s)), outline=INK, width=max(2,int(3*s)))

def draw_physics_visual(draw, visual, frame_phase):
    v = visual.lower()
    if any(word in v for word in ('gravity','fall','drop','weight')):
        arrow(draw, (560, 450), (560, 610), 7)
        draw.text((575, 500), 'g', font=ft(25, True), fill=INK)
        draw.ellipse((510, 390, 550, 430), outline=INK, width=5)
    elif any(word in v for word in ('force','push','pull','newton')):
        arrow(draw, (485, 570), (625, 570), 7)
        draw.text((520, 525), 'FORCE', font=ft(18, True), fill=INK)
    elif any(word in v for word in ('bounce','collision','momentum')):
        x = 520 + int(35*math.sin(frame_phase*2*math.pi))
        draw.ellipse((x-30, 650, x+30, 710), outline=INK, width=6)
        arrow(draw, (x, 640), (x+55, 570), 5)
        line(draw, [(x-55, 720), (x+55, 720)], 3)
    elif any(word in v for word in ('speed','velocity','motion','moving','accelerat')):
        for offset in (0, 28, 56):
            line(draw, [(495, 610+offset), (555, 610+offset)], 4)
        arrow(draw, (500, 590), (635, 590), 6)
    elif any(word in v for word in ('orbit','planet','solar')):
        draw.ellipse((480, 490, 650, 660), outline=INK, width=3)
        draw.ellipse((545, 555, 585, 595), fill=INK)
        px = 565 + int(85*math.cos(frame_phase*2*math.pi))
        py = 575 + int(85*math.sin(frame_phase*2*math.pi))
        draw.ellipse((px-10, py-10, px+10, py+10), fill=INK)

def render_frames(script, folder):
    os.makedirs(folder, exist_ok=True)
    scenes = script.get('scenes') or [{'visual':'A stickman explores physics','caption':'PHYSICS IS WEIRD'}]
    total = max(1, VIDEO_SECONDS*FPS)
    scene_span = total / len(scenes)
    for frame in range(total):
        t = frame / FPS
        idx = min(len(scenes)-1, int(frame / scene_span))
        local = (frame - idx*scene_span) / max(1, scene_span)
        scene = scenes[idx]
        visual = str(scene.get('visual', ''))
        caption = str(scene.get('caption') or script.get('title','A LITTLE PHYSICS'))
        lower = (caption + ' ' + visual).lower()
        pose = 'point' if any(w in lower for w in ('force','push','pull','direction')) else 'think' if any(w in lower for w in ('think','idea','why','energy')) else 'jump' if any(w in lower for w in ('jump','bounce')) else 'fall' if any(w in lower for w in ('fall','drop','crash')) else 'walk'
        emotion = 'surprised' if any(w in lower for w in ('surpris','wow','crash','impact')) else 'happy' if any(w in lower for w in ('fun','amazing','happy','great')) else 'neutral'
        bob = int(7*math.sin(t*4))
        im = Image.new('RGB', (W,H), PAPER)
        d = ImageDraw.Draw(im)
        d.text((42,42), 'PHYSICS, SIMPLIFIED', font=ft(22, True), fill=INK)
        d.line((42,86,W-42,86), fill=INK, width=2)
        wrapped = textwrap.wrap(caption.upper(), width=22)[:3]
        d.multiline_text((48,125), '\\n'.join(wrapped), font=ft(39, True), fill=INK, spacing=9, align='left')
        # A clean ground line and a single recurring character keep scenes visually consistent.
        ground = 1000 + (bob if pose == 'jump' else 0)
        d.line((115, ground+8, 605, ground+8), fill=INK, width=3)
        draw_stickman(d, 340, ground, local, pose, emotion, 1.0)
        draw_physics_visual(d, visual, local)
        detail = textwrap.wrap(visual, width=43)[:3]
        if detail:
            d.multiline_text((48,1080), '\\n'.join(detail), font=ft(21), fill=INK, spacing=8)
        # Subtle hand-drawn motion marks, only when a scene calls for movement.
        if pose in ('jump','fall'):
            d.arc((265, 850, 415, 965), 195, 330, fill=INK, width=3)
        im.save(os.path.join(folder, f'{frame:06d}.jpg'), quality=90)

async def voice(text, path):
    try:
        import edge_tts
        await edge_tts.Communicate(text, 'en-US-GuyNeural', rate='+5%').save(path)
        return True
    except Exception as exc:
        print('Voice unavailable:', exc)
        return False

def render(script):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    folder = os.path.join(OUTPUT_DIR, 'frames')
    render_frames(script, folder)
    audio = os.path.join(OUTPUT_DIR, 'voice.mp3')
    has_audio = asyncio.run(voice(script.get('narration',''), audio)) if script.get('narration') else False
    out = os.path.join(OUTPUT_DIR, 'physics-short.mp4')
    cmd = ['ffmpeg','-y','-framerate',str(FPS),'-i',folder+'/%06d.jpg']
    if has_audio:
        cmd += ['-i', audio]
    cmd += ['-vf','scale=1080:1920:flags=lanczos,format=yuv420p','-c:v','libx264','-preset','veryfast','-crf','23']
    if has_audio:
        cmd += ['-map','0:v:0','-map','1:a:0','-c:a','aac','-shortest']
    else:
        cmd += ['-an']
    cmd += ['-movflags','+faststart',out]
    subprocess.run(cmd, check=True)
    return out, has_audio
