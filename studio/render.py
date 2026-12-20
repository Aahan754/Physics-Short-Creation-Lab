import os,math,subprocess,asyncio
from PIL import Image,ImageDraw,ImageFont
from studio.config import VIDEO_SECONDS,FPS,OUTPUT_DIR
W,H=720,1280
def ft(n,b=False):
 paths=['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if b else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf','/System/Library/Fonts/Supplemental/Arial.ttf']
 for p in paths:
  if os.path.exists(p): return ImageFont.truetype(p,n)
 return ImageFont.load_default()
def render_frames(script,folder):
 os.makedirs(folder,exist_ok=True); scenes=script.get('scenes') or [{'visual':'A stickman explores physics','caption':'PHYSICS IS WEIRD'}]
 for f in range(VIDEO_SECONDS*FPS):
  t=f/FPS; idx=min(len(scenes)-1,int(t/(VIDEO_SECONDS/len(scenes)))); sc=scenes[idx]
  im=Image.new('RGB',(W,H),(12,18,35)); d=ImageDraw.Draw(im)
  for k in range(45):
   x=(k*137+f*2)%W; y=(k*251)%H; d.ellipse((x,y,x+2,y+2),fill=(70,88,120))
  d.text((40,50),'PHYSICS / EXPLAINED',font=ft(24,True),fill=(120,205,255))
  d.rounded_rectangle((35,125,W-35,350),radius=24,fill=(25,37,62),outline=(62,95,140),width=2)
  cap=str(sc.get('caption') or script.get('title','')).upper()
  d.multiline_text((58,165),'\n'.join([cap[i:i+25] for i in range(0,min(len(cap),75),25)]),font=ft(34,True),fill='white',spacing=12)
  cx=int(W/2+65*math.sin(t*1.5)); cy=690+int(12*math.sin(t*4)); r=45
  d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=(245,245,245),outline='black',width=6)
  d.ellipse((cx-15,cy-8,cx-7,cy),fill='black'); d.ellipse((cx+7,cy-8,cx+15,cy),fill='black')
  d.line((cx,cy+r,cx,cy+220),fill='white',width=12)
  d.line((cx,cy+120,cx-100,cy+160),fill='white',width=10); d.line((cx,cy+120,cx+100,cy+150),fill='white',width=10)
  d.line((cx,cy+220,cx-75,cy+340),fill='white',width=10); d.line((cx,cy+220,cx+75,cy+340),fill='white',width=10)
  vis=str(sc.get('visual','')); d.multiline_text((45,1090),vis[:100],font=ft(23),fill=(210,220,235))
  im.save(os.path.join(folder,f'{f:06d}.jpg'),quality=86)
async def voice(text,path):
 try:
  import edge_tts
  await edge_tts.Communicate(text,'en-US-GuyNeural',rate='+5%').save(path); return True
 except Exception as e: print('Voice unavailable:',e); return False
def render(script):
 os.makedirs(OUTPUT_DIR,exist_ok=True); folder=os.path.join(OUTPUT_DIR,'frames'); render_frames(script,folder)
 audio=os.path.join(OUTPUT_DIR,'voice.mp3'); has=asyncio.run(voice(script.get('narration',''),audio)) if script.get('narration') else False
 out=os.path.join(OUTPUT_DIR,'physics-short.mp4')
 cmd=['ffmpeg','-y','-framerate',str(FPS),'-i',folder+'/%06d.jpg']
 if has: cmd+=['-i',audio]
 cmd+=['-vf','scale=1080:1920:flags=lanczos,format=yuv420p','-c:v','libx264','-preset','veryfast','-crf','23']
 if has: cmd+=['-map','0:v:0','-map','1:a:0','-c:a','aac','-shortest']
 else: cmd+=['-an']
 cmd+=['-movflags','+faststart',out]; subprocess.run(cmd,check=True); return out,has
