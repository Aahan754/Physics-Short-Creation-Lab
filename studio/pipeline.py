import os,json,uuid,traceback
from studio.config import OUTPUT_DIR,PUBLISH
from studio.store import start,finish,message
from studio.agents import episode
from studio.render import render
from studio.qa import check
from studio.dedupe import claim_episode,mark_published
def main():
 task="physics-"+uuid.uuid4().hex[:10]; os.makedirs(OUTPUT_DIR,exist_ok=True); start(task,"daily topic")
 try:
  ep=episode(task)
  with open(os.path.join(OUTPUT_DIR,"episode.json"),"w") as f: json.dump(ep,f,indent=2)
  video,has=render(ep["script"]); qa=check(video,has)
  with open(os.path.join(OUTPUT_DIR,"qa.json"),"w") as f: json.dump(qa,f,indent=2)
  fp=claim_episode(task,ep["script"])
  if PUBLISH:
   if not qa["passed"] or not has or len(ep.get("verified_sources",[]))<2 or not ep.get("critique",{}).get("approved"): raise RuntimeError("Publishing gate failed")
   from studio.youtube import upload
   vid=upload(video,ep["script"]); mark_published(fp,vid)
   message(task,"publisher","producer","uploaded",{"video_id":vid,"fingerprint":fp}); print("Uploaded:",vid)
  else: print("PUBLISH_TO_YOUTUBE=false: rendered file is for review.")
  finish(task,"completed")
 except Exception as e:
  finish(task,"failed"); message(task,"pipeline","producer","failure",{"error":str(e),"trace":traceback.format_exc()[-3000:]}); raise
if __name__=="__main__": main()
