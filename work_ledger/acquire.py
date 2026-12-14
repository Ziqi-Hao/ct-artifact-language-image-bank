from common import *
import fitz,unicodedata
from bs4 import BeautifulSoup
def normt(t):return norm(unicodedata.normalize('NFKD',t).encode('ascii','ignore').decode())
def check(a,t):
 title=normt(a['title'])
 x=normt(t)
 if a['id']==43:return '伪影' in t or '矫正分析' in t
 return (title[:44] in x or (a["doi"] and normt(a["doi"]) in x) or sum(ti.lower() in t.lower() for ti in a['title'].split())/len(a['title'].split())>.74)
def apath(i):return cache/(label(i)+'.json')
def getart(a):
 i=a['id']; key=label(i); doi=a['doi'];pmc=ids[str(i)]['pmc']
 log=js(apath(i)) if apath(i).exists() else dict(id=i,attempts=[],files=[],oa=[])
 def save():write(apath(i),log)
 def req(u,att=True):
  try:
   r=fetch(u,timeout=18)
   if att:log['attempts'].append([u,r.status_code])
   return r
  except Exception as e:
   if att:log['attempts'].append([u,type(e).__name__])
 def test(u,ext='pdf'):
  r=req(u)
  if not r or not r.ok:return False
  b=r.content
  try:
   if b'%PDF-' in b[:20]:
    with fitz.open(stream=b,filetype='pdf') as d:
     t=' '.join(d[j].get_text() for j in range(min(len(d),3)))
     if not check(a,t) or len(d)<2:
      log['attempts'][-1][1]='待核标题或页数';(cache/(key+'.check')).write_bytes(b);return False
     page=len(d);ext='pdf'
   elif ext=='xml':
    rootx=ET.fromstring(b)
    if not rootx.findall('.//body') or len(''.join(rootx.find('body').itertext()))<800 or not check(a,''.join(rootx.find('front').itertext())):return False
    page=None
   else:return False
   file=papers/(key+'.'+ext)
   file.write_bytes(b);log['files'].append(dict(file=file.name,url=u,sha=sha(file),pages=page));save();return True
  except Exception as e:log['attempts'][-1][1]=type(e).__name__;return False
 def onfile():return any(f['file'].endswith('pdf') for f in log['files'])
 try:
  if onfile():return
  if pmc:
   aws='https://pmc-oa-opendata.s3.amazonaws.com/'
   s=req(aws+'?list-type=2&prefix='+pmc+'.')
   keys=re.findall(r'<Key>([^<]+)</Key>',s.text) if s else []
   for ext in ['pdf','xml']:
    candidates=[x for x in keys if re.fullmatch(pmc+r'\.\d+/'+pmc+r'\.\d+\.'+ext,x)]
    if candidates or not keys:test(aws+(sorted(candidates)[-1] if candidates else pmc+'.1/'+pmc+'.1.'+ext),ext)
  if onfile():return
  us=[]
  if 'aclanthology' in a['url']:us.append(a['url'].rstrip('/')+'.pdf')
  if a['url'].endswith('.pdf'):us.append(a['url'])
  if i==2:us.append(a['url'].replace('.html','.pdf'))
  if doi.startswith('10.1038/'):us.append('https://www.nature.com/articles/'+doi.split('/')[1]+'.pdf')
  if doi.startswith(('10.1007/','10.1186/')):us.append('https://link.springer.com/content/pdf/'+doi+'.pdf')
  if doi.startswith('10.3174/'):us.append('https://www.ajnr.org/content/'+a['volume']+'/'+a['issue']+'/'+a['pages'].split('-')[0]+'.full.pdf')
  for u in us:
   if test(u):return
  if doi:
   r=req('https://api.openalex.org/works/https://doi.org/'+doi)
   if r:
    meta=r.json()
    log['oa_status']=meta['open_access'].get('oa_status')
    for l in meta.get('locations',[]):
     if l.get('is_oa'):
      log['oa'].append([l.get('pdf_url'),l.get('landing_page_url'),l.get('license')])
   ulist=list(dict.fromkeys(l[0] for l in log['oa'] if l[0] and l[0].startswith('https:') and l[0] not in us))
   for u in ulist[:4]:
    if test(u):return
   if not log['files']:
    r=req('https://doi.org/'+doi)
    if r:
     if r.content.startswith(b'%PDF-'):test('https://doi.org/'+doi);return
     if 'html' in r.headers.get('Content-Type',''):
      soup=BeautifulSoup(r.content,'html.parser')
      for el in soup.find_all('meta',attrs={'name':'citation_pdf_url'}):
       if test(urljoin(r.url,el['content'])):return
 except Exception as e:log['error']=str(e)[:120]
 finally:save()
if __name__=='__main__':
 for cats in [[a for a in articles if ids[str(a['id'])]['pmc'] or a['id']<44 or a['id']>=151],[a for a in articles if not ids[str(a['id'])]['pmc'] and 51<a['id']<151]]:
  with cf.ThreadPoolExecutor(7) as pool:list(pool.map(getart,cats))
  print(len(list(papers.glob('*.pdf'))),len(list(papers.glob('*.xml'))))
