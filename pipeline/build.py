"""Create the public research bank from a verified original local release.
Python 3.10+; no network access. Never overwrites an existing differing binary.
"""
import csv, hashlib, json, re, shutil, sys, html
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'outputs/CT_QC_visual'
BANK=ROOT/'bank'
WORK=ROOT/'work_ledger'
def rd(p):return p.read_text(encoding='utf-8-sig')
def lines(p):return [json.loads(t) for t in rd(p).splitlines() if t.strip()]
def save(p,t):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(t.encode('utf8'))
def dump(o):return json.dumps(o,ensure_ascii=False,separators=(',',':'))
def rows(path,items):save(path,''.join(dump(q)+'\n'for q in items))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sha_text(s):return hashlib.sha256(s.encode('utf-8')).hexdigest()
def js(p):return json.loads(rd(p))
def include(rel,h):
 p=SOURCE/rel;dst=BANK/rel
 if not p.is_file()or sha(p)!=h:raise ValueError(rel)
 if dst.exists() and sha(dst)!=h:raise FileExistsError(dst)
 dst.parent.mkdir(exist_ok=True,parents=True)
 if not dst.exists():shutil.copyfile(p,dst)
def bank_license(i):return 'https://creativecommons.org/licenses/by/4.0/'
ACL={34,35,151,152,153,154,155}
pdf_by={21,23,87,138,141}
third_party={11,148}
non_slice={'R008-F01','R010-F01','R021-F03','R063-F01','R064-F01','R071-F01','R097-F04','R106-F01','R106-F02','R106-F04'}
mixed={'R021-F04','R021-F05','R031-F05','R071-F02','R117-F01','R128-F01','R128-F05','R128-F09','R128-F11','R131-F01'}
def tag(r):
 if r['id'] in non_slice:return '定位像、热图或装置'
 if r['id'] in mixed:return '图组或带标注结果'
 if r['id']=='R080-F11':return '实测重建示例'
 if r['typ']=='体模与模拟':return '体模、模拟或合成'
 if r['typ']=='CT 影像示例':return 'CT 示例'
 return r['typ']
def extra():
 keys=('figure','where','topic','target','condition','state','zh','en','purpose')
 return [dict(zip(keys,x,strict=True))for x in csv.reader(rd(ROOT/'pipeline/extra.psv').splitlines(),delimiter='|')]
def expand(initial,figs,add):
 # Use stable IDs V001–V045 and append one statement per unpaired target figure.
 current=[dict(r)for r in initial]
 targets={r['id'] for r in figs.values() if r['typ'] in ['体模与模拟','CT 影像示例'] and r.get('archive_path')}
 need=targets-{r['figure']for r in initial}
 assert len(need)==len(add) and need==set(r['figure']for r in add)
 for i,d in enumerate(add,1):
  f=figs[d['figure']]
  current.append(dict(d,id=f'V{45+i:03d}',source=f['source'],file=f['archive_path'],scope='整图定位',family=f['source'],status='待专业复核',training_eligible=False,origin='AI 按论文图注及图面整理',source_loc=f['loc'],license=f['lic'],caption_file=f['caption_file'],figure_sha256=f['sha'],sha256=f['sha']))
 for k,t in enumerate(current,1):
  f=figs[t['figure']];assert f['sha']==t['figure_sha256'] and f['source']==t['source']
  t['license']=f['lic'];t['archive_file']=t.get('archive_file',t['file'])
  # A human-facing panel pointer is required even when no crop is distributed.
  if not f.get('path'):t['file']=None
  t['draft_line']=('work_ledger/pairs.psv#L'+str(k) if k<=45 else 'pipeline/extra.psv#L'+str(k-45))
  t['source_url']=f['pageurl'];t['modality_scope']=tag(f);t['availability']=f['availability']
  t['evidence_kind']='figure_caption_and_panel';t['automatic_label']=False
  t['doi']=f['doi'];t['panel_label']=f['lab'];t['caption_hash']=f['caption_hash']
  t['review_note']='完整图组与正文必须一并核对，面板间比较不得转换为单幅临床标签。'
  if t['figure']=='R008-F04':t['review_note']='目标为活动舌。未证明左侧舌缘中段的具体状态。'
  if t['figure']=='R008-F06':t['review_note']='A、B 为常规扫描，C、D 为张口扫描。'
  if tag(f)in ['定位像、热图或装置','图组或带标注结果']:t['review_note']='需按面板分离定位、标注、装置、投影或算法输出，不作为原始断面。'
  t['training_eligible']=False
 return current
