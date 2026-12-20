"""Durable title/narration fingerprints stored in a tracked JSON ledger."""
import hashlib,json,os,re,tempfile
from pathlib import Path
LEDGER=Path(__file__).resolve().parent/"episode_ledger.json"
def fingerprint(script):
 s=(str(script.get("topic",""))+" "+str(script.get("title",""))+" "+str(script.get("narration",""))).lower()
 s=re.sub(r"[^a-z0-9]+"," ",s).strip()
 return hashlib.sha256(s.encode("utf-8")).hexdigest()
def _read():
 if not LEDGER.exists(): return {"schema_version":1,"episodes":[]}
 with LEDGER.open(encoding="utf-8") as f: data=json.load(f)
 if not isinstance(data.get("episodes"),list): raise RuntimeError("Episode ledger is malformed; refusing production.")
 return data
def _write(data):
 LEDGER.parent.mkdir(parents=True,exist_ok=True)
 fd,tmp=tempfile.mkstemp(prefix="episode-ledger-",dir=str(LEDGER.parent))
 try:
  with os.fdopen(fd,"w",encoding="utf-8") as f:
   json.dump(data,f,indent=2)
   f.write("\n")
  os.replace(tmp,LEDGER)
 finally:
  if os.path.exists(tmp): os.unlink(tmp)
def claim_episode(task_id,script):
 fp=fingerprint(script); data=_read()
 if any(x.get("fingerprint")==fp for x in data["episodes"]):
  raise RuntimeError("Duplicate episode blocked: fingerprint already exists in the durable repository ledger.")
 data["episodes"].append({"fingerprint":fp,"task_id":task_id,"title":str(script.get("title",""))[:200],"status":"qa_passed"})
 _write(data); return fp
def mark_published(fp,video_id):
 data=_read()
 for item in data["episodes"]:
  if item.get("fingerprint")==fp:
   item["status"]="published:"+str(video_id)
   break
 _write(data)
