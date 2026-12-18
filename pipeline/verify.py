"""Offline integrity and provenance tests. Uses only Python's standard library."""
from pathlib import Path
import json,hashlib,re,sys,zipfile,xml.etree.ElementTree as ET
from collections import Counter
from build import ROOT, BANK, rows, lines, extra, expand, sha, rd, js

def check_focus_pack(focus,figs):
 import hashlib
 prefix='CT_artifact_focus/'
 expected={r['file']:r['sha256'] for r in focus}
 expected.update({r['path']:r['sha'] for r in figs if r.get('collection')=='伪影与对照'})
 assert len(expected)==25
 with zipfile.ZipFile(ROOT/'experiments/CT_artifact_focus.zip') as z:
  assert z.testzip() is None
  required={'index.html','README.txt','ATTRIBUTION.md','pairs.jsonl','figures.jsonl','review.csv','SHA256SUMS.txt'}
  assert set(z.namelist())=={prefix+k for k in required|expected.keys()}
  for path,digest in expected.items():
   assert hashlib.sha256(z.read(prefix+path)).hexdigest()==digest
  packed=[json.loads(line) for line in z.read(prefix+'pairs.jsonl').splitlines()]
  for row in packed:
   windows=row.pop('windows_xyxy_px')
   if row['id'] in ('V019','V020'):assert len(windows)==5
  assert packed==focus

def check_inventory(cells,figs,pairs,texts,pilots):
 """Recompute both scopes by ID, independently of the workbook formulas."""
 assert len({(r['zh'],r['en'])for r in texts+pilots})==len(texts)+len(pilots)
 for col in ('D','E'):
  images=[r for r in figs if r.get('archive_path') and (col=='D' or r['availability']=='仓库有图')]
  assert len(images)==len({r['sha'] for r in images})
  matched={r['id']for r in images if r['pairids']}
  candidates=[p for p in pairs if p['figure']in matched]
  free=Counter(r['modality_scope']for r in images if r.get('collection')=='归档索引')
  unpaired=[r for r in images if not r['pairids'] and r.get('collection')=='影像待配文']
  assert len(matched)+sum(free.values())+len(unpaired)==len(images)
  types=['图表与统计','方法与示意','混合图与标注','文档与其他']
  assert set(free)<=set(types)
  ct=sum(p['modality_scope']=='CT 示例'for p in candidates)
  expected={6:len(candidates),7:len(texts),8:len(unpaired),12:len(images),13:len(matched),
            20:len({p['source']for p in candidates}),21:len({p['sha256']for p in candidates}),
            22:ct,23:len(candidates)-ct,26:sum(t['origin']=='authored' for t in texts),
            27:sum(t['origin']=='composed' for t in texts),28:len(pilots),29:len(texts)+len(pilots)}
  expected.update({i:free[k] for i,k in enumerate(types,14)})
  for i,value in expected.items():
   assert int(cells[f'{col}{i}'])==value,(col,i,value)
   assert int(cells[f'F{i}'])==int(cells[f'D{i}'])-int(cells[f'E{i}']),i

