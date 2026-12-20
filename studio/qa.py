import os,subprocess
def check(path,voice):
 if not os.path.exists(path) or os.path.getsize(path)<10000: raise RuntimeError('Video missing or too small')
 p=subprocess.run(['ffprobe','-v','error','-show_entries','stream=codec_type,width,height','-of','default=nw=1',path],capture_output=True,text=True,check=True).stdout
 if 'width=1080' not in p or 'height=1920' not in p or 'codec_type=video' not in p: raise RuntimeError('Invalid video format')
 if voice and 'codec_type=audio' not in p: raise RuntimeError('Narration audio missing')
 return {'passed':True,'probe':p}
