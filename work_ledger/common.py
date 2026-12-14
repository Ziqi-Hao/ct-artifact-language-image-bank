from pathlib import Path
import json,re,requests,os,concurrent.futures as cf,hashlib,time,sys,threading
from urllib.parse import urljoin,urlparse,quote
import xml.etree.ElementTree as ET
base=Path(__file__).resolve().parent
root=base.parent
out=root/'outputs/ct_qc_ledger'
papers=out/'papers'
cache=base/'cache'
for p in (papers,cache,out/'records'):p.mkdir(exist_ok=True)
def js(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=1),encoding='utf8')
refs=js(root/'literature/expanded/references_155.json')
articles=[a for a in refs if a['type'].endswith('论文')]
def label(i):return f'R{i:03d}'
def norm(t):return re.sub(r'[^\da-z一-龥]','',t.lower())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def fetch(u,timeout=15,**kw):
 return requests.get(u,timeout=(6,timeout),headers={'User-Agent':'ResearchBibliography/1.0 (CT literature collection)'},**kw)
def eutils(which,params):
 for retry in range(3):
  try:
   time.sleep(.65+retry)
   r=fetch('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'+which+'.fcgi',params=params)
   if r.ok:return r.content
  except Exception:pass
 return b'<empty/>'
if (base/'ids.json').exists():ids=js(base/'ids.json')
else:ids={}
