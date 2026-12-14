from pathlib import Path
import json, zipfile, html
from collections import Counter

root = Path(__file__).resolve().parents[1]
def write(path, obj):
    text = obj if isinstance(obj,str) else json.dumps(obj,ensure_ascii=False,indent=2)
    (root/path).write_text(text+'\n',encoding='utf8')
    bundle.append(path)

def lines(path, records):
    write(path,'\n'.join(json.dumps(r,ensure_ascii=False) for r in records))

bundle=['src/build_text.py','data/draft.psv']
groups=dict(metal='金属相关',motion='运动相关',beam_hardening='束硬化样阴影',ring='环状纹理',
            noise='噪声与光子不足样条纹',boundary='边缘与分辨率效应',sampling='采样与视野异常',reformat='重建平面异常')
views=dict(axial='单层可描述形态',stack='需连续层面',paired='需配对重建',protocol='需采集信息',mpr='需重建视图',phantom='限均匀体模')
refs={
'A':['Barrett & Keat · Artifacts in CT: recognition and avoidance','https://pubmed.ncbi.nlm.nih.gov/15537976/'],
'B':['Boas & Fleischmann · CT artifacts: causes and reduction techniques','https://www.openaccessjournals.com/articles/ct-artifacts-causes-and-reduction-techniques.html'],
'C':['Cardiac CT blooming artifacts','https://pmc.ncbi.nlm.nih.gov/articles/PMC9733770/'],
'M':['New artifacts introduced by CT metal artifact reduction','https://pmc.ncbi.nlm.nih.gov/articles/PMC6975108/'],
'T':['Truncated-view artifacts','https://pubmed.ncbi.nlm.nih.gov/6602518/'],
'Q':['AAPM TG 233 · CT performance evaluation','https://aapm.org/pubs/reports/detail.asp?docid=186']}
items=[]
for line in (root/'data/draft.psv').read_text(encoding='utf-8-sig').splitlines():
    i,g,z,e,v,w,geo,neg,check,conf,view,ref=line.split('|')
    items.append(dict(id=i,name_zh=z,name_en=e,visual_zh=v,visual_en=w,geometry=geo,
        prototype_zh=f'{z}。{v}形态为{geo}。',prototype_en=f'{e}. {w}',
        hard_negative_zh=neg,confusable_id=conf,review_zh=check,evidence=view,
        cot_sentence_zh=f'{v}可记录为“{z}”候选。{check}',source_ids=list(ref),status='draft'))
    items[-1]['group_draft']=g
ids={r['id']:r['name_zh'] for r in items}
assert len(ids)==len(items)==23 and set(groups)=={r['group_draft'] for r in items}
assert all(r['confusable_id'] in ids and r['confusable_id']!=r['id'] and r['evidence'] in views
           and set(r['source_ids'])<=refs.keys() and '?' not in r['visual_zh'] for r in items)
lines('data/ct_artifacts_vlm_corpus.jsonl',items)
write('configs/artifact_23_to_8.json',dict(status='proposal_only',groups=groups,
    mapping={r['id']:r['group_draft'] for r in items},evidence=views))
write('data/references.json',refs)
pairs=[]
for r in items:
    pairs.append(dict(id=r['id'],query=r['visual_zh'],positive=r['name_zh'],
                      confusable=ids[r['confusable_id']],counterexample=r['hard_negative_zh'],
                      check=r['review_zh'],evidence=r['evidence']))
