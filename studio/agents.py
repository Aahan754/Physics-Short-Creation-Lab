import json
from studio.providers import generate
from studio.store import message
from studio.source_verify import retrieve_sources
from studio.creative_direction import SHORTS_CREATIVE_DIRECTION

def as_json(raw):
 s=raw.strip()
 if s.startswith("```"): s=s.split("\n",1)[-1]
 if s.endswith("```"): s=s[:-3]
 a=s.find("{"); b=s.rfind("}")
 if a<0 or b<a: raise ValueError("Expected JSON")
 return json.loads(s[a:b+1])

def agent(task,name,system,prompt,exclude=None):
 if name in {"writer", "writer_fact_repair"}:
  system += "\\n\\n" + SHORTS_CREATIVE_DIRECTION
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
    raise RuntimeError("Source verification failed after three bounded retrieval attempts. "+str(failures[-1])) from exc
   repair,_=agent(task,"researcher_source_repair",
    "Return JSON only with source_urls (array). Find 3-5 exact, current HTTPS article URLs from NASA, OpenStax, NIST, CERN, APS, AIP, Britannica, LibreTexts, BCcampus Pressbooks, University of Zurich (uzh.ch), or reputable .edu university domains. Do not invent URLs. Each URL must be a direct article/chapter page, not a homepage, subject index, PDF, or search page. Avoid every failed URL exactly. Never repeat a failed URL. Prefer stable textbook/course pages with readable HTML. For total internal reflection, use these known direct pages when relevant: https://openstax.org/books/college-physics-2e/pages/25-4-total-internal-reflection and https://phys.libretexts.org/Bookshelves/University_Physics/University_Physics_(OpenStax)/University_Physics_III_-_Optics_and_Modern_Physics_(OpenStax)/01%3A_The_Nature_of_Light/1.05%3A_Total_Internal_Reflection. A third option is https://www.hyperphysics.phy-astr.gsu.edu/hbase/phyopt/totint.html. For the photoelectric effect, use https://openstax.org/books/college-physics/pages/29-2-the-photoelectric-effect and https://phys.libretexts.org/Bookshelves/University_Physics/University_Physics_(OpenStax)/University_Physics_III_-_Optics_and_Modern_Physics_(OpenStax)/06%3A_Photons_and_Matter_Waves/6.03%3A_Photoelectric_Effect. For quantum tunneling, use these known direct pages when relevant: https://openstax.org/books/university-physics-volume-3/pages/7-6-the-quantum-tunneling-of-particles-through-potential-barriers and https://www.physik.uzh.ch/en/Quantum25/Exhibition/Exhibition/tunneling.html. No summaries or unsupported claims.",
    "The physics topic is: "+str(research.get("topic",""))+
    ". Keep the topic unchanged. These URLs failed live retrieval: "+json.dumps(urls)+
    ". Retrieval errors: "+str(exc)+
    ". Return replacement URLs only.")
   replacements=repair.get("source_urls",[])
   failed_urls=set(urls)
   clean_replacements=[u for u in replacements if isinstance(u,str) and u.startswith("https://") and u not in failed_urls]
   # A known-good, topic-specific pair provides a deterministic fallback when the model
   # repeatedly returns stale links. Both are still live-retrieved by source_verify.
   topic=str(research.get("topic","")).lower()
   fallbacks=[]
   if "photoelectric" in topic:
    # Independently hosted textbook chapters; both URLs were checked against
    # live indexed content and cover the same effect without relying on the LLM.
    fallbacks=[
     "https://openstax.org/books/college-physics/pages/29-2-the-photoelectric-effect",
     "https://phys.libretexts.org/Bookshelves/University_Physics/University_Physics_(OpenStax)/University_Physics_III_-_Optics_and_Modern_Physics_(OpenStax)/06%3A_Photons_and_Matter_Waves/6.03%3A_Photoelectric_Effect",
    ]
   # Never re-add URLs that already failed: doing so wastes retries and can exhaust the gate.
   urls=list(dict.fromkeys(clean_replacements+fallbacks))[:5]
 raise RuntimeError("Source verification failed.")