def verify(folder=BANK):
 public=folder==BANK
 src=folder/'audit'
 figs=lines(src/'figures.jsonl');pairs=lines(src/'pairs.jsonl')
 docs=lines(src/'documents.jsonl');scope=lines(src/'scope.jsonl')
 pilots=lines(src/'pilot_links.jsonl')
 F={r['id']:r for r in figs}
 expected=86 if public else 382
 focus=lines(BANK/'audit/ct_focus.jsonl')
 if public:
  from curate import selection
  import copy
  vf,vs=copy.deepcopy(figs),copy.deepcopy(scope)
  assert selection(vf,pairs,vs)==focus and vf==figs and vs==scope
  assert {p.relative_to(folder).as_posix() for p in (folder/'figures').rglob('*') if p.is_file()}=={r['path'] for r in figs if r.get('path')}
  assert len(focus)==25 and len({p['figure']for p in focus})==13
  assert all(q['modality_scope']=='CT 示例' and not q['training_eligible'] for q in focus)
  assert all((folder/x).is_file() for q in focus for x in q['input_files'])
  assert not any(r.get('path') for r in figs if r.get('collection')=='归档索引')
  check_focus_pack(focus,figs)
 assert len(F)==len(figs)==421 and len(scope)==155 and len(pairs)==140 and len(pilots)==24
 assert all(not q['direct_image']and not q['training_eligible']for q in pilots)
 assert len(set(x['sha']for x in figs if x.get('path')))==expected
 assert {s['s']for s in scope}=={'R%03d'%i for i in range(1,156)}
 assert sum(s['figs']for s in scope)==421 and sum(s['missing']for s in scope)==39
 assert len(docs)==128 and sum(bool(q['public_file'])for q in docs)==73
 for doc in docs:
  f=doc['public_file'] if public else doc['archive_path']
  if f:
   assert sha(folder/f)==doc['sha256'],f
   if f.endswith('.pdf'):assert (folder/f).read_bytes()[:5]==b'%PDF-'
   if f.endswith('.xml'):assert ET.parse(folder/f).find('body') is not None
 assert len({r['zh']for r in pairs})==len({r['en']for r in pairs})==140
 assert len({r['figure']for r in pairs})==124
 assert len({r['family']for r in pairs})==len({r['source']for r in pairs})
 assert len([r for r in pairs if r['file']])==(96 if public else 140)
 for r in figs:
  if r.get('path'):
   assert sha(folder/r['path'])==r['sha']
   if public:assert r['lic']=='CC BY 4.0'
  if r.get('published_source'):assert sha(folder/r['file'])==r['srcsha']
  assert [q['id']for q in pairs if q['figure']==r['id']]==r['pairids']
  if r['typ'] in ('CT 影像示例','体模与模拟'):assert r['pairids']
 for i,q in enumerate(pairs,1):
  f=F[q['figure']]
  assert q['id']==f'V{i:03d}' and q['source']==q['family']==f['source']
  assert q['figure_sha256']==f['sha'] and q['caption_hash']==f['caption_hash']
  assert q['status']=='待专业复核' and not q['training_eligible']
  assert re.search('[一-龥]',q['zh']) and not re.search('[一-龥]',q['en'])
  fn,n=q['draft_line'].split('#L')
  draft=rd((ROOT if public else folder)/fn).splitlines()[int(n)-1].split('|')
  assert draft==[q[k]for k in ('figure','where','topic','target','condition','state','zh','en','purpose')],q['id']
  if q.get('file'):assert sha(folder/q['file'])==q['sha256']
  if i<=12:
   assert q['where']=='ABCD'[(i-1)%4]and q['page']==10+(i-1)//4
   assert q['file'].endswith('-'+q['where']+'.png')
 if public:
  assert expand(pairs[:45],F,extra())==pairs
 assert all(q['figure']!='R008-F06' or ('张口' in q['condition'])==(q['where']in 'CD') for q in pairs)
 txt=ROOT if public else folder
 v=lines(txt/'data/v2/ct_qc_bilingual.jsonl');lin=lines(txt/'provenance/lineage.jsonl')
 assert len(lin)==len(v)==len({d['id']for d in v})==1377
 for j,(d,t)in enumerate(zip(v,lin),1):
  assert t['row']==j and not t['verified_sentence_refs'] and d['synthetic'] and all(d[k]==t[k]for k in ('id','zh','en'))
 for k in ('input_sha256','rebuilt_sha256'):
  for path,h in js(txt/'provenance/audit.json')[k].items():assert sha(txt/path)==h,path
 assert len(lines(src/'excerpts.jsonl'))==156 if public else True
 checks=Counter()
 with zipfile.ZipFile(folder/'CT_QC_ledger.xlsx')as z:
  assert z.testzip()is None
  names=[s.get('name')for s in ET.fromstring(z.read('xl/workbook.xml')).find('{*}sheets')]
  # The archived offline workbook predates the inventory sheet.
  assert (len(names)==17 and names[0]=='数据总览' and names[-1]=='伪影与对照') or (not public and len(names)==15 and names[0]=='看图入口')
  shared=[''.join(x.itertext())for x in ET.fromstring(z.read('xl/sharedStrings.xml'))]
  def get(c):
   t=c.findtext('{*}v')
   return shared[int(t)]if c.get('t')=='s' else t
  for j,name in enumerate(names,1):
   tree=ET.fromstring(z.read(f'xl/worksheets/sheet{j}.xml'))
   assert not tree.findall('.//{*}c[@t="e"]'),name
   cells={c.get('r'):get(c)for c in tree.findall('.//{*}c')}
   if name=='数据总览':check_inventory(cells,figs if public else lines(BANK/'audit/figures.jsonl'),pairs,v,pilots)
   if name=='伪影与对照':
    for n,row in enumerate(focus,2):
     assert (cells[f'A{n}'],cells[f'E{n}'],cells[f'H{n}'])==(row['id'],row['zh'],row['figure'])
   if name=='看图入口':assert [int(cells[x])for x in ['B6','D6','F6','H6','J6']]==[421,expected,39,140,0]
   if name=='图文样本':
    for n,row in enumerate(pairs,2):
     assert cells[f'A{n}']==row['id']and cells[f'C{n}']==row['figure'] and cells[f'H{n}']==row['zh']and cells[f'I{n}']==row['en']
   if name=='逐图登记':
    for n,row in enumerate(figs,2):assert cells[f'A{n}']==row['id']and cells[f'W{n}']==row.get('sha','—')
   for c in tree.findall('.//{*}c'):
    f=c.findtext('{*}f')
    if not f:continue
    assert '#REF!'not in f and get(c)!=None
    checks['formulas']+=1
    if f.startswith('HYPERLINK('):
     u=f.split('"')[1]
     if u.startswith('#'):assert u.split("'")[1] in names;checks['internal_links']+=1
     elif not u.startswith(('https://','http://')):assert (folder/u).is_file(),u;checks['local_links']+=1
  for i in range(1,5 if '伪影与对照'in names else 4):
   anchors=ET.fromstring(z.read(f'xl/drawings/drawing{i}.xml'))
   wanted=[(8,1),(8,4),(8,7)] if i==1 else [(n,1)for n,r in enumerate(pairs if i==2 else figs,1)if r.get('file' if i==2 else 'path')]
   if i==4:wanted=[(n,1)for n in range(1,len(focus)+1)]
   actual=[(int(a.findtext('{*}from/{*}row')),int(a.findtext('{*}from/{*}col')))for a in anchors]
   assert actual==wanted
   checks['embedded_previews']+=len(actual)
 result={'figures':expected,'pair_rows':len(pairs),'candidate_figures':124,'trainable':0,'text_rows':1377,**checks}
 print(folder.name,result)
 return result
if __name__=='__main__':
 if not __debug__:raise RuntimeError('Run without -O to enable all assertions')
 from two_sets import verify_two_sets
 verify_two_sets()
 verify()
 if '--offline-pack'in sys.argv:verify(ROOT/'outputs/CT_QC_v2')
