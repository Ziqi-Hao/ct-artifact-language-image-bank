from pathlib import Path
from html import unescape
import json,re,zipfile
p=Path(__file__).resolve().parent
def raw(name):return (p/name).read_text(encoding='utf-8-sig').strip()
def put(name,s): (p/name).write_bytes((s.strip()+'\n').encode())
def dump(x):return json.dumps(x,ensure_ascii=False,indent=2)
def clean(x):return ' '.join(unescape(re.sub('<[^>]+>','',x)).split())
items={}
for n,(doi,d) in enumerate(json.loads(raw('crossref_meta.json')).items(),1):
    kind={'book-chapter':'会议论文','proceedings-article':'会议论文','journal-article':'期刊论文'}[d['type']]
    if n in [34,35]:kind='会议论文'
    authors=[(a['family']+', '+a.get('given','')).rstrip(', ') for a in d['author']]
    items[n]=dict(id=n,authors=authors,title=clean(d['title'][0]),venue=clean(d['container-title'][0]),
        doi=d['DOI'],year=(d.get('published-print') or d['published'])['date-parts'][0][0],type=kind,
        volume=d['volume'],issue=d['issue'],pages=d['page'] or d['article-number'])
for row in raw('additional.psv').splitlines():
    n,kind,year,authors,title,venue,isbn=row.split('|')
    items[int(n)]=dict(id=int(n),authors=authors.split('/'),title=title,venue=venue,year=int(year),type=kind,isbn=isbn,doi='')
items[43].update(volume='13',issue='3',pages='1-8')
priorities=[22,8,36,7,24,34,42,45,1,19,26,39]
for row in raw('reading.psv').splitlines():
    n,topic,zh,loc,note,url=row.split('|')
    n=int(n)
    if url.isdigit():url='https://pubmed.ncbi.nlm.nih.gov/'+url+'/'
    if url.startswith('PMC'):url='https://pmc.ncbi.nlm.nih.gov/articles/'+url+'/'
    if 'pubmed.' in url:access='PubMed 摘要'
    elif 'pmc.ncbi' in url:access='PMC 全文'
    elif url.endswith('.pdf'):access='公开 PDF'
    elif n in (44,45,46,48):access='图书目录'
    elif n in (2,20,21,26,31,33,34,35):access='在线全文'
    else:access='出版页面'
    items[n].update(topic=topic,label=zh,read_at=loc,application=note,url=url,entry=access,
        priority=priorities.index(n)+1 if n in priorities else None,corpus_v01=n in (1,2,7,11,13,49),
        language='中文' if n in [43,44,45,46,51] else 'English')
protos={d['id']:d['name_zh'] for d in map(json.loads,raw('../data/ct_artifacts_vlm_corpus.jsonl').splitlines())}
mapping={}
for row in raw('topics.psv').splitlines():
    k,ids,question=row.split('|')
    mapping[k]=dict(name=protos[k],refs=list(map(int,ids.split())),question=question)
    for i in mapping[k]['refs']:items[i].setdefault('relevant_classes',[]).append(k)
assert len(protos)==len(mapping)==23 and set(mapping)==set(protos)
assert len(items)==len({d['url'] for d in items.values()})==51
assert len({d['doi'].lower() for d in items.values() if d['doi']})==42
assert all(d['url'].startswith('https://') and d['title'] and d['authors'] and d['read_at'] for d in items.values())
assert all(s.lower() in items[i]['title'].lower() for i,s in [(1,'Recognition'),(7,'Unintended'),(8,'mouth'),(18,'Fast scanning'),(19,'Transformer'),(22,'IQAGPT'),(24,'MIQAS'),(29,'chest'),(30,'Structured'),(34,'RadGraph'),(36,'Carotid'),(37,'Tongue'),(42,'negation')])
data=list(items.values())
put('references.json',dump(data))
put('mapping_23.json',dump(mapping))
def ris(d):
    ty={'期刊论文':'JOUR','会议论文':'CPAPER','书籍':'BOOK','行业标准':'STAND','技术报告':'RPRT'}[d['type']]
    fields=[('TY',ty),('TI',d['title'])]+[('AU',a) for a in d['authors']]
    fields += [('PY',d['year']),('JO' if ty=='JOUR' else 'T2' if ty=='CPAPER' else 'PB',d['venue']),
        ('VL',d.get('volume')),('IS',d.get('issue')),('SN',d.get('isbn')),('DO',d['doi']),('UR',d['url'])]
    if d.get('pages'):
        pages=re.split(r'[-–]',str(d['pages']),maxsplit=1)
        fields.append(('SP',pages[0]))
        if len(pages)>1:fields.append(('EP',pages[1]))
    fields.extend([('KW','CT QC'),('KW',d['topic']),('N1','项目阅读建议 · '+d['read_at']+'。'+d['application'])])
    return '\n'.join(f'{k}  - {v}' for k,v in fields if v)+'\nER  -'
