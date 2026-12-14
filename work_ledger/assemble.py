from prepare import *
from collections import Counter
t=build()
globals().update({k:v for k,v in t.items() if k not in ('t','label','js','q')})
def pickline(s):
 f,r=s.split('#L');m=re.match(r'(\d+)(?: · 第(\d+)列)?$',r);assert m,s
 n=int(m[1]);raw=(out/f).read_text(encoding='utf-8-sig').splitlines()[n-1]
 value=raw
 if m[2]:value=raw.split('|')[int(m[2])-1]
 if f.endswith('.jsonl'):
  p=json.loads(raw);value=p['name_zh']+' / '+p['name_en']
 return f,n,value,raw
purpose={
'observation':('观察句','检索候选与双语对齐。标明表现和方位。'),
'graded':('组合分级','对比同一观察的轻中重描述，测试程度排序。'),
'query':('检索问题','测试同义检索。隔离与候选复用的母句。'),
'negative':('定向阴性','测试否定范围，避免把局部阴性扩展成全图阴性。'),
'uncertain':('证据不足','测试能否保留不确定性，避免强行二分类。'),
'reference':('类内参照','类原型检索和术语对齐，勿作独立病例。'),
'specific':('独立分级','交叉检查程度词与任务受限程度。'),
'mixed':('多类组合','探索多标签检索和混淆，不能推断真实共现。'),
'normal':('正常对照','检查误报，正常可用性为设定条件。'),
'quality':('质量组合','分别测试噪声与对比度对目标显示的影响。')}
cat=Counter(v['kind']for v in lin)
def keyloc(loc):
 f,n,v,r=pickline(loc);return f,n,loc
allin=Counter(loc for v in lin for loc in v['inputs'])
part={}
for ix,loc in enumerate(sorted(allin,key=keyloc),1):
 f,n,v,r=pickline(loc);key=f'B{ix:03d}';part[loc]=key
 typ={'observations_v2.psv':'观察或目标','grades_v2.psv':'独立分级','normal_v2.psv':'正常对照','contexts_v2.psv':'目标或场景','ct_artifacts_vlm_corpus.jsonl':'类别名称'}[Path(f).name]
 inp.append([key,typ,v,allin[loc],loc,link(f,'开源文件'),digest(r),f])
for j,(k,(desc,use)) in enumerate(purpose.items(),1):
 xx=next(v for v in lin if v['kind']==k)
 rules.append([desc,cat[k],k,xx['method'] if k!='quality' else '目标 + 4 档噪声 + 4 档对比度限制，按笛卡尔积遍历。',use,xx['id'],xx['zh'],'\n'.join(xx['rules'])])
for n,(a,v) in enumerate(zip(lin,v2),1):
 assert n==a['row']and all(v[k]==a[k]for k in ('zh','en','id','kind','origin','synthetic')) and v['synthetic'] and not a['verified_sentence_refs']
 assert all(y in byid for y in a['parent_text_ids'])
 for line in a['rules']:pickline(line)
 typ,why=purpose[a['kind']]
 signs=[]
 for k,kzh in [('positive_ids','阳性'),('negative_ids','阴性'),('uncertain_ids','不确定'),('retrieve_ids','检索')]:
  if v.get(k):signs.append(kzh+' · '+'、'.join(name[p]for p in v[k]))
 if v['kind']=='quality':signs.append('噪声影响 '+str(v['noise_impact'])+' / 对比受限 '+str(v['contrast_limitation']))
 if v['kind']=='normal':signs.append('正常对照')
 sev={None:'—','none':'无','mild':'轻','moderate':'中','severe':'重'}[v['severity']]
 vs.append([a['id'],typ,a['zh'],'、'.join(part[x]for x in a['inputs']),'AI 底稿'if a['origin']=='authored'else '程序组合',a['method'],why,'\n'.join(signs)or '—',sev,a['en'],'\n'.join(a['parent_text_ids'])or '—','\n'.join(a['inputs']),'\n'.join(a['rules']),' '.join(sn(r)for r in a['prototype_topic_refs'])or '—',' '.join(sn(r)for r in a['suggested_review_refs'])or '—','未建立',v['family_id'],a['dependency_component'],' / '.join(v.get('required_evidence',[]))or '—',{'quality':'质量设定','patient_pattern':'患者表现模拟','phantom':'体模模拟'}[v['domain']],n,'待复核',None,None,None,','.join(a['class_ids'])or '—'])
