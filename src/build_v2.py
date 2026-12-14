"""Build the offline bilingual CT QC text collection. Python 3.10+, stdlib."""
from pathlib import Path
from collections import Counter
from itertools import product
import json, zipfile, hashlib, re
root=Path(__file__).resolve().parents[1]
def read(p):return (root/p).read_text(encoding='utf-8-sig').strip()
def dump(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def both(x):
    z,e=x.split('/')
    assert z and e and not re.search('[一-龥]',e),x
    return z,e
def records(p):return [json.loads(s) for s in read(p).splitlines()]
base='data/ct_artifacts_vlm_corpus.jsonl'
cfg='configs/artifact_23_to_8.json'
meta=json.loads(read(cfg))
proto={r['id']:r for r in records(base)}
obs=read('data/observations_v2.psv').splitlines()
assert len(obs)==23*8
bank={}
for i in range(0,len(obs),8):
    key,t=obs[i].split('|')
    bank[key]=(both(t),[both(x) for x in obs[i+1:i+8]])
assert set(bank)==set(proto)==set(meta['mapping'])
pairs,tasks=read('data/contexts_v2.psv').split('\n---\n')
rows=[]
def add(uid,kind,family,zh,en,pos=(),neg=(),unknown=(),grade=None,style='clinical',**more):
    keys=list(pos)+list(neg)+list(unknown)
    assert len(set(keys))==len(keys)
    views=sorted({proto[k]['evidence'] for k in keys})
    rows.append(dict(id=uid,kind=kind,family_id=family,zh=zh,en=en,positive_ids=list(pos),
        negative_ids=list(neg),uncertain_ids=list(unknown),severity=grade,style=style,
        required_evidence=views,group_ids=sorted({meta['mapping'][k] for k in keys}),
        synthetic=True,**more))
impact=[
[('仍清楚可辨','remains distinct'),('大部分可以追踪，仅少数细节受遮挡','can mostly be traced but some detail is lost'),('被遮挡，无法可靠辨认','is obscured beyond reliable recognition')],
[('仍能完整追踪','can still be followed in full'),('部分路段难以连续追踪','is difficult to follow in places'),('关键段无法追踪','cannot be followed in the critical segment')],
[('细节保存良好','retains fine detail'),('尚能定位，局部细节丢失','remains locatable with local loss of detail'),('关键细节已无法分辨','has lost essential detail')],
[('还看得清楚','is still clear'),('有几处看不太清了','is hard to see in a few places'),('关键位置已经看不清了','is no longer visible where it matters')],
[('显示完整','is fully depicted'),('局部显示受限，其他部分可辨','is partly obscured but visible elsewhere'),('显示严重受限，不能可靠评估','is too obscured to assess reliably')]]
levels=['mild','moderate','severe']
for k,((tz,te),obs) in bank.items():
    p=proto[k]
    if k=='motion_cardiac':
        tz,te='心血管目标轮廓','target cardiovascular contour'
    if k=='metal_bridge':
        tz,te='植入物间的组织分界','tissue interface between the implants'
    for j,(z,e) in enumerate(obs[:5]):
        fam=k+'-'+str(j+1)
        style='plain' if j==3 else 'clinical'
        add(fam+'-obs','observation',fam,z+'。',e+'.',[k],style=style)
        for l,level in enumerate(levels):
            iz,ie=impact[j][l]
            if k=='cupping':
                iz,ie=[('中心偏差很小，整体仍接近均匀','The center differs only slightly and overall uniformity is largely preserved'),
                       ('中心偏差明确，部分测区一致性受限','The central difference is distinct and some regions disagree'),
                       ('中心与边缘明显不一致，严重影响均匀性评估','Marked center-to-edge disagreement severely limits uniformity assessment')][l]
                tail,eng=iz,ie
            else:
                tail,eng=tz+iz,'The '+te+' '+ie
            add(fam+'-'+level,'graded',fam,z+'。'+tail+'。',e+'. '+eng+'.',[k],
                grade=level,style=style,target_zh=tz,target_en=te)
        query=[('检索符合以下表现的图像','Find images with this appearance'),
               ('查找相似的空间分布','Find a matching spatial pattern'),
               ('哪些图像呈现这种变化','Which images show this pattern'),
               ('有没有看起来像这样的例子','Are there examples that look like this'),
               ('寻找具有这一局部特征的序列','Retrieve series with this local feature')][j]
        add(fam+'-q','query',fam,query[0]+'？'+z+'。' if j in [2,3] else query[0]+'。'+z+'。',
            query[1]+('? ' if j in [2,3] else '. ')+e+'.',style=style,retrieve_ids=[k])
        rows[-1].update(required_evidence=[p['evidence']],group_ids=[p['group_draft']])
    for j,(z,e) in enumerate(obs[5:]):
        kind=['negative','uncertain'][j]
        add(k+'-'+kind,kind,k+'-'+kind,z+'。',e+'.',neg=[] if j else [k],unknown=[k] if j else [])
    for j in range(5):
        z,e=obs[j]
        z2,e2=obs[(j+2)%5]
        # Distinct views of a prototype, never interpreted as one patient.
        add(k+f'-ref-{j}','reference',k+'-'+str(j+1),
            f'{p["name_zh"]}。示例一，{z}。示例二，{z2}。',
            f'{p["name_en"]}. Example one. {e}. Example two. {e2}.',[k],
            style='teaching',related_family=k+'-'+str((j+2)%5+1))
seen=set()
for line in read('data/grades_v2.psv').splitlines():
    k,*grades=line.split('|')
    assert len(grades)==3
    for l,s in enumerate(grades):
        z,e=both(s)
        add(k+'-specific-'+levels[l],'specific',k+'-specific',z+'。',e+'.',[k],grade=levels[l],
            domain='phantom' if k=='cupping' else 'patient_pattern')
for n,line in enumerate(pairs.splitlines()):
    names,ctx=line.split('|')
    a,b=names.split()
    assert frozenset((a,b)) not in seen
    seen.add(frozenset((a,b)))
    cz,ce=both(ctx)
    for j in range(5):
        # Each description has its own evidence requirements, possibly in separate views.
        x,y=bank[a][1][j]
        u,v=bank[b][1][(j+n+1)%5]
        fam=f'mix-{a}-{b}'
        add(fam+f'-{j}','mixed',fam,f'{cz}。{x}。{u}。',f'{ce}. {y}. {v}.',
            [a,b],style='mixed',related_families=[f'{a}-{j+1}',f'{b}-{(j+n+1)%5+1}'])
noise=[
('背景平滑，未见明显颗粒','The background is smooth without conspicuous grain'),
('可见细小颗粒，颗粒本身对细节影响小','Fine grains have little impact on detail'),
('颗粒起伏使部分细节难辨','Fluctuations in grain obscure some detail'),
('粗颗粒淹没细小目标','Coarse grain overwhelms small targets')]
contrast=[
('目标与背景灰度层次分明','Target and background have clearly distinct intensities'),
('灰度差偏小，整体色调仍可区分','The intensity difference is modest but still discernible in overall tone'),
('部分边界两侧灰度接近','Intensities are similar across parts of the boundary'),
('目标和背景几乎没有可辨灰度差','Target and background have almost no discernible intensity difference')]
normal=read('data/normal_v2.psv').splitlines()
assert len(normal)==len(tasks.splitlines())
for n,line in enumerate(tasks.splitlines()):
    z,e=both(line)
    nz,ne=both(normal[n])
    add(f'normal-{n+1:02}','normal',f'quality-{n+1:02}',nz+'。目标区未见明显伪影，噪声和对比度满足本次显示要求。',
        ne+'. No obvious artifact affects the target region and noise and contrast are acceptable for this task.',
        target_zh=z,target_en=e,artifact_present=False,snr_acceptable='yes',contrast_acceptable='yes',grade='none')
    for i,j in product(range(4),repeat=2):
        nz,ne=noise[i]
        cz,ce=contrast[j]
        add(f'quality-{n+1:02}-{i}{j}','quality',f'quality-{n+1:02}',
            f'观察{z}。{nz}。{cz}。',f'Assess {e}. {ne}. {ce}.',
            target_zh=z,target_en=e,noise_impact=i,contrast_limitation=j)

for r in rows:
    r['origin']='authored' if r['kind'] in ('specific','observation','negative','uncertain') else 'composed'
    r['domain']='phantom' if 'phantom' in r['required_evidence'] else 'patient_pattern'
    if r['kind'] in ('quality','normal'):r['domain']='quality'
kinds={'normal':'目标显示正常','specific':'逐类分级','observation':'视觉描述','graded':'分级变体','negative':'困难阴性','uncertain':'证据不足','mixed':'多伪影','quality':'噪声与对比','query':'检索问句','reference':'双例原型'}
assert set(kinds)=={r['kind'] for r in rows}
for field in ['id','zh','en']:
    counts=Counter(re.sub(r'[^a-z0-9一-龥]','',r[field].lower()) for r in rows)
    assert len(counts)==len(rows),[x for x,c in counts.items() if c>1][:3]
for k in bank:
    sub=[r for r in rows if r['positive_ids']==[k]]
    assert Counter(r['severity'] for r in sub)=={None:10,'mild':6,'moderate':6,'severe':6}
    assert sum(k in r['negative_ids'] for r in rows)==sum(k in r['uncertain_ids'] for r in rows)==1
for r in rows:
    assert set(r['positive_ids']+r['negative_ids']+r['uncertain_ids']+r.get('retrieve_ids',[]))<=set(bank)
    assert not re.search(r'[一-龥]',r['en']) and re.search(r'[一-龥]',r['zh'])
    assert not any(x in r['zh']+r['en'] for x in ('�','???','None','{{'))
    assert r['severity'] in (None,'none') or len(r['positive_ids'])==1
assert {r['family_id'] for r in rows if r['kind']=='mixed'}==set('mix-'+a+'-'+b for a,b in [line.split('|')[0].split() for line in pairs.splitlines()])
def save(path,s):
    dest=root/path
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes((s.rstrip()+'\n').encode())
def out(path,data):save(path,'\n'.join(map(dump,data)))
out('data/v2/ct_qc_bilingual.jsonl',rows)
auth=[r for r in rows if r['origin']=='authored']
out('data/v2/authored.jsonl',auth)
# Contrast sets contain independent related texts. Do not treat unresolved cases as negatives.
sets=[]
for k in bank:
    sets.append(dict(id=k,prototype_zh=proto[k]['prototype_zh'],prototype_en=proto[k]['prototype_en'],
      positive=[r['id'] for r in rows if r['kind']=='observation' and r['positive_ids']==[k]],
      hard_negative=k+'-negative',abstention=k+'-uncertain',
      graded=[k+'-specific-'+level for level in levels],similar_id=proto[k]['confusable_id']))
out('data/v2/retrieval_sets.jsonl',sets)
counts=Counter(r['kind'] for r in rows)
stats=dict(rows=len(rows),authored=len(auth),counts=counts,paired_contexts=len(seen),quality_targets=len(tasks.splitlines()),
  unique_normalized_zh=len(rows),unique_normalized_en=len(rows),
  sha256=hashlib.sha256((root/'data/v2/ct_qc_bilingual.jsonl').read_bytes()).hexdigest())
save('reports/text_v2.json',json.dumps(stats,indent=2))
print(stats)
page=read('src/text_browser.html')
payload=dump(dict(rows=rows,proto=proto,meta=meta,kinds=kinds,refs=json.loads(read('data/references.json')),
    cases=records('data/qc_examples_zh.jsonl'),scales=records('data/quality_anchors_zh.jsonl')))
save('CT_QC.html',page.replace('ROW_COUNT',format(len(rows),',')).replace('/*PAYLOAD*/',payload.replace('</','<\\/')))
files=[base,cfg,'data/qc_examples_zh.jsonl','data/quality_anchors_zh.jsonl','data/references.json',
'data/contrast_pairs_zh.jsonl','data/grades_v2.psv','data/contexts_v2.psv','data/normal_v2.psv','data/observations_v2.psv',
'data/v2/ct_qc_bilingual.jsonl','data/v2/authored.jsonl','data/v2/retrieval_sets.jsonl',
'CT_QC.html','src/build_v2.py','src/text_browser.html','TEXT_V2.md','reports/text_v2.json']
with zipfile.ZipFile(root/'CT_QC_text_v0.2.zip','w',zipfile.ZIP_DEFLATED) as z:
    for path in files:z.write(root/path,path)
with zipfile.ZipFile(root/'CT_QC_text_v0.2.zip') as z:assert z.testzip() is None
