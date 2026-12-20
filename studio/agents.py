import json,re
from studio.providers import generate
from studio.store import message
def as_json(s):
 s=re.sub(r'^```(?:json)?\s*|\s*```$','',s.strip(),flags=re.I); a=s.find('{'); b=s.rfind('}')
 if a<0 or b<a: raise ValueError('Expected JSON')
 return json.loads(s[a:b+1])
def agent(task,name,system,prompt,exclude=None):
 raw,provider=generate(system,prompt,exclude); message(task,name,'producer','agent_output',{'provider':provider,'text':raw[:10000]}); return as_json(raw),provider
def episode(task):
 research,p1=agent(task,'researcher','Return JSON only: topic, established_facts (array), assumptions (array), source_urls (array), uncertainties (array). Never invent URLs.','Choose one visually compelling physics concept for a 40-second educational Short. Give 3-5 conservative facts, assumptions and authoritative URLs you are confident exist. If uncertain, say so.')
 script,p2=agent(task,'writer','Return JSON only: title, narration, scenes, description. Narration 85-105 words. scenes array of 4-6 objects with visual, caption, seconds. Use only supplied facts.','Research brief: '+json.dumps(research)+'\nWrite an engaging original stickman explainer script.')
 critic,p3=agent(task,'fact_checker','Return JSON only: approved (boolean), issues (array), corrected_narration (string). Reject unsupported claims and misleading simplifications.','Research: '+json.dumps(research)+'\nDraft: '+json.dumps(script)+'\nCheck every claim strictly against the research brief. Do not add facts.',exclude=[p2])
 if not critic.get('approved'): raise RuntimeError('Fact-check rejected: '+json.dumps(critic.get('issues',[])))
 if critic.get('corrected_narration'): script['narration']=critic['corrected_narration']
 return {'research':research,'script':script,'critique':critic,'providers':{'researcher':p1,'writer':p2,'critic':p3}}
