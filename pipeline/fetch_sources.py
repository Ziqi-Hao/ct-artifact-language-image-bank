"""Restore verified source material. Never executes downloads or deserializes pickles."""
import argparse,hashlib,json,sys,urllib.request
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
BANK=BASE/'bank'
STORE=BASE/'local_sources'
def rows(f):return [json.loads(l)for l in (BANK/'audit'/f).read_text(encoding='utf8').splitlines()if l]
def check(p,digest):
 if not p.is_file():return False
 sha=hashlib.sha256()
 with p.open('rb')as stream:
  for part in iter(lambda:stream.read(1<<20),b''):sha.update(part)
 return sha.hexdigest()==digest
def safe_path(root,rel):
 p=(root/rel).resolve()
 if not p.is_relative_to(root.resolve()):raise ValueError(rel)
 return p
def get(url,path,digest,offline):
 if path.exists():
  if check(path,digest):return 'verified'
  raise ValueError('Existing file differs; kept untouched')
 if offline:return 'missing'
 if not url.startswith('https://'):raise ValueError('Only HTTPS URLs supported')
 path.parent.mkdir(parents=True,exist_ok=True)
 temp=path.with_suffix(path.suffix+'.part')
 if temp.exists():raise ValueError('Partial file already exists')
 try:
  req=urllib.request.Request(url,headers={'User-Agent':'CT-artifact-research/1.0'})
  with urllib.request.urlopen(req,timeout=50)as r,temp.open('xb')as h:
   if not r.url.startswith('https://'):raise ValueError('Non-HTTPS redirect')
   total=0
   for x in iter(lambda:r.read(1<<18),b''):
    total+=len(x)
    if total>100*1024*1024:raise ValueError('Response exceeds 100 MiB')
    h.write(x)
  if path.name in ('R002.txt','R058.txt') and not check(temp,digest):
   from bs4 import BeautifulSoup
   soup=BeautifulSoup(temp.read_bytes(),'html.parser')
   blocks=[soup.select_one(k)for k in (['.rx-abs','.rx-ft','.rx-refs-sec'] if path.name=='R002.txt' else ['.article'])]
   if not all(blocks):raise ValueError('Expected article text not present')
   for block in blocks:
    for x in block.select('style,script,button,svg,form,nav'):x.decompose()
   content='\n'.join(' '.join(x.split()) for b in blocks for x in b.get_text('\n',strip=True).splitlines())
   title=next(q['title']for q in rows('documents.jsonl')if q['archive_path'].endswith(path.name))
   temp.write_bytes((title+'\n'+url+'\n网页全文的纯文字提取版，图表请查看原网页。\n\n'+content).encode('utf8'))
  if not check(temp,digest):raise ValueError('Different version, authorization page or invalid file')
  temp.rename(path);return 'retrieved'
 finally:
  if temp.exists():temp.unlink()
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('ids',nargs='*',help='R008 R047 etc.')
 p.add_argument('--all',action='store_true',help='all previously acquired references')
 p.add_argument('--public',action='store_true',help='verify or restore distributed files only')
 p.add_argument('--offline',action='store_true',help='no requests')
 p.add_argument('--figures',action='store_true',help='also fetch standalone publisher figure files')
 p.add_argument('--aapm',action='store_true',help='verify or retrieve pinned upstream scoring objects in their original directory')
 a=p.parse_args()
 if not (a.ids or a.all or a.public or a.aapm):p.error('Select reference IDs, --all, --public or --aapm')
 selected={k.upper()for k in a.ids};found=set();failed=[];ok=0
 tasks=[]
 for r in rows('documents.jsonl'):
  if selected and r['source']not in selected:continue
  if not selected and not (a.public or a.all):continue
  if a.public and not r['public_file']:continue
  found.add(r['source'])
  tasks.append((r['url'],safe_path(BANK if r['public_file']else STORE,r['archive_path']),r['sha256']))
 if a.figures:
  for r in rows('figures.jsonl'):
   if r.get('collection')=='归档索引' or not r.get('archive_path')or r.get('box')or (a.public and not r.get('path')):continue
   if selected and r['source']not in selected:continue
   if not selected and not(a.all or a.public):continue
   tasks.append((r['url'],safe_path(BANK if r.get('path')else STORE,r['archive_path']),r['sha']))
 if a.aapm:
  phase=BASE/'phase1_research_2026-12-08'
  tree=json.loads((phase/'evidence/github_tree.json').read_text(encoding='utf-8-sig'))
  for rec in json.loads((phase/'evidence_manifest.json').read_text(encoding='utf-8-sig')):
   name=rec['path'].replace('\\','/')
   if name.startswith('evidence/AAPM_datachallenge/')and name.endswith(('.pkl','.raw')):
    url='https://raw.githubusercontent.com/xcist/example/'+tree['sha']+'/'+name[9:]
    tasks.append((url,safe_path(phase,name),rec['sha256']))
 for u,path,digest in tasks:
  try:
   result=get(u,path,digest,a.offline)
   if result=='missing':raise ValueError(result)
   ok+=1
   if result!='verified':print(result,path.relative_to(BASE))
  except Exception as e:failed.append((str(path.relative_to(BASE)),str(e)[:130]))
 if a.figures:
  for r in rows('figures.jsonl'):
   if r.get('collection')=='归档索引' or not r.get('box') or (selected and r['source']not in selected)or (a.public and not r.get('path')):continue
   if not selected and not(a.all or a.public):continue
   path=safe_path(BANK if r.get('path')else STORE,r['archive_path'])
   try:
    if not check(path,r['sha']):
     if path.exists() or a.offline:raise ValueError('Missing or changed PDF crop')
     import fitz
     origin=safe_path(BANK if r.get('published_source') else STORE,r['file'])
     if not check(origin,r['srcsha']):raise ValueError('Expected source PDF not found')
     with fitz.open(origin) as doc:
      page=doc[r['page']-1]
      box=fitz.Rect(r['box'])
      scale=min(3.2,1780/max(box.width,box.height))
      img=page.get_pixmap(matrix=fitz.Matrix(scale,scale),clip=box).tobytes('png')
     if hashlib.sha256(img).hexdigest()!=r['sha']:raise ValueError('Rendered bytes differ. Use the original PDF page and recorded coordinates.')
     path.parent.mkdir(exist_ok=True,parents=True)
     with path.open('xb') as g:g.write(img)
    ok+=1
   except Exception as e:failed.append((str(path.relative_to(BASE)),str(e)[:130]))
 for k in sorted(selected-found):failed.append((k,'No archived document for selection. Check bank/audit/scope.jsonl.'))
 print('Verified or restored:',ok,'Unresolved:',len(failed))
 for x in failed:print(*x)
 return int(bool(failed))
if __name__=='__main__':sys.exit(main())
