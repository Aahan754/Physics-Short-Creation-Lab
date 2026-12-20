import os,requests
class ProviderError(RuntimeError): pass
def _chat(base,key,model,system,prompt,headers=None):
 r=requests.post(base+'/chat/completions',headers={'Authorization':'Bearer '+key,'Content-Type':'application/json',**(headers or {})},json={'model':model,'messages':[{'role':'system','content':system},{'role':'user','content':prompt}]},timeout=120)
 r.raise_for_status(); return r.json()['choices'][0]['message']['content']
def generate(system,prompt,exclude=None):
 exclude=set(exclude or []); calls=[]
 if os.getenv('GEMINI_API_KEY') and 'gemini' not in exclude:
  def g():
   m=os.getenv('GEMINI_MODEL','gemini-3.5-flash-lite'); u=f'https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={os.getenv("GEMINI_API_KEY")}'
   r=requests.post(u,json={'systemInstruction':{'parts':[{'text':system}]},'contents':[{'parts':[{'text':prompt}]}]},timeout=120); r.raise_for_status()
   return r.json()['candidates'][0]['content']['parts'][0]['text']
  calls.append(('gemini',g))
 if os.getenv('GROQ_API_KEY') and 'groq' not in exclude:
  calls.append(('groq',lambda:_chat('https://api.groq.com/openai/v1',os.getenv('GROQ_API_KEY'),os.getenv('GROQ_MODEL','llama-3.3-70b-versatile'),system,prompt)))
 if os.getenv('OPENROUTER_API_KEY') and 'openrouter' not in exclude:
  calls.append(('openrouter',lambda:_chat('https://openrouter.ai/api/v1',os.getenv('OPENROUTER_API_KEY'),os.getenv('OPENROUTER_MODEL','openrouter/auto'),system,prompt,{'HTTP-Referer':'https://github.com/','X-Title':'Physics Shorts Studio'})))
 errors=[]
 for name,fn in calls:
  try: return fn(),name
  except Exception as e: errors.append(name+': '+str(e))
 raise ProviderError('No configured model succeeded: '+' | '.join(errors or ['no API keys configured']))
