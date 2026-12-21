import os,json,uuid,traceback
from studio.config import OUTPUT_DIR,PUBLISH
from studio.store import start,finish,message
from studio.agents import episode
from studio.render import render
from studio.qa import check
from studio.dedupe import claim_episode,mark_published,used_topics,assert_episode_unique
def main():
 task="physics-"+uuid.uuid4().hex[:10]; os.makedirs(OUTPUT_DIR,exist_ok=True); start(task,"daily topic")
 try:
  # Screen duplicate topics before expensive animation; retry with an explicit exclusion list.
  excluded=used_topics()
  for attempt in range(1,5):
   ep=episode(task,exclude_topics=excluded)
   try:
    assert_episode_unique(ep["script"])
    break
   except RuntimeError as exc:
    topic=str(ep.get("script",{}).get("topic","unknown"))
    print(f"Duplicate topic attempt {attempt}/4: {topic}. Asking researcher for a different topic.")
    excluded.append(topic)
    if attempt == 4:
     raise RuntimeError("Could not generate a new topic after four attempts. "+str(exc)) from exc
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