put('CT_QC.ris','\n\n'.join(map(ris,data)))
assert raw('CT_QC.ris').count('ER  -')==51
def link(i):
    d=items[i]
    return f"[{i:02d} · {d['label']}]({d['url']})"
intro="""# CT 质控与双语语料阅读地图

整理于 2026-12-13。面向 CT_QC v0.2 的定向阅读清单。43 篇论文、5 本书及 3 份技术报告或标准，含 v0.1 的 6 项基础资料。独立浏览页为 CT_QC_reading.html，文献管理器可导入 CT_QC.ris。

阅读优先级按当前文本任务排序。书籍页码按所列版本目录，论文核对范围包括摘要、可检索正文、图表或出版记录，未逐篇通读。42 条 DOI 的书目信息经 Crossref 交叉核对。入口描述所链接的页面，不代表阅读、转载或训练许可。这里只整理书目和原创笔记，未打包论文或教材原文。

## 先解决四个标注问题

1. **有伪影和不能完成任务分别判断。** 先看 [Bae 表 1](https://pmc.ncbi.nlm.nih.gov/articles/PMC7971535/) 与 [ACR MIQAS](https://pubmed.ncbi.nlm.nih.gov/41379064/)。保留原始量表、分数方向和目标结构，避免简单相加。示例为“牙冠条纹覆盖舌缘。对本次颈下段气管观察没有遮挡”。
2. **区分无、未知与不适用。** 见 [Wayer 图 2](https://pmc.ncbi.nlm.nih.gov/articles/PMC6975108/) 和 [IQAGPT 的 CT-IQA 小节](https://pmc.ncbi.nlm.nih.gov/articles/PMC11300764/)。缺少常规重建时，校正图上的暗带是否为新增应记未知。没有对应病灶时，病灶显著性可以不适用。
3. **相似形态要保留不同证据。** 对照 [Johnson 的颈部 CTA 方法](https://pmc.ncbi.nlm.nih.gov/articles/PMC8051452/)。只说“横向条纹”信息不够。附上静脉、双肩或金属的空间关系，并单独记录是否遮挡目标。
4. **检查否定的作用范围。** 借鉴 [RadGraph-XL](https://aclanthology.org/2024.findings-acl.765/) 和 [NegBench](https://openaccess.thecvf.com/content/CVPR2025/papers/Alhamoud_Vision-Language_Models_Do_Not_Understand_Negation_CVPR_2025_paper.pdf)。让“有螺钉，未见条纹”“有条纹，未遮挡目标”“条纹遮挡目标”作为三个独立语义状态。

## 优先阅读
"""
parts=[intro]+[f"{ix}. {link(i)}　{items[i]['read_at']}" for ix,i in enumerate(priorities,1)]
parts+=['','## 23 类查阅索引','','每项列出相关读物，并提出一次语料复核问题。索引并不表示原作者采用这 23 类。','']
for k,d in mapping.items():
    parts.extend([f"### {d['name']}　`{k}`",'',d['question'],'',' · '.join(link(i) for i in d['refs']),''])
for topic in dict.fromkeys(d['topic'] for d in data):
    parts.append('## '+topic+'\n')
    for d in data:
        if d['topic']!=topic:continue
        who=d['authors'][0].split(',')[0]+(' 等' if len(d['authors'])>1 else '')
        doi=' · [DOI](https://doi.org/'+d['doi']+')' if d['doi'] else ''
        parts.extend([f"### {d['id']:02}　{d['label']}",'',f"[{d['title']}]({d['url']})　{who}，{d['year']}，{d['venue']} · {d['entry']}{doi}",'',f"**{d['read_at']}**　{d['application']}",''])
put('阅读指南.md','\n'.join(parts))
payload=dump(dict(data=data,mapping=mapping)).replace('</','<\\/')
put('CT_QC_reading.html',raw('template.html').replace('/*DATA*/',payload))
files=['阅读指南.md','CT_QC_reading.html','CT_QC.ris','references.json','mapping_23.json']
with zipfile.ZipFile(p/'CT_QC_reading.zip','w',zipfile.ZIP_DEFLATED) as z:
    for f in files:z.write(p/f,f)
with zipfile.ZipFile(p/'CT_QC_reading.zip') as z:assert z.testzip() is None
print('Verified',len(data),'entries and',len(mapping),'classes')

