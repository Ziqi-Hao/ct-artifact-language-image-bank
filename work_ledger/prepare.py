from quotes import *
from collections import defaultdict,Counter
from html import escape as esc
import shutil,zipfile
def jsonl(rel):return [json.loads(x)for x in (root/rel).read_text(encoding='utf-8-sig').splitlines() if x.strip()]
def digest(s):return hashlib.sha256(s.encode('utf8')).hexdigest()
def sn(i):return label(i)
def tn(i,b=False):return f'X{i:03d}'+('B' if b else 'A')
def link(u,t):return {'u':u,'t':t} if u else '—'
def build():
 with zipfile.ZipFile(root/'CT_QC_sources.zip')as z:
  for r in z.namelist():
   if r.endswith('.url') or not (root/r).is_file():continue
   (out/r).parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(root/r,out/r)
 (out/'audit').mkdir(exist_ok=True);(out/'read').mkdir(exist_ok=True)
 for d in ['src/build_text.py','src/audit_data.py','TEXT_README.md']:
  shutil.copyfile(root/d,out/d)
 evs=js(root/'provenance/evidence_8.json')
 pilots=jsonl('provenance/pilot_24.jsonl');v2=jsonl('data/v2/ct_qc_bilingual.jsonl');lin=jsonl('provenance/lineage.jsonl')
 name={q['id']:q['name_zh'] for q in jsonl('data/ct_artifacts_vlm_corpus.jsonl')}
 ed={e['id']:e for e in evs}
 assert len(lin)==len(v2)==len({d['id']for d in lin})==1377
 byid={v['id']:v for v in lin}
 related=defaultdict(list)
 for e in evs:related[e['ref_id']].append(e['id'])
 dat={k:[]for k in ['sources','quotes','pilot','v2','inputs','missing','files','attempts','rules']}
 src,qs,pi,vs,inp,miss,files,attempts,rules=dat.values()
 records=[]; alllogs=[]; readlist=[]
 usage=Counter(n for v in lin for n in v['prototype_topic_refs'])
 sug=Counter(n for v in lin for n in v['suggested_review_refs'])
 summ=[];logno=0
 for a in refs:
  i=a['id'];sid=sn(i);q=get(i);qd=[q];rids=related[i];isart=a in articles
  pm=ids.get(str(i),{});pmid=pm.get('pmid','');pmc=pm.get('pmc','')
  if not pmc.startswith('PMC'):pmc=''
  if i==47:
   quote='typical streaks in the axial image'
   assert quote in pg(root/'books/47_IAEA_Full.pdf',316)
   qd.append(dict(q,quote=quote,loc='PDF 第 316 页，印刷页 289，图 11.25 下方正文'))
  if isart:
   log=js(apath(i));fl=sorted(log['files'],key=lambda x:x['file']);alllogs.append(log)
   assert len(fl)==len(set(x['file']for x in fl))
   for j,(url,st)in enumerate(log['attempts'],1):
    logno+=1
    ok=any(f['url']==url and st==200 for f in fl)
    result='对应文件已入库' if ok else '书目信息查询' if ('api.openalex.org' in url or 'list-type' in url)else ('未采纳此响应' if st==200 else '未取得文件')
    attempts.append([sid,j,str(st),result,url])
   for f in fl:f['rel']='papers/'+f['file']
   if i==138:fl=sorted(fl,key=lambda x:x['file'].endswith('.pdf'))
   ispre=i in (136,149)
   if not fl:state='缺全文'
   elif ispre:state='PDF 预印本'
   else:state={'.txt':'网页正文','.pdf':'PDF 正文','.xml':'XML 正文'}[Path(fl[0]['file']).suffix]
   group='论文'
  else:
   group='书籍' if a['type']=='书籍' else '报告与标准'
   fl=[];log={}
   if i in book:
    f=book[i];fl=[dict(file=f['filename'],rel='books/'+f['filename'],pages=f['pages'],sha=f['sha256'],url=f['source'])]
    state='试读本' if f['type']=='sample'else '全本 PDF'
   else:state='在线目录'
  mainpath=fl[0]['rel']if fl else ''
  if state=='XML 正文':
   doc=ET.parse(out/mainpath);body=doc.find('body');assert len(''.join(body.itertext()))>800
   ps=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>body{margin:auto;max-width:48em;padding:4vw;font:18px/1.7 Georgia;color:#153149}a{color:#08756f}h1{line-height:1.25}aside{padding:1em;background:#eff7f7;font:15px/1.6 system-ui}</style>',f'<a href="../index.html">← 目录</a><h1>{esc(a["title"])}</h1><aside>{sid} · XML 文字阅读版。图表、公式和参考文献请核对 <a href="../{mainpath}">原始 XML</a> 或 <a href="{esc(a["url"])}">源站</a>。</aside>']
   for sec in [doc.find('front/article-meta/abstract'),body]:
    if sec is None:continue
    for x in sec.iter():
     if x.tag not in ('title','p'):continue
     tag='h2' if x.tag=='title' else 'p';ps.append(f'<{tag}>'+esc(plain(''.join(x.itertext())))+f'</{tag}>')
   mainpath='read/'+sid+'.html';(out/mainpath).write_text('\n'.join(ps)+'</html>',encoding='utf8')
  for f in fl:
   p=out/f['rel'];assert sha(p)==f['sha']
   what={'txt':'网页正文文本，图表回源','xml':'JATS 正文及元数据','pdf':state}[p.suffix[1:]]
   if i==138 and p.suffix=='.pdf':what='Research Square 预印本，题名不同'
   if p.suffix=='.pdf':
    with fitz.open(p) as d:
     assert len(d)==f['pages']
     if isart:
      text=normt(' '.join(d[j].get_text() for j in range(min(len(d),3))))
      assert (a['doi'] and normt(a['doi'])in text) or normt(a['title'])[:40] in text or i==136
   elif p.suffix=='.xml':
    t=ET.parse(p);assert len(''.join(t.find('body').itertext()))>800
    front=normt(''.join(t.find('front').itertext()))
    assert (a['doi'] and normt(a['doi']) in front)or normt(a['title'])[:40]in front
    mid=t.findtext('front/article-meta/article-id[@pub-id-type="manuscript-id"]')
    if mid:what='作者稿 XML · '+mid
   files.append([sid,link(f['rel'],'打开'),what,f['rel'],f.get('pages'),p.stat().st_size,f['sha'],f['url']])
  vnote={136:'arXiv 2604.13021，题名与期刊版有差异，按作者和研究内容关联。',149:'arXiv 2009.05128，需与会议发表版对读。',23:'机构库 PDF。',106:'机构库 PDF，含期刊 DOI。',125:'TU/e 机构库 PDF。',2:'网页正文转纯文本，图表请回源查看。',58:'补充材料已排除，网页正文转纯文本。',48:'仅目录，未取得书内正文。'}.get(i,'')
  if state=='XML 正文':vnote='作者稿 XML，附正文阅读版。'
  if i==138:vnote='以 NIHMS2154622 作者稿为准。附题名不同的 Research Square 预印本 PDF，摘要有差异。'
  if state=='缺全文':
   statuses=[x[1] for x in log['attempts']]
   reason='未取得可验证的全文文件'
   if 401 in statuses or 403 in statuses:reason='有入口返回 401/403，未取到全文'
   elif 429 in statuses:reason='请求受限，未取到可核验全文'
   elif 200 in statuses:reason='返回题录、网页等，未确认有全文'
   if i==43:reason='期刊下载页要求安全验证'
   if i==7 or i==36:reason='可核对在线段落，全文文件未取到'
   if i==30:reason='机构库文件接口返回 401'
   oa=log.get('oa_status')
   nexturl=('https://pmc.ncbi.nlm.nih.gov/articles/'+pmc+'/' if pmc else next((e[0]or e[1] for e in log.get('oa',[]) if (e[0] or e[1])and 'dx.doi' not in (e[0] or e[1])),None) or ('https://doi.org/'+a['doi'] if a.get('doi') else a['url']))
   nexturl=re.sub(r'^http:','https:',nexturl)
   tier='开放线索' if pmc or oa in ('green','gold','hybrid','bronze','diamond')else '其他入口'
   nextstep='查看机构库或期刊公开版' if tier=='开放线索' else '经图书馆或作者获取'
   if i==43:nextstep='到期刊官网完成人工验证'
   miss.append([sid,a['label'],tier,reason,link(nexturl,'再查全文'),nextstep,'待补',None,None,None,a['title'],a.get('doi')or '—',nexturl,oa or '无记录'])
   vnote=reason
  if not vnote:vnote={'XML 正文':'保留原始 JATS，附正文阅读版。','试读本':'仅用于核对可见页。','全本 PDF':'机构发布版。'}.get(state,'文件核对通过，具体引文需复核。')
  path='records/'+sid+'.txt';rq=[]
  for j,qq in enumerate(qd):
   xid=tn(i,bool(j));ek=rids[j]if rids else ''
   e=ed.get(ek,{})
   purpose=e.get('concept')or a['application']
   if i==47 and not j:purpose='比较厚层与薄层下同一目标的表观大小和密度。'
   boundary=e.get('limit') or ('仅用于找章节或核对术语，不能引用未取得的正文。' if '目录'in qq['scope'] or '试读'in qq['scope'] else '短摘供定位。拟用法需回看研究对象、条件和全文。')
   qid=digest(qq['quote'])
   qs.append([xid,sid,qq['quote'],qq['scope'],qq['loc'],link(qq['url'],'查原文'),link(qq['local'],'本地对照'),purpose,ek or '—',boundary,'待复核',None,None,None,qq['url'],qq['local']or '—',qid])
   rq.append(dict(qq,id=xid,purpose=purpose,boundary=boundary,event=ek,sha256=qid))
  use=('试点 '+'、'.join(rids) if rids else '')+(' · 'if rids and usage[i]else '')+('原型主题' if usage[i] else '')
  use=use or ('后补复核候选' if sug[i] else '储备参考')
  src.append([sid,a['label'],group,state,link(mainpath,'读正文' if state!='试读本' else '看试读'),link(a['url'],'原始入口'),'/'.join(k['id']for k in rq),use,a['application'],a['topic'],a['title'],a['year'],a['type'],a['venue'],' / '.join(a['authors']),a.get('doi')or a.get('isbn')or '—',pmid or '—',pmc or '—',a['url'],a['read_at'],usage[i],sug[i],len(rids)*3,vnote,link(path,'查看卡片'),mainpath or '—'])
  rec=dict(id=sid,source=a,pmid=pmid,pmc=pmc,state=state,files=fl,excerpts=rq,use=use,actual_topic_links=usage[i],later_review_candidates=sug[i],version_note=vnote)
  records.append(rec)
  lines=[sid+'  |  '+a['title'],str(a['year'])+'  '+a['venue'],' / '.join(a['authors']),a.get('doi')or a.get('isbn')or '',a['url'],'获取状态  '+state+'  '+vnote,'记录批次  2026-12-13','项目用途  '+a['application'],'实际关联  '+use,'原型主题关联 %s 条，候选复核 %s 条。均未确认为逐句引文。'%(usage[i],sug[i])]
  for ex in rq:lines.extend(['',ex['id']+' · '+ex['scope']+' · '+ex['loc'],ex['quote'],ex['url'],'项目解读  '+ex['purpose'],'限制  '+ex['boundary'],'短摘 SHA-256  '+ex['sha256']])
  for f in fl:lines+=['',f['rel'],f['url'],'文件 SHA-256  '+f['sha']]
  (out/path).write_text('\n'.join(lines)+'\n',encoding='utf-8-sig')
  readlist.append((sid,a,group,state,mainpath,path,fl))
 return locals()
