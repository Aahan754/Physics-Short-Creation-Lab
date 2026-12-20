import json
from studio.providers import generate
from studio.store import message
from studio.source_verify import retrieve_sources

def as_json(raw):
 s=raw.strip()
 if s.startswith("```"): s=s.split("\n",1)[-1]
 if s.endswith("```"): s=s[:-3]
 a=s.find("{"); b=s.rfind("}")
 if a<0 or b<a: raise ValueError("Expected JSON")
 return json.loads(s[a:b+1])

def agent(task,name,system,prompt,exclude=None):
 raw,provider=generate(system,prompt,exclude)
 message(task,name,"shared_queue","agent_output",{"provider":provider,"text":raw[:10000]})
 return as_json(raw),provider

def episode(task):
 research,p1=agent(task,"researcher",
  "Return JSON only: topic, established_facts (array), assumptions (array), source_urls (array), uncertainties (array). Use HTTPS URLs from NASA, OpenStax, HyperPhysics, NIST, CERN, APS, AIP, Britannica or reputable university domains. Never invent URLs.",
  "Choose one compelling established physics concept for a 40-second educational Short. Give 3-5 precise facts, assumptions, uncertainties and 3-5 authoritative source URLs directly discussing the concept.")
 retrieved=retrieve_sources(research.get("source_urls",[]))
 message(task,"source_verifier","fact_checker","retrieved_evidence",{"sources":[{"url":s["url"],"domain":s["domain"]} for s in retrieved["sources"]]})
 evidence=json.dumps(retrieved["sources"])
 script,p2=agent(task,"writer",
  "Return JSON only: title, narration, scenes, description. Narration 85-105 words. scenes array of 4-6 objects with visual, caption, seconds. Use only supplied facts.",
  "Research brief: "+json.dumps(research)+" Write an engaging original stickman physics explainer. Avoid claims not supported by the brief.")
 critic,p3=agent(task,"fact_checker",
  "Return JSON only: approved (boolean), issues (array), corrected_narration (string), evidence_urls (array). Reject every claim not directly supported by retrieved excerpts. Require at least two source URLs in evidence_urls. Never approve based on plausibility alone.",
  "Research: "+json.dumps(research)+" Retrieved source text: "+evidence+" Draft: "+json.dumps(script)+" Check every factual claim against the actual excerpts and cite supporting URLs.")
 if not critic.get("approved"): raise RuntimeError("Fact-check rejected: "+json.dumps(critic.get("issues",[])))
 valid={s["url"] for s in retrieved["sources"]}
 if len(set(critic.get("evidence_urls") or []) & valid)<2: raise RuntimeError("Science gate failed: reviewer did not cite two retrieved sources.")
 if critic.get("corrected_narration"): script["narration"]=critic["corrected_narration"]
 script["topic"]=research.get("topic","")
 return {"research":research,"verified_sources":retrieved["sources"],"script":script,"critique":critic,"providers":{"researcher":p1,"writer":p2,"critic":p3}}