def main():
 from curate import selection, UNPAIRED
 v={a:lines(SOURCE/'audit'/(b+'.jsonl')) for a,b in [('rs','figures'),('pairs','pairs'),('scope','scope'),('pm','pilot_links')]}
 cat=js(SOURCE/'audit/catalog.json')
 refs={r['id']:r for r in cat};F={r['id']:r for r in v['rs']};fm=[];paths=set();attrs=[]
 valid={int(q['source'][1:])for q in F.values()if q.get('lic')=='CC BY 4.0'}|ACL|pdf_by
 allowed=valid-third_party
 for a in cat:
  source=a['source'];i=source['id'];s=a['id']
  reason=('另有第三方署名，整篇保留来源索引'if i in third_party else '仅登记原址及哈希，未纳入公开文件集')
  for f in a['files']:
   pub=i in allowed and (i!=138 or f['file'].endswith('.pdf'))
   if pub:include(f['rel'],f['sha']);paths.add(f['rel'])
   fm.append(dict(source=s,archive_path=f['rel'],public_file=f['rel']if pub else None,sha256=f['sha'],url=f['url'],pages=f.get('pages'),label=source['label'],title=source['title'],version='Research Square 预印本' if i==138 and pub else a['state'],policy='CC BY 4.0' if pub else reason))
  if i in allowed and a['files']:
   details='https://aclanthology.org/faq/copyright/' if i in ACL else next(x['url'] for x in a['files'] if i!=138 or x['file'].endswith('.pdf'))
   authors=', '.join(source['authors'])
   attrs.append(f"### {s}　{source['title']}\n\n{authors} ({source['year']}). {source['venue']}. [书目]({source['url']}) · [许可依据]({details}) · [CC BY 4.0]({bank_license(i)})\n")
   if i==138:attrs.append('公开文件仅为 Research Square 预印本，论文作者稿图号另存，不混配。\n')
 paired={p['figure'] for p in v['pairs']}|{p['figure'] for p in extra()}
 for r in F.values():
  i=int(r['source'][1:]);s=r['source'];k=r['id']
  r['archive_path']=r.get('path')
  r['pairids']=[]
  if i in allowed and r.get('path'):
   if k in paired or k in UNPAIRED:
    include(r['path'],r['sha']);paths.add(r['path'])
   r['lic']='CC BY 4.0';r['licenseurl']=bank_license(i);r['availability']='仓库有图'
  elif r.get('path'):
   r['path']=None;r['why']='第三方署名另核' if i in third_party else '原件保留在本地资料包，仓库提供出处及哈希。'
   r['availability']='仅本地有图'
  else:r['availability']='尚缺图件'
  r['published_source']=r['file'] if r['file'] in paths else None
  r['modality_scope']=tag(r)
  if not r.get('path'):
   # Do not distribute full captions for a source outside the redistribution set.
   r['caption']='';r['displaycap']='见原资料的 '+r['lab']+'。';r['caption_label']='回源定位'
  if not r.get('path') and r.get('archive_path'):r['evid']='仅存索引'
 v['pairs']=expand(v['pairs'],F,extra())
 for p in v['pairs']:
  r=F[p['figure']];r['pairids'].append(p['id']);r['topic']=p['topic']
  if p.get('file') and p['file'].startswith('panels/'):include(p['file'],p['sha256']);paths.add(p['file'])
 for r in F.values():
  if r['pairids']:r['use']='、'.join(dict.fromkeys(q['purpose']for q in v['pairs']if q['figure']==r['id']))+'。按论文图注核对条件。'
 for row in v['scope']:
  sr=[r for r in F.values()if r['source']==row['s']]
  row['matched']=sum(len(r['pairids'])for r in sr);row['archive_local']=row['local'];row['public']=sum(bool(r.get('path'))for r in sr)
  row['local_only']=row['archive_local']-row['public']
  row['notes']=row['notes'].replace('按当前正文件名及图号收录','按来源和图号登记')
  if row['local_only']:row['notes']='图件保留在本地资料包，仅发布出处、定位和校验值。'
 rows(BANK/'audit/ct_focus.jsonl',selection(v['rs'],v['pairs'],v['scope']))
 for name,arr in [('figures',v['rs']),('pairs',v['pairs']),('pilot_links',v['pm']),('scope',v['scope']),('documents',fm)]:
  rows(BANK/'audit'/(name+'.jsonl'),arr)
 save(BANK/'ATTRIBUTION.md','# 署名与材料范围\n\n以文件名首段 R 编号匹配原作者和论文。保留原作署名和第三方声明，不表示原作者认可本项目。PMC 与期刊图件按下载字节保存。PDF 图区按坐标提取整图，R008 的 12 张面板保留原字母，Excel 另生成缩略图。项目中文和英文说明均为新编草稿。每个文件的来源网址、修改方式、版本与 SHA-256 在 audit 中。对单独标明的第三方材料需另行确认。\n\n'+'\n'.join(attrs))
 rows(BANK/'audit/excerpts.jsonl',[dict(source=a['id'],**{k:v for k,v in q.items()if k!='i'})for a in cat for q in a['excerpts']])
 # Historical lookup attempts contain only source URLs and response codes.
 save(BANK/'audit/downloads.json',rd(SOURCE/'audit/downloads.json'))
 for a in cat:
  src=SOURCE/'records'/(a['id']+'.txt');save(BANK/'records'/src.name,'采集快照，文件路径指向原资料包。仓库内可用文件见 audit/documents.jsonl 和 audit/figures.jsonl。\\n'.replace('\\n','\n')+rd(src))
 print('docs',len(fm),len(paths),len({d['source']for d in fm if d['public_file']}),Counter(p['availability']for p in v['pairs']),Counter(r['availability']for r in F.values()))
 if (WORK/'figwork').is_dir():
  save(WORK/'figwork/public.json',dump(v))
if __name__=='__main__':main()
