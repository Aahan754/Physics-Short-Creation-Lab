import sqlite3,time,json
from studio.config import DATABASE_PATH
def db():
 c=sqlite3.connect(DATABASE_PATH)
 c.execute('CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY, task_id TEXT, sender TEXT, recipient TEXT, kind TEXT, payload TEXT, created_at REAL)')
 c.execute('CREATE TABLE IF NOT EXISTS runs(task_id TEXT PRIMARY KEY, topic TEXT, status TEXT, created_at REAL, updated_at REAL)')
 c.commit(); return c
def message(task,sender,recipient,kind,payload):
 c=db(); c.execute('INSERT INTO messages(task_id,sender,recipient,kind,payload,created_at) VALUES(?,?,?,?,?,?)',(task,sender,recipient,kind,json.dumps(payload),time.time())); c.commit(); c.close()
def start(task,topic):
 c=db(); n=time.time(); c.execute('INSERT OR REPLACE INTO runs VALUES(?,?,?,?,?)',(task,topic,'running',n,n)); c.commit(); c.close()
def finish(task,status):
 c=db(); c.execute('UPDATE runs SET status=?,updated_at=? WHERE task_id=?',(status,time.time(),task)); c.commit(); c.close()