lines('data/contrast_pairs_zh.jsonl',pairs)
scales={
'severity':('伪影程度',['未见明确伪影。','可见伪影，目标边界和内部细节仍清楚。','部分目标细节被遮挡，轮廓仍可追踪。','目标关键区域被遮挡，相关细节无法可靠辨认。']),
'noise_visibility':('噪声对目标显示的影响',['背景颗粒不明显。','可见颗粒，细小目标仍易辨认。','颗粒与部分目标纹理接近，细节辨认受限。','颗粒淹没目标细节，难以分辨目标与背景。']),
'contrast_visibility':('目标与背景对比',['目标和背景层次分明。','灰度差较小，目标边缘仍连续可辨。','部分边界与背景融合，仅能辨认部分轮廓。','在指定显示条件下无法区分目标与背景。']),
'edge_visibility':('目标轮廓清晰度',['轮廓锐利连续。','边缘略宽，轮廓仍可连续追踪。','部分边缘模糊或重叠，轮廓间断。','关键边缘无法定位。'])}
scale_rows=[dict(axis=k,axis_zh=z,level=n,text_zh=s) for k,(z,ss) in scales.items() for n,s in enumerate(ss)]
lines('data/quality_anchors_zh.jsonl',scale_rows)
cases=[
('牙科条纹远离目标','评估颈下段气管轮廓','口腔内金属条纹局限于舌部，关键层及邻层气管轮廓连续。','yes',['metal'],'mild','no','yes','yes','yes'),
('颗粒噪声遮挡目标','分辨肝实质低对比细节','关键层及邻层均有粗颗粒，目标细节无法分辨。未见其他明确结构性伪影。','yes',['noise'],'severe','yes','no','uncertain','no'),
('对比不足','区分目标血管与邻近组织','关键层及邻层颗粒不明显，但目标血管与周围软组织灰度接近，边界无法追踪。','no',[],'none','no','yes','no','no'),
('只有单层证据','观察主动脉边界','仅一张图可见局部弧形双线，缺少邻层和其他时相，不能确定其性质。','uncertain',[],'uncertain','uncertain','uncertain','uncertain','review'),
('有植入物但无明显条纹','观察植入物周围骨皮质','关键层及邻层可见螺钉，邻近骨皮质连续清晰，未见延伸条纹或异常暗带。','no',[],'none','no','yes','yes','yes'),
('重影遮挡目标','追踪膈顶轮廓','连续关键层膈面重复且错位，邻层也无法恢复目标轮廓。','yes',['motion'],'severe','yes','yes','uncertain','no')]
examples=[]
for n,(name,task,obs,has,types,sev,impact,snr,contrast,use) in enumerate(cases):
    examples.append(dict(example_id=f'SIM-{n+1:02}',synthetic_text=True,title=name,task=task,observation=obs,
       slots=dict(has_artifact=has,artifact_types=types,severity=sev,affects_target=impact,snr_acceptable=snr,
                  contrast_acceptable=contrast,overall_usable=use),
       summary=obs+{'yes':'就本次目标而言，显示满足要求。','no':'现有图像不足以完成本次目标评估，请人工复核。','review':'需补充邻层证据并人工复核。'}[use]))
