import json,os,subprocess
def check(path,voice):
 if not os.path.exists(path) or os.path.getsize(path)<10000: raise RuntimeError("Video missing or too small")
 raw=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration:stream=codec_type,width,height","-of","json",path],capture_output=True,text=True,check=True).stdout
 d=json.loads(raw); streams=d.get("streams",[]); duration=float(d.get("format",{}).get("duration",0))
 v=[x for x in streams if x.get("codec_type")=="video"]; a=[x for x in streams if x.get("codec_type")=="audio"]
 if not v or v[0].get("width")!=1080 or v[0].get("height")!=1920: raise RuntimeError("Expected 1080x1920 portrait video")
 if not 20<=duration<=60: raise RuntimeError("Invalid Short duration: "+str(duration))
 if not voice or not a: raise RuntimeError("Narration/audio missing; publishing blocked")
 if os.path.getsize(path)<100000: raise RuntimeError("Video file unexpectedly small")
 return {"passed":True,"duration_seconds":duration,"width":1080,"height":1920,"audio_present":True,"bytes":os.path.getsize(path)}
