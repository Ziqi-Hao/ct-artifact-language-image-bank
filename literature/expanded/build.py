from pathlib import Path
from collections import Counter
import json, re, zipfile
p=Path(__file__).resolve().parent
def read(name): return (p/name).read_text(encoding='utf-8-sig').strip()
def load(name):return json.loads(read(name))
def put(name,s): (p/name).write_bytes((s.strip()+'\n').encode('utf8'))
def dump(a):return json.dumps(a,ensure_ascii=False,indent=2)
data=load('../references.json')
mapping=load('../mapping_23.json')
for d in data:
 d['role']='原型主题参考' if d['corpus_v01'] else '前次补充'
 d['relevant_classes']=d.get('relevant_classes',[])
for key in mapping:mapping[key]['expanded_refs']=[]
pm=load('selected.json')
acl=load('acl.json')
queries=load('search.json')
table={18*j+i:(k,m) for j,(k,v) in enumerate(queries.items())for i,m in enumerate(v['ids'],1)}
for i,m in enumerate(["12123149","19435614","29888070","37720336","38316659","33936406","42813998"],271):table[i]=('术语、标注与否定',m)
for i,k in enumerate(["D19-1410","2021.emnlp-main.552","2020.emnlp-main.365","D18-1187","2021.naacl-main.416"],278):table[i]=('句向量与事实核对',k)
focus={48,88,201,206,217,219,220,228,273,278,279,280,281,282}
for row in read('annotation.psv').splitlines():
 n,label,note,keys=row.split('|')
 n=int(n)
 topic,m=table[n]
 idx=len(data)+1
 if n>=278:
  rec=acl[m].copy()
  rec.update(url='https://aclanthology.org/'+m+'/',type='会议论文',entry='ACL 全文')
 else:
  rec=pm[m].copy()
  rec.update(url='https://pubmed.ncbi.nlm.nih.gov/'+m+'/',type='期刊论文',entry='PubMed 题录')
  if 'ErratumIn' in rec['pubtypes']: note+=' PubMed 标有勘误，请先核对更正。'
 if rec.get('pmc'):
  rec['pmc_url']='https://pmc.ncbi.nlm.nih.gov/articles/'+rec['pmc']+'/'
 rec['year']=int(rec['year'])
 rec['title']=rec['title'].rstrip('.')
 rec.update(topic=topic,id=idx,role='本次扩展',priority=None,label=label,application=note,
  relevant_classes=keys.split(),corpus_v01=False,read_at=('摘要或方法线索' if n in focus else '按题名与书目筛选，待精读'),screen_index=n)
 for k in keys.split():mapping[k]['expanded_refs'].append(idx)
 data.append(rec)
assert len(data)==len({d['title'].lower().strip('.') for d in data})==155
assert len({d['doi'].lower() for d in data if d['doi']})==sum(bool(d['doi']) for d in data)
assert all(d['id']==i and d['authors'] and d['url'].startswith('https://') for i,d in enumerate(data,1))
put('references_155.json',dump(data))
put('topics_23.json',dump(mapping))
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

put('CT_QC_155.ris','\n\n'.join(map(ris,data)))
assert read('CT_QC_155.ris').count('ER  -')==155
lines=['# CT 伪影语料 · 全部 155 项参考资料','',
'2026-12-13　共 147 篇论文、5 本书、3 份报告或规范。原编号 1–51 保留。6 项为旧版主题参考，另外 149 项用于日后复核。没有逐句溯源关系。','',
'## 筛选范围','',
'本次增加 104 篇。以 PubMed 的 15 组定向检索为主，每组按相关度取最多 18 条，排除原书目重复、无关成像领域、单独勘误和明显偏离任务的条目，保留 92 篇。另补 7 篇 PubMed 方法论文和 5 篇 ACL Anthology 论文。检索式和命中 ID 见 search.json。受检索上限和发表时点影响，不能视为系统综述或完整证据分级。','',
'新增条目的中文短题与复核建议是项目笔记。大多数为题录初筛，未依据题名推定论文实验证实了某条语料。列有勘误者须同时阅读更正。PubMed 链接不保证可下载全文。','',
'## 23 个类别的查阅索引','']
for key,rec in mapping.items():
 ids=rec['refs']+rec['expanded_refs']
 lines+=['- **'+rec['name']+'**　'+'、'.join('['+str(i)+']('+data[i-1]['url']+')' for i in ids)+'。'+rec['question']]
for r in data:
 n=r['id']
 if n in (1,52):lines+=['','## '+('前次 51 项' if n==1 else '本次新增 104 项')]
 who=r['authors'][0].split(',')[0]+(' 等' if len(r['authors'])>1 else '')
 dd=' · [DOI](https://doi.org/'+r['doi']+')' if r['doi'] else ''
 if r.get('pmc_url'):dd+=' · [PMC 入口]('+r['pmc_url']+')'
 lines+=['',f"### {n:03}　{r['label']}",'',f"[{r['title']}]({r['url']}){dd}",'',f"{who} · {r['year']} · {r['venue']} · {r['role']} · {r['read_at']}",'',r['application']]
put('全部文献.md','\n'.join(lines))
s=read('../template.html').replace('43 篇论文','147 篇论文').replace('CT 伪影、图像质量与图文检索','CT 质控与语料 · 155 项参考资料').replace('先读这 12 项','优先 12 项')
s=s.replace('const topics=',"const roles=['原型主题参考','前次补充','本次扩展'];const topics=").replace('...new Set(data.map(r=>r.topic))','...roles,...new Set(data.map(r=>r.topic))').replace('r.topic===topics[i]','(r.topic===topics[i]||r.role===topics[i])')
s=s.replace('position:sticky;top:14px;','position:sticky;top:14px;max-height:94vh;overflow:auto;').replace('aside{position:static}','aside{position:static;max-height:none}')
s=s.replace('c.refs.includes(r.id)','[...c.refs,...c.expanded_refs].includes(r.id)').replace('c.refs.indexOf(r.id)','[...c.refs,...c.expanded_refs].indexOf(r.id)').replace('esc(r.read_at)','esc(r.role)+" · "+esc(r.read_at)').replace("active=0","active=1").replace("r.priority||100+r.id","r.id")
s=s.replace('项目定向书目，含 v0.1 的 6 项参考资料。','项目定向书目。旧版有 6 项类别级主题参考，其余 149 项为后补阅读。新增条目主要按题录初筛。').replace('选择一个细类','选择一个细类')
s=s.replace("+(r.doi?href", "+(r.pmc_url?href(r.pmc_url,'PMC ↗'):'')+(r.doi?href").replace('test(r.entry):','test(r.entry)||r.pmc_url:')
put('文献库.html',s.replace('/*DATA*/',dump(dict(data=data,mapping=mapping)).replace('</','<\\/')))
print(Counter(d['type'] for d in data),len({d['doi'] for d in data if d['doi']}))
print([(r['screen_index'],r['id']) for r in data[51:] if r['screen_index'] in focus])