lines('data/qc_examples_zh.jsonl',examples)
guide="""# CT 质控文本库 v0.1

本版为新编双语草案。未获得原 23 条语料及正式 8 类字典。23 条覆盖可见表现、部位亚型和重建效应，允许重叠。8 组仅供检索和讨论，不能直接当互斥标签。所有示例均为虚构文本，未使用患者数据，未经读片专家验证。

## 文件与用法

- data/ct_artifacts_vlm_corpus.jsonl 每行一个原型。优先用 prototype_zh 或 prototype_en 编码。几何描述为中文。cot_sentence_zh 为兼容旧字段的可核查证据摘要。不要把反例、核对提示拼进正向向量。
- configs/artifact_23_to_8.json 为暂定映射。group_draft 是导出快照。修改 data/draft.psv 第二列和脚本 groups 后运行 python src/build_text.py 同步导出。源表列依次为 ID、组、中文名、英文名、中英文表现、形态、反例、复核提示、易混 ID、证据类型、参考索引。
- data/contrast_pairs_zh.jsonl 给出视觉描述、候选名、易混名与反例。反例只针对当前判断。易混类型可能共存或属于上下位关系，禁止自动作为互斥负样本。同一原型的改写不可拆分用作独立评测。
- data/quality_anchors_zh.jsonl 包括伪影程度及三个暂拟显示维度，每维 0–3 由影响小到大。无证据填 uncertain，不能填 0。程度相对当前任务和目标定义。噪声和对比为主观可见度，不能替代物理 SNR、CNR。未确认业务 4×3 定义，不设自动合格阈值。
- data/qc_examples_zh.jsonl 为简化槽位样例。先明确目标，再核查关键层与邻层。snr_acceptable 仅指示例中对噪声可接受度的主观判断。affects_target 专指伪影对目标的影响。单层证据不足保留 review。
- data/references.json 为主题参考文献索引。文字独立编写，文献不代表对本分类、分级或具体例句的背书。

## 证据边界

只有 axial 组可直接作为普通单层形态描述候选，不能据此断定成因。其余应匹配 evidence 对应的输入条件。体模条目不用于患者判断。没有匹配候选时保留未知，不能强制归入最相似类别。"""
write('TEXT_README.md',guide)
page="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>CT 质控文本库</title>
<style>body{max-width:1020px;margin:auto;padding:4vw;background:#f3f6f7;color:#172e43;font:16px/1.7 system-ui}h1{font-size:36px;margin:6px 0}h2{margin-top:36px}small,b,a{color:#067065}article{break-inside:avoid;background:white;border-left:4px solid #148678;margin:14px 0;padding:18px 24px}p,h3{margin:6px 0}input,select{padding:10px;border:1px solid #aabdc6;border-radius:5px;font-size:16px;max-width:100%}em{color:#476075;font-style:normal}nav{padding:14px 0;position:sticky;top:0;background:#f3f6f7} @media print{nav{display:none}}</style>
<small>CT QC　 /　 中文 · ENGLISH　 /　 v0.1 草案</small><h1>CT 伪影与图像质量</h1>
<p>23 条视觉描述　·　8 个暂拟组　·　16 条分级用语　·　6 个虚构报告示例</p>
<p>先辨认形态，再核对证据条件。类别可重叠，反例仅针对当前判断。未经临床验证。</p>
<nav><input placeholder="搜索名称、形态或英文" aria-label="搜索" id="q"> <select id="g" aria-label="类别"><option value="">全部类别</option>"""
page+=''.join(f'<option value="{k}">{v}</option>' for k,v in groups.items())+'</select> <span id="count">23 条</span>　<a href="#quality">分级与样例</a></nav>'
for n,r in enumerate(items,1):
    page+=f"""<article data-group="{r['group_draft']}"><small>{n:02}　{groups[r['group_draft']]}　·　{views[r['evidence']]}　·　{r['geometry']}</small>
<h3>{r['name_zh']}　<em>{r['name_en']}</em></h3><p>{r['visual_zh']}</p><em>{r['visual_en']}</em>
<p><b>反例或疑点　</b>{r['hard_negative_zh']}</p><p><b>核对　</b>{r['review_zh']}</p>
<small>易混项　{ids[r['confusable_id']]}　 /　 文献　{' · '.join(r['source_ids'])}</small></article>"""
page+='<h2 id="quality">分级用语草案</h2>0–3 由影响小到大。证据不足标 uncertain。主观观察不能替代 SNR 测量。'
for z,ss in scales.values():
    page+=f'<article><h3>{z}</h3>'+''.join(f'<p>{n}　{s}</p>' for n,s in enumerate(ss))+'</article>'
page+='<h2>报告示例 · 虚构文本</h2>'
for r in examples:
    page+=f"""<article><small>{r['example_id']}　{r['task']}</small><h3>{r['title']}</h3>{r['summary']}<p><b>可用性　{r['slots']['overall_usable']}</b></p></article>"""
page+='<h2>主题参考</h2>'+''.join(f'<p>{k}　<a href="{url}">{html.escape(title)}</a></p>' for k,(title,url) in refs.items())
page+="""<script>
const q=document.querySelector('#q'),g=document.querySelector('#g');
function filter(){let n=0;for(let a of document.querySelectorAll('[data-group]')){
a.hidden=(g.value&&a.dataset.group!==g.value)||!a.textContent.toLowerCase().includes(q.value.trim().toLowerCase());if(!a.hidden)n++}
document.getElementById('count').textContent=n+' 条'}
q.oninput=g.onchange=filter</script></html>"""
write('CT_QC.html',page)
for path in bundle:
    if path.endswith('jsonl'):
        print(path,len([json.loads(s) for s in (root/path).read_text(encoding='utf8').splitlines()]))
with zipfile.ZipFile(root/'CT_QC_text_v0.1.zip','w',zipfile.ZIP_DEFLATED) as z:
    for path in bundle:z.write(root/path,path)
with zipfile.ZipFile(root/'CT_QC_text_v0.1.zip') as z:
    assert z.testzip() is None
print(Counter(r['evidence'] for r in items))

