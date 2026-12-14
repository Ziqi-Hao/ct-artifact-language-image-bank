"""Trace all v0.2 texts without modifying the published files. Standard library only."""
from pathlib import Path
from collections import Counter, defaultdict
from tempfile import TemporaryDirectory
import hashlib,json,shutil,subprocess,sys
root=Path(__file__).resolve().parents[1]
out=root/'provenance'
out.mkdir(exist_ok=True)
def read(s):return (root/s).read_text(encoding='utf-8-sig').strip()
def lines(s):return read(s).splitlines()
def records(s):return [json.loads(t) for t in lines(s)]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(d):return json.dumps(d,ensure_ascii=False,indent=2)
def save(n,s):(out/n).write_bytes((s.rstrip()+'\n').encode('utf8'))
obs='data/observations_v2.psv'
grades='data/grades_v2.psv'
contexts='data/contexts_v2.psv'
normal='data/normal_v2.psv'
proto='data/ct_artifacts_vlm_corpus.jsonl'
code='src/build_v2.py'
corpus='data/v2/ct_qc_bilingual.jsonl'
inputs=[code,obs,grades,contexts,normal,proto,'src/text_browser.html','configs/artifact_23_to_8.json',
        'data/qc_examples_zh.jsonl','data/quality_anchors_zh.jsonl','data/references.json','data/contrast_pairs_zh.jsonl','TEXT_V2.md']
# Only execute our local script on copies. No downloads or changes to the original corpus.
with TemporaryDirectory() as directory:
 tmp=Path(directory)
 for f in inputs:
  (tmp/f).parent.mkdir(parents=True,exist_ok=True)
  shutil.copyfile(root/f,tmp/f)
 subprocess.run([sys.executable,'-X','utf8',str(tmp/code)],cwd=tmp,stdout=subprocess.PIPE,check=True)
 files=[corpus,'data/v2/authored.jsonl','data/v2/retrieval_sets.jsonl']
 rebuilt={f:sha(tmp/f) for f in files}
 assert all((root/f).read_bytes()==(tmp/f).read_bytes() for f in files)
protos={r['id']:r for r in records(proto)}
prno={k:i+1 for i,k in enumerate(protos)}
baseids={'A':1,'B':2,'C':11,'M':7,'T':13,'Q':49}
catalog=json.loads(read('literature/expanded/references_155.json'))
index=json.loads(read('literature/expanded/topics_23.json'))
base={k:[baseids[s] for s in v['source_ids']] for k,v in protos.items()}
table=lines(obs)
heads={table[i].split('|')[0]:i+1 for i in range(0,len(table),8)}
gs={x.split('|')[0]:i for i,x in enumerate(lines(grades),1)}
ctx=lines(contexts)
sep=ctx.index('---')
pairs={tuple(x.split('|')[0].split()):i+1 for i,x in enumerate(ctx[:sep])}
rows=records(corpus)
byid={r['id']:r for r in rows}
assert len(rows)==len(byid)==1377
code_lines=lines(code)
def line(prefix):
 hits=[i+1 for i,l in enumerate(code_lines) if l.strip().startswith(prefix)]
 assert len(hits)==1,(prefix,hits)
 return hits[0]
def pos(path,i,col=None):return path+'#L'+str(i)+(' · 第'+str(col)+'列' if col else '')
def loc(starts,j=0):return pos(code,line(starts)+j)
def obsrow(fam):
 k,j=fam.rsplit('-',1)
 return heads[k]+int(j)
def both(text,r):
 z,e=text.split('/')
 assert z in r['zh'] and e in r['en'], (r['id'],text)
