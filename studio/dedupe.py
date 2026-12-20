"""Persistent title/narration fingerprints."""
import hashlib,re
from studio.store import db
def fingerprint(script):
 s=(str(script.get("title",""))+" "+str(script.get("narration",""))).lower()
 s=re.sub(r"[^a-z0-9]+"," ",s).strip()
 return hashlib.sha256(s.encode()).hexdigest()
def claim_episode(task_id,script):
 fp=fingerprint(script); c=db()
 try:
  c.execute("CREATE TABLE IF NOT EXISTS episodes(fingerprint TEXT PRIMARY KEY,task_id TEXT NOT NULL,title TEXT,status TEXT NOT NULL,created_at REAL NOT NULL)")
  c.execute("INSERT INTO episodes VALUES(?,?,?,?,strftime('%s','now'))",(fp,task_id,str(script.get("title",""))[:200],"qa_passed")); c.commit()
 except Exception as e:
  c.rollback()
  if "UNIQUE constraint failed" in str(e): raise RuntimeError("Duplicate episode blocked: title/narration fingerprint already exists.")
  raise
 finally: c.close()
 return fp
def mark_published(fp,video_id):
 c=db()
 try: c.execute("UPDATE episodes SET status=? WHERE fingerprint=?",("published:"+str(video_id),fp)); c.commit()
 finally: c.close()
