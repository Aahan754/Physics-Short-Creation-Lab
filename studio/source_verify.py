"""Retrieve source text from a conservative allowlist before science review."""
import ipaddress, socket
from html.parser import HTMLParser
from urllib.parse import urlparse
import requests
ALLOWED=("nasa.gov","openstax.org","physicsclassroom.com","hyperphysics.phy-astr.gsu.edu","britannica.com","nist.gov","cern.ch","aps.org","aip.org","noaa.gov","nature.com","scientificamerican.com","libretexts.org","uzh.ch","pressbooks.bccampus.ca")
class Extractor(HTMLParser):
 def __init__(self): super().__init__(); self.parts=[]; self.skip=0
 def handle_starttag(self,t,a):
  if t in ("script","style","nav","footer","header","noscript"): self.skip+=1
 def handle_endtag(self,t):
  if t in ("script","style","nav","footer","header","noscript") and self.skip: self.skip-=1
 def handle_data(self,d):
  if not self.skip and d.strip(): self.parts.append(d.strip())
def trusted(host):
 h=(host or "").lower().rstrip(".")
 return any(h==x or h.endswith("."+x) for x in ALLOWED) or h.endswith(".edu")
def retrieve_sources(urls,limit=5):
 found=[]; errors=[]; domains=set()
 for url in (urls or [])[:limit]:
  try:
   p=urlparse(url)
   if p.scheme!="https" or not trusted(p.hostname): raise ValueError("Not an HTTPS URL on an approved science/education domain")
   ip=socket.gethostbyname(p.hostname)
   if not ipaddress.ip_address(ip).is_global: raise ValueError("Non-public source address rejected")
   r=requests.get(url,timeout=(8,18),allow_redirects=False,headers={"User-Agent":"PhysicsShortsStudio/1.0"})
   r.raise_for_status()
   if "text/html" not in r.headers.get("content-type","").lower(): raise ValueError("Source is not HTML")
   x=Extractor(); x.feed(r.text[:1000000]); body=" ".join(x.parts)
   host=urlparse(r.url).hostname or p.hostname
   if len(body)<500: raise ValueError("Insufficient readable source text")
   if host in domains: continue
   domains.add(host); found.append({"url":url,"domain":host,"excerpt":body[:7000]})
  except Exception as e: errors.append({"url":str(url),"error":str(e)[:250]})
 if len(found)<2: raise RuntimeError("Source gate failed: fewer than two independently retrieved approved sources. "+str(errors[:3]))
 return {"sources":found,"errors":errors}
