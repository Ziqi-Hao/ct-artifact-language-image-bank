from common import *
from bs4 import BeautifulSoup
from PIL import Image
import io,fitz
from collections import Counter,defaultdict
figroot=base/'figwork';figroot.mkdir(exist_ok=True)
new=root/'outputs/CT_QC_visual'
assets=new/'figures'
for d in (new,assets,new/'gallery',new/'audit',figroot/'thumb'):d.mkdir(exist_ok=True)
original=js(out/'audit/catalog.json')
def xtext(x):return ' '.join(''.join(x.itertext()).split()) if x is not None else ''
def order_key(s):return int(s[1:4])
def rec(i,n,lab,capt,u,method,loc,license,source):
 return dict(id=f'R{i:03d}-F{n:02d}',source=label(i),num=n,lab=lab,caption=capt,url=u,method=method,loc=loc,lic=license,origin=source,log=[])
def items():
 figs=[]
 for file in sorted(papers.glob('*.xml')):
  i=order_key(file.stem)
  source=next(f['url']for f in original[i-1]['files']if f['file']==file.name)
  tree=ET.parse(file)
  permission=tree.find('.//permissions')
  lic=(ET.tostring(permission,encoding='unicode') if permission!=None else '')
  matched=re.search(r'creativecommons.org/(?:licenses|publicdomain)/([a-z-]+)/([\d.]+)',lic,re.I)
  lic=('CC '+matched[1].upper()+' '+matched[2].strip('.'))if matched else ('作者稿 · 核对授权'if 'NIHMS' in file.read_text(encoding='utf8')[:5000] else '核对授权')
  for k,fig in enumerate(tree.findall('.//fig'),1):
   lab=xtext(fig.find('label'))or fig.get('id','')
   capt=xtext(fig.find('caption'))
   href=fig.find('graphic').get('{http://www.w3.org/1999/xlink}href')
   u=urljoin(source,href)
   r=rec(i,k,lab,capt,u,'PMC 图件',file.name+' #'+fig.get('id',''),lic,source)
   r['xmlid']=fig.get('id','')
   r['pageurl']='https://pmc.ncbi.nlm.nih.gov/articles/'+ids[str(i)]['pmc']+'/figure/'+r['xmlid']+'/'
   figs.append(r)
 for i in (2,58):
  soup=BeautifulSoup((cache/(label(i)+'_page.html')).read_bytes(),'html.parser').select_one('.article' if i==58 else '.rx-ft')
  for img in soup.select('img'):
   cap=' '.join(img.parent.parent.get_text(' ',strip=True).split());m=re.match(r'Figure (\d+)[:. ]+',cap)
   if not m:continue
   j=int(m[1])
   u=img['src']if i==2 else img.parent['href'].split('imgSource=')[-1]
   src=original[i-1]['files'][0]['url'];r=rec(i,j,'Figure '+str(j),cap[m.end():],u,'期刊图件',f'网页 · Figure {j}','核对授权',src)
   r['pageurl']=src+(f'#figure{j}'if i==58 else '')
   figs.append(r)
 return figs
def obtain(r):
 try:
  fn=assets/(r['id']+'.'+r['url'].split('.')[-1].lower())
  if not fn.exists():
   for j in range(2):
    s=fetch(r['url'],timeout=23)
    r['log'].append(s.status_code)
    if s.status_code in (403,404):return r
    if s.ok:
     b=s.content;im=Image.open(io.BytesIO(b));im.verify()
     fn.write_bytes(b)
     break
    time.sleep(.9)
  if fn.exists():
   with Image.open(fn)as im:
    r.update(path='figures/'+fn.name,w=im.width,h=im.height,sha=sha(fn))
 except Exception as e:r['log'].append(type(e).__name__)
 return r
if __name__=='__main__':
 figs=items();write(figroot/'plan.json',figs)
 print(len(figs),Counter(r['lic']for r in figs),[r['id']for r in figs if not r['caption']])
 with cf.ThreadPoolExecutor(6) as ex:
  fs=list(ex.map(obtain,figs))
 write(figroot/'got.json',fs)
 print(len(fs),sum(bool(r.get('path'))for r in fs),Counter(r['source']for r in fs if not r.get('path')))