for j,a in enumerate(pilots,1):
 ek=a['case_family'];e=ed[ek];sid=sn(e['ref_id']);xid=tn(e['ref_id'],ek=='E07')
 item=next(x for x in qs if x[0]==xid)
 assert a['evidence_ref']==e['ref_id'] and a['synthetic'] and not a['training_eligible'] and a['zh'] in pickline('provenance/试点底稿.psv#L'+str(a['source_line']))[3]
 pi.append([a['id'],sid,xid,a['question'],{'yes':'是','no':'否','uncertain':'不确定'}[a['answer']],a['zh'],e['concept'],e['limit'],a['en'],name[e['category']],e['locator'],'provenance/试点底稿.psv#L'+str(a['source_line']),f'provenance/pilot_24.jsonl#L{j}','同一问题三种回答，用于否定范围与证据不足的对照测试。','暂不入训','待复核',None,None,None])
assert len(qs)==len(set(r[0]for r in qs))==156 and len(pi)==24
assert set(a[0] for a in src)==set(x[1]for x in qs)
assert len(files)==len(list(papers.iterdir()))+len(book)
def htmlref(u,t):return '<a href="'+esc(u,quote=True)+'">'+esc(t)+'</a>'
c=Counter(x[3] for x in src)
html=['''<!doctype html><html lang="zh-CN"><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>CT 伪影文献与语料索引</title><style>body{font:16px/1.6 "Microsoft Yahei",sans-serif;color:#1b3449;background:#eef4f6;margin:0}main{max-width:1180px;margin:auto;padding:24px}h1{margin:0}h2{margin:0;font-size:17px}a{color:#016968;text-underline-offset:4px}aside{background:#11334a;color:#fff;padding:22px;border-radius:9px}aside a{color:#89ebe1;margin-right:18px}nav{position:sticky;top:0;display:flex;flex-wrap:wrap;gap:10px;align-items:center;background:#eef4f6;padding:14px 0}input,select{min-width:140px;padding:10px;border:1px solid #b3c5d1;border-radius:5px;font-size:16px}input{flex:1}section{background:white;border-left:4px solid #067876;padding:14px 18px;margin:10px 0}section.miss{border-color:#cd9135}small{color:#546879}p{margin:5px 0}b{color:#006759}</style><main><aside><h1>CT 伪影文献与语料索引</h1>''',f'<p>2026-12-13　|　155 项来源 · 147 篇论文 · {147-len(miss)} 篇有正文（含预印本） · {len(miss)} 篇待补。卡片记录短摘和用途。</p>',
 htmlref('CT_QC_ledger.xlsx','生产台账')+htmlref('provenance/逐句溯源.html','旧语料逐句查询')+htmlref('语料生成与扩充计划.md','生成计划')+htmlref('使用说明.txt','核查说明')+'</aside><nav><input id="q" placeholder="输入编号、作者、题名、用途或 DOI"><select id="s"><option value="">全部获取状态</option>'+''.join(f'<option>{x}</option>'for x in c)+'</select><span id="n">155 项</span></nav>']
for sid,a,group,state,mainpath,path,fl in readlist:
 cls=' class="miss"'if not mainpath else ''
 links=[]
 if mainpath:links.append(htmlref(mainpath,'打开试读' if state=='试读本' else '本地阅读'))
 links+=[htmlref(f['rel'],'原始 '+f['rel'].split('.')[-1].upper())for f in fl if f['rel']!=mainpath]
 links.extend([htmlref(path,'摘录卡片'),htmlref(a['url'],'原始入口')])
 if a.get('doi'):links.append(htmlref('https://doi.org/'+a['doi'],'DOI'))
 html.append(f'<section{cls} id="{sid}" data-k="{state}" data-extra="{esc(str(a["authors"])+str(a.get("doi","")),quote=True)}"><h2>{sid}　{esc(a["label"])}　·　{state}</h2><small>{a["year"]}　{esc(a["title"])}</small><p>{esc(a["application"])}</p>'+'　'.join(links)+'</section>')
html.append('''</main><script>const q=document.getElementById('q'),s=document.getElementById('s');function run(){let c=0;document.querySelectorAll('section').forEach(a=>{a.hidden=(s.value&&s.value!==a.dataset.k)||!(a.textContent+" "+a.dataset.extra).toLowerCase().includes(q.value.trim().toLowerCase());if(!a.hidden)c++});document.getElementById('n').textContent=c+' 项'}q.oninput=s.onchange=run</script></html>''')
(out/'index.html').write_text('\n'.join(html),encoding='utf8')
write(out/'audit/catalog.json',records);write(out/'audit/downloads.json',alllogs)
for k,d in dat.items():print(k,len(d),len(d[0]));assert all(len(q)==len(d[0])for q in d)
write(base/'dataset.json',dat)
print(c,Counter(q[2]for q in miss),len(related),sum(len(x)for x in related.values()))
print('matched',sum(bool(x['local'])for q in records for x in q['excerpts']))
print('size',max(len(v[14])for v in vs),max(len(v[2])for v in inp))