def allkeys(r):return r['positive_ids']+r['negative_ids']+r['uncertain_ids']+r.get('retrieve_ids',[])
reused=Counter()
trace=[]
for no,r in enumerate(rows,1):
 ident=r['id'];fam=r['family_id'];kind=r['kind'];ks=allkeys(r);k=ks[0] if ks else None
 parents=[];sources=[];rules=[]
 mood=['mild','moderate','severe']
 if kind in ['observation','negative','uncertain']:
  i=obsrow(fam) if kind=='observation' else heads[k]+(6 if kind=='negative' else 7)
  both(table[i-1],r)
  sources.append(pos(obs,i));rules.append(loc('add(fam+\'-obs' if kind=='observation' else 'add(k+\'-\'+kind'))
  why='AI 双语观察底稿' if kind=='observation' else ('AI 定向阴性底稿' if kind=='negative' else 'AI 证据不足底稿')
 elif kind=='specific':
  c=mood.index(r['severity'])+2
  both(lines(grades)[gs[k]-1].split('|')[c-1],r)
  sources.append(pos(grades,gs[k],c));rules.append(loc("add(k+'-specific-"))
  why='AI 单独编写的程度句，按轻中重选择第 2 至 4 列'
 elif kind=='normal' or kind=='quality':
  i=int(fam.split('-')[-1])
  sources.append(pos(contexts,sep+1+i));both(ctx[sep+i],r if kind=='quality' else {'zh':r['target_zh'],'en':r['target_en']})
  if kind=='normal':
   sources.append(pos(normal,i));both(lines(normal)[i-1],r)
   rules.append(loc("add(f'normal-"))
   why='目标对应的正常显示句＋固定可接受度结语。结语是预设假定'
  else:
   rules.extend([loc('noise=[',1+r['noise_impact']),loc('contrast=[',1+r['contrast_limitation']),loc("add(f'quality-")])
   why='目标＋噪声短句 '+str(r['noise_impact'])+'＋对比短句 '+str(r['contrast_limitation'])+'。两项为独立枚举'
 else:
  fs=r['related_families'] if kind=='mixed' else [fam]+([r['related_family']] if kind=='reference' else [])
  for f in fs:
   name=f+'-obs'
   parents.append(name);reused[name]+=1
   both(table[obsrow(f)-1],r)
   sources.append(pos(obs,obsrow(f)))
  j=int(fs[0].split('-')[-1])-1
  if kind=='graded':
   if k=='cupping':rules.append(loc('iz,ie=[',mood.index(r['severity'])))
   elif k in ['motion_cardiac','metal_bridge']:rules.append(loc("if k=='"+k+"':",1))
   else:sources.append(pos(obs,heads[k],2))
   if k!='cupping':rules.append(loc('impact=[',j+1))
   rules.append(loc("add(fam+'-'+level"))
   why='观察句＋预定程度的影响短语。目标由配置指定，未测量'
  elif kind=='query':
   rules.extend([loc('query=[',j),loc("add(fam+'-q'")])
   why='检索提问前缀＋原观察句。不得与对应的原句分别用作盲测与候选'
  elif kind=='reference':
   sources.append(pos(proto,prno[k]));rules.append(loc("add(k+f'-ref-"))
   why='类名＋同类两条观察句，第二条按循环偏移 2 选取'
  elif kind=='mixed':
   i=pairs[tuple(ks)];sources.append(pos(contexts,i));both(ctx[i-1].split('|')[1],r)
   rules.extend([loc('u,v=bank'),loc("add(fam+f'-{j}'")])
   why='AI 设定场景类型的模拟组合，实际由程序拼接两条观察句。不能证明同层共现'
  else:raise ValueError(kind)
 refs=sorted({n for key in ks for n in base[key]})
 proposals=list(dict.fromkeys(i for key in ks for i in index[key]['refs']+index[key]['expanded_refs'] if i not in refs))
 if not ks:proposals=[22,24,25,26,49,125,128]
 trace.append(dict(id=ident,row=no,kind=kind,origin=r['origin'],class_ids=ks,zh=r['zh'],en=r['en'],
  inputs=sources,rules=rules,parent_text_ids=parents,method=why,prototype_topic_refs=refs,
  suggested_review_refs=proposals,verified_sentence_refs=[],review='pending',synthetic=True))
# Count dependencies including exact parent reuse and declared family membership.
leaders={t['id']:t['id'] for t in trace}
def find(x):
 while x!=leaders[x]:
  leaders[x]=leaders[leaders[x]]
  x=leaders[x]
 return x
first={}
for t in trace:
 ident=t['id'];fam=byid[ident]['family_id']
 for par in [first.setdefault(fam,ident)]+t['parent_text_ids']:leaders[find(ident)]=find(par)
for t in trace:t['dependency_component']=find(t['id'])
components=Counter(t['dependency_component']for t in trace)
stats=dict(rebuilt_sha256=rebuilt,input_sha256={k:sha(root/k)for k in inputs},count=len(rows),kinds=Counter(r['kind']for r in rows),
 origin=Counter(r['origin']for r in rows),topic_ref_counts=Counter(n for v in base.values()for n in v),
 direct_sentence_evidence=0,original_obs=len(reused),parent_links=sum(reused.values()),
 derivatives_per_observation=dict(min=min(reused.values()),max=max(reused.values())),components=len(components),largest_component=max(components.values()))
assert all(1<=i<=len(catalog)for t in trace for i in t['suggested_review_refs']+t['prototype_topic_refs'])
save('lineage.jsonl','\n'.join(json.dumps(t,ensure_ascii=False) for t in trace))
save('audit.json',dump(stats))
print({k:v for k,v in stats.items() if k!='input_sha256'})
raw=lines('provenance/试点底稿.psv')
assert len(raw)==32
pilot=[];cards=[];preview=['# v0.3 证据定位试点 · 8 组 24 条','',
'每组只有一个判定问题。yes、no 和 uncertain 均针对该问题。每组三个场景是 AI 原创建例，不能从论文推断其实际发生，也没有影像验证。全部标为待复核。','']
for j in range(0,len(raw),4):
 key,ref,locator,concept,question,need,bound=raw[j].split('|')
 r=catalog[int(ref)-1]
 card=dict(id='E%02d'%(j//4+1),category=key,ref_id=int(ref),url=r['url'],locator=locator,concept=concept,question=question,condition=need,limit=bound,review='pending')
 cards.append(card)
 preview +=[f"## {card['id']}　{question}",'',f"[{ref} · {r['label']}]({r['url']})　{locator}",'',concept+bound,'']
 for step,label in enumerate(['yes','no','uncertain'],1):
  z,e=raw[j+step].split('|')
  row=dict(id=card['id']+'-'+label,case_family=card['id'],question=question,answer=label,zh=z,en=e,
    evidence_ref=int(ref),evidence_locator=locator,source_scope='concept_only',source_line=j+step+1,
    synthetic=True,clinical_review='pending',training_eligible=False,authoring='AI_draft')
  pilot.append(row);preview.extend([f'**{label}**　{z}', '',e,''])
assert len(set(r['zh'] for r in pilot))==len(set(r['en']for r in pilot))==24
save('pilot_24.jsonl','\n'.join(json.dumps(t,ensure_ascii=False)for t in pilot))
save('evidence_8.json',dump(cards))
save('试点对照.md','\n'.join(preview))
save('逐句溯源.html',read('provenance/template.html').replace('/*DATA*/',json.dumps(dict(rows=trace,refs=[dict(label=d['label'],url=d['url'])for d in catalog],names={k:v['name_zh']for k,v in protos.items()}),ensure_ascii=False).replace('</','<\\/')))

