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

def retrieve_with_repair(task,research):
 """Retry broken source URLs with a fresh, topic-preserving researcher pass."""
 urls=list(research.get("source_urls",[]))
 failures=[]
 for attempt in range(3):
  try:
   retrieved=retrieve_sources(urls)
   research["source_urls"]=[s["url"] for s in retrieved["sources"]]
   return retrieved
  except RuntimeError as exc:
   failures.append(str(exc))
   if attempt == 2:
    raise RuntimeError("Source verification failed after two URL-repair attempts. "+str(failures[-1])) from exc
   repair,_=agent(task,"researcher_source_repair",
    "Return JSON only with source_urls (array). Find 3-5 exact, current HTTPS article URLs from NASA, OpenStax, NIST, CERN, APS, AIP, Britannica, LibreTexts, BCcampus Pressbooks, University of Zurich (uzh.ch), or reputable .edu university domains. Do not invent URLs. Each URL must be a direct article/chapter page, not a homepage, subject index, PDF, or search page. Avoid every failed URL exactly. Never repeat a failed URL. Prefer stable textbook/course pages with readable HTML. For quantum tunneling, use these known direct pages when relevant: https://openstax.org/books/university-physics-volume-3/pages/7-6-the-quantum-tunneling-of-particles-through-potential-barriers and https://www.physik.uzh.ch/en/Quantum25/Exhibition/Exhibition/tunneling.html. No summaries or unsupported claims.",
    "The physics topic is: "+str(research.get("topic",""))+
    ". Keep the topic unchanged. These URLs failed live retrieval: "+json.dumps(urls)+
    ". Retrieval errors: "+str(exc)+
    ". Return replacement URLs only.")
   replacements=repair.get("source_urls",[])
   clean_replacements=[u for u in replacements if isinstance(u,str) and u.startswith("https://")]
   # Try valid replacement strings first; source_verify still enforces the allowlist and live retrieval.
   urls=list(dict.fromkeys(clean_replacements+urls))[:8]
 raise RuntimeError("Source verification failed.")

def episode(task):
 research,p1=agent(task,"researcher",
  "Return JSON only: topic, established_facts (array), assumptions (array), source_urls (array), uncertainties (array). Use HTTPS direct article/chapter URLs from NASA, OpenStax, NIST, CERN, APS, AIP, Britannica, LibreTexts, BCcampus Pressbooks, University of Zurich (uzh.ch) or reputable .edu university domains. Prefer stable textbook/course pages that return readable HTML; do not use homepages, subject indexes, PDFs or search pages. Never invent URLs. For quantum tunneling, prefer https://openstax.org/books/university-physics-volume-3/pages/7-6-the-quantum-tunneling-of-particles-through-potential-barriers and https://www.physik.uzh.ch/en/Quantum25/Exhibition/Exhibition/tunneling.html.",
  "Choose one compelling established physics concept for a 40-second educational Short. Give 3-5 precise facts, assumptions, uncertainties and 3-5 authoritative source URLs directly discussing the concept.")
 retrieved=retrieve_with_repair(task,research)
 message(task,"source_verifier","fact_checker","retrieved_evidence",{"sources":[{"url":s["url"],"domain":s["domain"]} for s in retrieved["sources"]]})
 evidence=json.dumps(retrieved["sources"])
 script,p2=agent(task,"writer",
  "Return JSON only: title, narration, scenes, description. Narration 85-105 words. scenes array of 5-7 objects, each with visual, caption, seconds, action, setting. action must be one of walk, run, jump, fall, push, point, think. setting should describe a vivid original environment such as a space station, science lab, city street, ocean, desert, or another story-specific location. visual must describe what the character physically does, what object is involved, and how the physics concept is shown. Build a mini-story with a visual hook, escalating action, clear physics reveal, and satisfying payoff. Every scene must have a distinct visual event; do not just repeat a character standing and talking. Include moving props, reactions, interactions, and camera-friendly staging. Keep scenes visually coherent as one short film. Use only supplied facts; never invent scientific demonstrations that contradict the research.",
  "Research brief: "+json.dumps(research)+" Write an original, highly engaging animated physics story for a vertical short. Plan every scene as an action beat for a cinematic procedural animation engine. Avoid claims not supported by the brief.")
 critic,p3=agent(task,"fact_checker",
  "Return JSON only: approved (boolean), issues (array), corrected_narration (string), evidence_urls (array). Reject every claim not directly supported by retrieved excerpts. Require at least two source URLs in evidence_urls. Never approve based on plausibility alone.",
  "Research: "+json.dumps(research)+" Retrieved source text: "+evidence+" Draft: "+json.dumps(script)+" Check every factual claim against the actual excerpts and cite supporting URLs.")
 if not critic.get("approved"): raise RuntimeError("Fact-check rejected: "+json.dumps(critic.get("issues",[])))
 valid={s["url"] for s in retrieved["sources"]}
 if len(set(critic.get("evidence_urls") or []) & valid)<2: raise RuntimeError("Science gate failed: reviewer did not cite two retrieved sources.")
 if critic.get("corrected_narration"): script["narration"]=critic["corrected_narration"]
 script["topic"]=research.get("topic","")
 return {"research":research,"verified_sources":retrieved["sources"],"script":script,"critique":critic,"providers":{"researcher":p1,"writer":p2,"critic":p3}}
