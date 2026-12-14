from acquire import *
import html
plus={2:['https://www.openaccessjournals.com/articles/ct-artifacts-causes-and-reduction-techniques.html'],7:['https://www.ajnr.org/content/ajnr/40/11/1973.full.pdf','https://www.ajnr.org/content/40/11/1973.full.pdf'],23:['https://dsp.tecnalia.com/bitstreams/963c9661-b219-4fae-9f97-666f2532d967/download'],36:['https://www.ajnr.org/content/ajnr/34/8/1626.full.pdf'],58:['https://qims.amegroups.org/article/view/41382/html','https://qims.amegroups.org/article/view/41382/pdf'],43:['https://cttacn.org.cn/cn/article/pdf/preview/22712.pdf']}
def tryget(i,u,log,depth=0):
 a=refs[i-1]
 if not u.startswith('https://'):return
 try:
  r=fetch(u,timeout=12)
  log['attempts'].append([u,r.status_code])
  if not r.ok:return
  ext=None;pages=None;b=r.content
  if b'%PDF-' in b[:20]:
   with fitz.open(stream=b,filetype='pdf') as d:
    t=' '.join(d[j].get_text()for j in range(min(4,len(d))))
    if not check(a,t) or len(d)<2:
     log['attempts'][-1][1]='待核标题或页数';(cache/(label(i)+'.check')).write_bytes(b);return
    ext='pdf';pages=len(d)
  elif 'html' in r.headers.get('Content-Type',''):
   soup=BeautifulSoup(b,'html.parser')
   links=[x.get('content') for x in soup.select('meta[name=citation_pdf_url]')]+[x.get('href','') for x in soup.select('a[href]') if re.search(r'(\.pdf$|/bitstreams/.+/download$)',x['href'],re.I)]
   if i in (2,43,58,60,110,125): (cache/(label(i)+'_page.html')).write_bytes(b)
   if depth==0:
    for h in list(dict.fromkeys(links))[:3]:
     if h and tryget(i,urljoin(r.url,h).replace('http:','https:',1),log,1):return True
   return
  if ext:
   fn=papers/(label(i)+'.'+ext);fn.write_bytes(b);log['files'].append(dict(file=fn.name,url=u,sha=sha(fn),pages=pages));return True
 except Exception as e:log['attempts'].append([u,type(e).__name__])
def more(a):
 i=a['id']; log=js(apath(i));doi=a['doi']
 if log['files']:return
 us=plus.get(i,[]).copy()
 for pdf,landing,_ in log.get('oa',[]):
  if landing and not any(k in landing for k in ['doi.org/','pubmed.ncbi','pmc.ncbi','ncbi.nlm']):us.append(landing)
  if pdf and pdf.startswith('http:'):us.append(pdf.replace('http:','https:'))
 if i in (4,7,36,58,120,149):
  m=ids[str(i)]['pmc']
  try:
   url='https://www.ebi.ac.uk/europepmc/webservices/rest/'+m+'/fullTextXML'
   r=fetch(url,timeout=5)
   log['attempts'].append([url,r.status_code])
   if r.ok and b'<body>' in r.content and check(a,''.join(ET.fromstring(r.content).find('front').itertext())):
    fn=papers/(label(i)+'.xml');fn.write_bytes(r.content);log['files'].append(dict(file=fn.name,url=url,sha=sha(fn),pages=None))
  except Exception:log['attempts'].append([url,'无有效正文'])
 for u in us:
  if tryget(i,u,log):break
 if i==7:log.pop('error',None)
 write(apath(i),log)
if __name__=='__main__':
 with cf.ThreadPoolExecutor(5) as ex:list(ex.map(more,articles))
 print('remaining')