def episode(task,exclude_topics=None):
 research,p1=agent(task,"researcher",
  "Return JSON only: topic, established_facts (array), assumptions (array), source_urls (array), uncertainties (array). Use HTTPS direct article/chapter URLs from NASA, OpenStax, NIST, CERN, APS, AIP, Britannica, LibreTexts, BCcampus Pressbooks, University of Zurich (uzh.ch) or reputable .edu university domains. Prefer stable textbook/course pages that return readable HTML; do not use homepages, subject indexes, PDFs or search pages. Never invent URLs. For total internal reflection, prefer https://openstax.org/books/college-physics-2e/pages/25-4-total-internal-reflection and https://www.hyperphysics.phy-astr.gsu.edu/hbase/phyopt/totint.html. For quantum tunneling, prefer https://openstax.org/books/university-physics-volume-3/pages/7-6-the-quantum-tunneling-of-particles-through-potential-barriers and https://www.physik.uzh.ch/en/Quantum25/Exhibition/Exhibition/tunneling.html.",
  "Choose one compelling established physics concept for a 40-second educational Short. Give 3-5 precise facts, assumptions, uncertainties and 3-5 authoritative source URLs directly discussing the concept. "
  "Do not choose any topic in this exclusion list; choose a clearly different concept, not a synonym or narrower rewording: "+json.dumps(exclude_topics or [])+". "
  "Prefer variety across mechanics, optics, waves, electricity, fluids, thermodynamics and astronomy.")
 retrieved=retrieve_with_repair(task,research)
 message(task,"source_verifier","fact_checker","retrieved_evidence",{"sources":[{"url":s["url"],"domain":s["domain"]} for s in retrieved["sources"]]})
 evidence=json.dumps(retrieved["sources"])
 script,p2=agent(task,"writer",
  "Return JSON only: title, narration, scenes, description. Narration 115-145 words for a roughly 50-second Short. Create 6-8 scenes. Every scene must include visual, caption, seconds, action, setting, story_purpose, narration_line, visual_proof, physics_visual, actors, props, camera. story_purpose must be one of hook, setup, ridicule, escalation, experiment, reveal, payoff, analogy, loop. narration_line is the exact sentence or clause spoken during this beat. visual_proof states what the viewer should see that proves or illustrates that line. physics_visual must be one of gravity, air_resistance, projectile, orbit, wave, refraction, circuit, magnetism, collision, inertia, pressure, buoyancy, energy, generic. actors is an array of 1-4 objects with role, action, emotion, x, scale. action must be one of walk, run, jump, fall, push, pull, point, think, throw, catch, brace, react, demonstrate. props is an array of 1-4 objects with kind, motion, x, y. camera is an object with shot (wide, medium, close, macro, low_angle, overhead, over_shoulder), move (track, push_in, pull_out, pan, orbit, crane, tilt, reveal, follow), and focus. Plan a continuous visual story: hook with the strange event already happening; establish stakes; show a skeptic reacting; escalate with a failed attempt or surprising consequence; stage a concrete physical experiment; delay the true explanation until the final third; reveal the mechanism; end with a memorable visual payoff or loop to the opening. Each narration clause must have an on-screen action, a visible object, and a purposeful camera move. The physics must be shown through objects and consequences in the same world as the characters, not as a detached lecture panel. Every scene must advance the story and teach one thing. VISUAL TEACHING RULE: the animation is the explanation, not decoration. For every narration line, specify a concrete on-screen demonstration that makes the cause and effect understandable even with sound off. The visual_proof must describe an observable change in an actual object or actor (what starts where, what acts on it, what visibly changes, and what result follows); vague phrases such as 'shows gravity' or 'illustrates energy' are invalid. Use the existing animated actors and props as the teaching tools: give props purposeful supported motions (fall, drop, launch, rise, push, roll, travel, bounce) and position them so the viewer can compare outcomes. When comparing two cases, show both cases clearly in the same scene with distinct props and consistent conditions; change only the factor being taught. Build a visual sequence of setup, action, consequence, and reveal rather than a static symbol or floating label. Reserve technical diagrams/arrows for the moment they clarify a mechanism, not as a substitute for a physical demonstration. At least two scenes must contain an explicit visual comparison or experiment, and the final reveal must connect directly to what the viewer watched happen. VISUAL RELEVANCE CHECK: every prop, character action, camera move and caption must help explain the current narration beat; remove anything merely moving for decoration. AUDIENCE RULE: assume the viewer has zero physics knowledge and is watching casually on a phone. Explain the idea for a curious 12-year-old without talking down to them. Start from a familiar everyday experience, object, question or surprising event before naming the physics concept. Use plain conversational words and short sentences. If a technical term is genuinely necessary, explain it immediately in ordinary words before using it again. Never stack multiple new terms in one scene. Teach one small idea at a time, and make the cause-and-effect visible: show what changes, what caused it, and why the viewer should care. Use a concrete visual analogy only when it is scientifically faithful, and clearly distinguish the analogy from the real mechanism. Avoid equations, symbols, unexplained numbers, textbook definitions and abstract narration unless the visual makes their meaning unmistakable. The viewer should be able to describe what happened and the simple reason why after one watch, without prior lessons. Vary camera scale and composition; avoid repeating shots. Keep character roles and colors consistent across scenes. Narration should sound like an energetic human storyteller: contractions, varied sentence length, natural pauses, occasional direct address, vivid concise language. Do not use robotic list-like phrasing. Use only supplied facts; never invent demonstrations that contradict the research. Maintain strict continuity between research setup, narration, props, settings and visuals: use the same materials and media throughout, and never switch between glass, water and air unless the research explicitly describes each interface. Every physical claim and visual outcome must match the supplied facts. Avoid absolute terms such as zero, never, always, perfectly or lossless unless sources explicitly establish them. Never turn minimal or low loss into zero loss.",
  "Research brief: "+json.dumps(research)+" Write an original, highly engaging animated physics story for a vertical short. Plan every scene as a distinct action beat for a cinematic procedural animation engine. Narration must feel spoken, warm, energetic and conversational rather than like a textbook. Use contractions and natural punctuation for breaths and emphasis. Avoid claims not supported by the brief.")
 critic_prompt=SHORTS_CREATIVE_DIRECTION+"\\n\\nReturn JSON only: approved (boolean), issues (array), corrected_narration (string), evidence_urls (array). Reject every claim not directly supported by retrieved excerpts. Check internal consistency across narration, scenes, materials, experiment setup and visual proofs. Flag material or medium switches not present in the research, and absolute claims (zero, none, always, never, perfectly, lossless) not explicitly supported. Require at least two source URLs in evidence_urls. Never approve based on plausibility alone. Also act as a visual-teaching reviewer: reject scenes where the animation is only a character moving beside narration, a generic icon, a static diagram, a decorative camera move, or a caption repeating the voice. For each narration beat, verify that visual_proof names a concrete observable object/action/change/result that the existing renderer can stage with actors and props. Check that the props have purposeful supported motion and that comparisons keep conditions consistent while changing one factor. Require at least two explicit visual comparisons or experiments, a clear setup-action-consequence sequence, and a reveal that explains the observed result. Reject visuals that would remain equally understandable if the physics concept were replaced with an unrelated one. Also act as a beginner-comprehension reviewer: assume the viewer knows nothing about physics. Reject unexplained jargon, stacked concepts, abstract explanations with no everyday anchor, scenes that show motion without explaining what it means, and narration that assumes prior knowledge. Check that each scene teaches one understandable point, that cause and effect are explicit in plain language, and that the complete story can be followed on a first watch by a curious 12-year-old. Prefer a simple accurate explanation over a clever but confusing one. Do not simplify by making the science false. Include concrete beginner-comprehension problems in issues so the writer must repair them before approval."
 critic,p3=agent(task,"fact_checker",critic_prompt,
  "Research: "+json.dumps(research)+" Retrieved source text: "+evidence+" Draft: "+json.dumps(script)+" Check every factual claim against the actual excerpts and ensure narration and every scene describe the same experiment. Cite supporting URLs.")
 # Give the writer up to two bounded chances to repair fact-check feedback, then re-check.
 for revision in range(2):
  if critic.get("approved"): break
  revised,_=agent(task,"writer_fact_repair",
   "Return JSON only: title, narration, scenes, description. Preserve the same topic and story structure, but correct every factual and continuity issue. Use only supplied research and retrieved evidence. Keep all scene materials, settings, narration and visual proofs consistent. Remove or qualify unsupported absolute claims. Repair the visual teaching as well as the language: replace decorative movement and generic diagrams with concrete object demonstrations, visible cause-and-effect, purposeful prop motion, controlled comparisons, and a reveal tied to the demonstrated outcome. Ensure the existing renderer can stage the proof using its actors, props, and supported motions. Rewrite for a viewer with zero physics background: plain language, one idea at a time, everyday hook or analogy, immediate explanation of any necessary technical term, explicit cause and effect, and no unexplained equations or jargon. Preserve scientific accuracy while making the story understandable on a first watch. Do not invent replacement facts.",
   "Research: "+json.dumps(research)+" Retrieved source text: "+evidence+" Issues to fix: "+json.dumps(critic.get("issues",[]))+" Current complete draft: "+json.dumps(script)+" Return a complete corrected script.")
  script=revised
  critic,p3=agent(task,"fact_checker",critic_prompt,
   "Re-check the complete revised draft. Research: "+json.dumps(research)+" Retrieved source text: "+evidence+" Draft: "+json.dumps(script)+" Verify every factual claim and cross-scene setup/material consistency. Cite at least two retrieved source URLs.")
 if not critic.get("approved"): raise RuntimeError("Fact-check rejected after two repair attempts: "+json.dumps(critic.get("issues",[])))
 valid={s["url"] for s in retrieved["sources"]}
 if len(set(critic.get("evidence_urls") or []) & valid)<2: raise RuntimeError("Science gate failed: reviewer did not cite two retrieved sources.")
 if critic.get("corrected_narration"): script["narration"]=critic["corrected_narration"]
 script["topic"]=research.get("topic","")
 return {"research":research,"verified_sources":retrieved["sources"],"script":script,"critique":critic,"providers":{"researcher":p1,"writer":p2,"critic":p3}}
