from more import *
def ext(i):
 a=refs[i-1]; log=js(apath(i));doi=a['doi'];pmc=ids[str(i)].get('pmc')
 if log['files']:return
 def record(fn,url,b):
  fn.write_bytes(b);log['files'].append(dict(file=fn.name,url=url,sha=sha(fn),pages=None)); print('OK',i,fn.name)
 if i in [2,58]:
  raw=(cache/(label(i)+'_page.html')).read_bytes()
  s=BeautifulSoup(raw,'html.parser')
  if i==2:blocks=[s.select_one('.rx-abs'),s.select_one('.rx-ft'),s.select_one('.rx-refs-sec')];u="https://www.openaccessjournals.com/articles/ct-artifacts-causes-and-reduction-techniques.html"
  else:blocks=[s.select_one('.article')];u="https://qims.amegroups.org/article/view/41382/html"
  for b in blocks:
   for x in b.select('style,script,button,svg,form,nav'):x.decompose()
  content='\n'.join(' '.join(x.split()) for b in blocks for x in b.get_text('\n',strip=True).splitlines())
  assert len(content)>20000 and 'References' in content
  record(papers/(label(i)+'.txt'),u,(a['title']+'\n'+u+'\n网页全文的纯文字提取版，图表请查看原网页。\n\n'+content).encode('utf8'));write(apath(i),log);return
 if i==137:
  b=eutils('efetch',dict(db='pubmed',id='43084268',retmode='xml'));xml=ET.fromstring(b)
  ab=[dict(section=x.attrib.get('Label','OtherAbstract'),text=''.join(x.itertext()))for x in xml.findall('.//OtherAbstract/AbstractText')]
  if ab:write(cache/'extra_abs.json',ab);print(i,str(ab)[:165])
 if pmc.startswith('PMC'):
  for url in ['https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pmcoa.cgi/BioC_xml/'+pmc+'/unicode','https://pmc.ncbi.nlm.nih.gov/articles/'+pmc+'/']:
   try:
    r=fetch(url);log['attempts'].append([url,r.status_code])
    if not r.ok:continue
    b=r.content
    if 'BioC_xml' in url:
     xml=ET.fromstring(b)
     if len(xml.findall('.//passage'))>15 and check(a,' '.join(xml.itertext())):
      record(papers/(label(i)+'.xml'),url,b);break
    else:
     s=BeautifulSoup(b,'html.parser');art=s.select_one('article')
     if art and len(art.get_text())>13000 and check(a,art.get_text()) and len(art.select('section'))>5:
      record(papers/(label(i)+'.txt'),url,(url+'\n'+art.get_text('\n',strip=True)).encode('utf8'));break
   except Exception as e:log['attempts'].append([url,type(e).__name__])
 if not log['files']:
  us={14:['https://aapm.onlinelibrary.wiley.com/doi/pdf/'+doi],30:['https://acikerisim.fsm.edu.tr/server/api/core/bitstreams/6b21e265-61be-4f00-9b1c-d13fdfd55e62/content'],43:['https://www.cttacn.org.cn/article/pdf/preview/22712.pdf','https://www.cttacn.org.cn/cn/article/pdf/preview/22712.pdf'],60:['https://www.zora.uzh.ch/id/eprint/238558/'],65:['https://www.tandfonline.com/doi/pdf/10.1080/24699322.2019.1649075?needAccess=true'],110:['https://www.zora.uzh.ch/id/eprint/125634/'],112:['https://epublications.marquette.edu/cgi/viewcontent.cgi?article=1612&context=bioengin_fac'],114:['https://iris.unil.ch/server/api/core/bitstreams/16c5c251-460d-4e6b-9460-13d1338ecb7b/content'],125:['https://research.tue.nl/files/305698088/A_New_Algorithm_for_Automatically_Calculating.2.pdf'],149:[]}.get(i,[])
  if i==149:us=[]
  if i in (81,83):us=['https://opg.optica.org/oe/fulltext.cfm?uri=oe-'+doi.lower().split('oe.')[1].replace('.','-')]
  for u in us:
   if tryget(i,u,log):break
 write(apath(i),log)
if __name__=='__main__':
 with cf.ThreadPoolExecutor(5) as ex:list(ex.map(ext,[2,58,4,7,36,120,149,137,14,30,43,60,65,110,112,114,125,81,83]))

