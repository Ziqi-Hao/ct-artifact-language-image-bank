from fig_collect import *
import base64,zipfile,shutil
from html.parser import HTMLParser
v=js(figroot/'visual.json')
rs,pairs,pm,sc=[v[k]for k in ['rs','pairs','pm','scope']]
thumbs=js(figroot/'thumbs.json')
figs={q['id']:q for q in rs}
tests=Counter()
assert len(rs)==len(figs)==421 and len(sc)==155 and len(pm)==24 and len(pairs)==45
assert len({q['sha'] for q in rs if q.get('path')})==382
assert len({q['source']for q in rs if q.get('path')})==67
assert len({q['source']for q in pairs})==19
assert sum(a['matched'] for a in sc)==45
assert not any(t['direct_image'] or t['training_eligible']for t in pm)
for x in pairs:
 r=figs[x['figure']]
 assert r['path'] and r['source']==x['source'] and x['id']in r['pairids'] and r['sha']==x['figure_sha256']
 assert x['sha256']==sha(new/x['file']) and not x['training_eligible']
 assert x['zh'] and x['en']
 tests['candidate_links']+=1
for x in rs:
 assert (new/x['caption_file']).exists()and (new/x['file']).exists()
 assert sha(new/x['file'])==x['srcsha']
 if not x.get('path'):assert x.get('why');continue
 p=new/x['path']
 with Image.open(p)as im:assert im.size==(x['w'],x['h']);im.verify()
 assert x['sha']==sha(p)
 tests['unique_figures']+=1
for p in ['figures','panels']:
 assert set(str(path.relative_to(new)).replace('\\','/')for path in (new/p).iterdir())==set(x for x in thumbs if x.startswith(p+'/'))
for f in js(new/'audit/catalog.json'):
 for row in f['files']:assert row['sha']==sha(new/row['rel']);tests['source_files']+=1
for k in ['input_sha256','rebuilt_sha256']:
 for path,dg in js(new/'provenance/audit.json')[k].items():assert sha(new/path)==dg
for name in ('figures','pairs','pilot_links','scope'):
 for t in (new/'audit'/(name+'.jsonl')).read_text(encoding='utf8').splitlines():json.loads(t)
book=new/'CT_QC_ledger.xlsx'
with zipfile.ZipFile(book) as z:
 assert z.testzip()is None
 shnames=[s.get('name')for s in ET.fromstring(z.read('xl/workbook.xml')).find('{*}sheets')]
 assert len(shnames)==15
 shared=[''.join(x.itertext())for x in ET.fromstring(z.read('xl/sharedStrings.xml'))]
 def value(c):
  t=c.findtext('{*}v')
  return shared[int(t)]if c.get('t')=='s' else t
 for i,t in enumerate(shnames,1):
  tree=ET.fromstring(z.read(f'xl/worksheets/sheet{i}.xml'))
  assert not tree.findall('.//{*}c[@t="e"]'),t
  cells={c.get('r'):value(c) for c in tree.findall('.//{*}c')}
  if i==1:assert [int(cells[x])for x in ['B6','D6','F6','H6','J6']]==[421,382,39,45,0]
  if 2<=i<=5:
   source=[pairs,rs,pm,sc][i-2]
   for j,r in enumerate(source,2):
    assert cells[f'A{j}']==r.get('id',r.get('s'))
    if i==2:assert cells[f'C{j}']==r['figure'] and cells[f'H{j}']==r['zh'] and cells[f'I{j}']==r['en']
    if i==3:assert cells[f'E{j}']==r['source'] and cells[f'W{j}']==r.get('sha','—')
  if i>=7:
   key=['sources','quotes','pilot','v2','inputs','rules','missing','files','attempts'][i-7]
   old=js(base/'dataset.json')[key]
   for n,row in enumerate(old,2):
    for m,expected in enumerate(row):
     if isinstance(expected,dict):expected=expected['t']
     if expected==None:continue
     assert cells.get(chr(65+m)+str(n))==str(expected),(i,n,m)
     tests['text_ledger_values_matched']+=1
  for c in tree.findall('.//{*}c'):
   f=c.findtext('{*}f')
   if not f:continue
   assert '#REF!' not in f and value(c) is not None
   tests['formulas']+=1
   if f.startswith('HYPERLINK('):
    dest=f.split('"')[1]
    if dest.startswith('#'):
     assert dest.split("'")[1]in shnames;tests['internal_links']+=1
    elif not dest.startswith(('https://','http://')):assert (new/dest).is_file(),dest;tests['local_links']+=1
 for k in range(1,4):
  rootd=ET.fromstring(z.read(f'xl/drawings/drawing{k}.xml'))
  tbl={r.get('Id'):r.get('Target').lstrip('/')for r in ET.fromstring(z.read(f'xl/drawings/_rels/drawing{k}.xml.rels'))}
  assert len(rootd)==[3,45,382][k-1]
  for a in rootd:
   col=int(a.findtext('{*}from/{*}col'));row=int(a.findtext('{*}from/{*}row'))
   if k==1:key='figures/R008-F0'+str(4+(col-1)//3)+'.jpg'
   elif k==2:key=pairs[row-1]['file']
   else:key=rs[row-1]['path']
   img=tbl[a.find('.//{*}blip').get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed')]
   assert z.read(img)==base64.b64decode(thumbs[key][2].split(',')[1]),(k,key)
   tests['thumbnail_rows_verified']+=1
print('verified',tests)
(new/'使用说明.txt').write_text("""CT 伪影图文生产台账　2026-12-13
先将整个压缩包解压。用浏览器打开 gallery.html 查看图片和双语描述，或双击 CT_QC_ledger.xlsx 进入看图入口。Excel 的 430 个缩略图位置包括首页、图文样本和逐图登记中重复出现的图片。蓝色链接可追溯，单独复制 Excel 后仍能看缩略图。原图、PDF 和本地跳转需要保留同级目录。

一　用 R008 查一次
在图库选择 R008 牙科对照，打开 R008-F04。点击 A、B、C、D 看各面板和置顶说明，点击整图检查位置。也可直接打开 gallery.html#R008-F04。
X008A 是表 1 评分定义的短摘，E02 是当初独立编写的试点问题。它们保留在原文短摘和试点对照表。新增 V001 至 V004 来自同一论文图 4 的图注与图面。请勿用图 4 证明原试点中的具体左侧舌缘位置。
R008 图 4–6 的 12 个面板取自原始 PDF 第 10–12 页。每幅按印刷排版在中线分成四块，保留面板字母。图 6 的条件顺序与前两幅不同。来源为 Bae 等 2021 年 PLOS ONE 论文，DOI 10.1371/journal.pone.0248696，文章标注 CC BY 4.0，https://creativecommons.org/licenses/by/4.0/ 。这里只做页面图区提取和缩略显示，不合成病例影像。
其他 33 条按整图或指定面板组定位。同组关系保留在“面板”和“成像条件”两列。对比描述常依赖另一幅图，必须回看整图。图像为排版后的文献示例，无法用来恢复原始 HU、采集协议或未给出的相邻层面。

二　统计口径
取图范围覆盖原 155 项来源。147 篇论文中，原台账已取得 71 篇不同版本的正文。本版从 65 篇论文及 2 项教材或报告中取得整图。R047 和 R050 仅取与试点相关图页。其他书籍、规范、报告和外部补充材料未全量抽取。R136 本地预印本未检出编号图。
登记的 421 条图件按来源与版本分开计数。382 幅整图均有文件，其中 308 幅来自 PMC 存储的期刊图件，4 幅来自期刊网页，70 幅为原有 PDF 页面图区。另存 R008 子图 12 个，不重复加入 382。39 条有图注缺图。R002 的 10 个原图链接返回非图片网页，另 29 幅是作者稿目录未提供的图片。R138 的作者稿 9 个图号与预印本 8 个图号独立，不能互相替代。
图件 ID 的 F 编号是来源内登记序号。扩展图、未编号图和教材图要逐一核对原图号列。P 表示 R138 预印本。取图范围的有图列统计图件，配对描述列统计句子。按整图主要内容初分 CT 示例、模拟或体模、统计、方法、混合标注等类别，整图可能同时含多个面板。分类仅用于筛选，不能充当金标准。
图注开头用于定位。部分来源仅保留短摘，未编号图可能没有独立图注。XML 可按文件与节点 ID 查原文。PDF 页码为文件顺序页，自动匹配以图注开头为线索，存在差异时以原图号和源文件为准。图片哈希按完整文件计算。图注哈希按取自 XML、网页或 PDF 的原始提取文本计算，含空白规范化，不等于可见短摘的哈希。

三　复核流程
在图文样本按来源号查原图、原图号和面板。依次核对部位、显示条件、目标状态、否定范围、中英文含义和版权。原图、文字与用途分别审查。仅对符合条件的记录在浅黄色区域填写审核状态、人员、日期及修改缘由。另存新版本保留原始记录。带图表按固定行嵌入缩略图，不要单独排序图行。请在离线图库搜索或在取图范围中筛选。含图表的编号跳转以初始行序为准。
V001–V045 涵盖 19 个来源的 29 幅整图，均为 AI 按文献图注和图面编写的双语候选，未通过临床复核。对照、阴性、体模及模拟场景不互换。24 条早期试点只登记相关图或证据缺口，逐句直接配对为 0。原有 1,377 条仍是文本合成语料。未添加临床真值。数据切分时应按来源、患者和原图家族分组并排查跨版本重复。
许可线索来自文献声明，不能替代单幅图件的授权核对。可能存在第三方署名、非商业用途或禁止演绎等条件。材料按本地研究查证整理，公开传播、二次加工或训练前须逐项确认可用范围。

四　机器可读文件
audit/figures.jsonl　每个图号的来源、版本、图注、取图方法、文件哈希、尺寸及用途。box 和 clip_points 使用 PDF 页面左上角为原点的点坐标。
audit/pairs.jsonl　45 条双语候选。file 为对应面板或整图，where 为面板定位，figure 为父图，family 为防止拆分泄漏的保守来源组。training_eligible 均为 false。
audit/pilot_links.jsonl　24 条旧试点的同源图、参考图与不能直接配对的原因。
audit/scope.jsonl　155 项逐来源覆盖范围。图件 URL 和原始文件 URL 保留在审计记录中。
audit/visual_checks.json　新工作簿、缩略图和离线图库的检查记录。原文字台账说明.txt 和 audit/checks.json 保留上一版的统计口径。SHA256SUMS.txt 覆盖整个新资料包，清单自身除外。
""",encoding='utf-8-sig')
write(new/'audit/visual_checks.json',dict(batch='2026-12-13',sheets=shnames,checks=dict(tests),categories=Counter(q['typ']for q in rs),gallery=js(figroot/'webok.json'),training_eligible_count=0))
class Check(HTMLParser):
 def handle_starttag(self,tag,attrs):
  if tag!='a':return
  href=dict(attrs).get('href','')
  if href.startswith(('https://','http://','#')):return
  target=href.split('#')[0]
  assert (new/target).is_file(),href
  if href.startswith('gallery.html#'):assert href.split('#')[1]in figs
for h in ['index.html','gallery.html']:
 Check().feed((new/h).read_text(encoding='utf8'))
m=new/'SHA256SUMS.txt'
def allfiles():return sorted([p for p in new.rglob('*')if p.is_file()])
m.write_text(''.join(f'{sha(p)}  {p.relative_to(new).as_posix()}\n'for p in allfiles() if p!=m),encoding='utf8')
bundle=new.parent/'CT_QC_visual.zip'
with zipfile.ZipFile(bundle,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5)as z:
 for p in allfiles():
  z.write(p,arcname=new.name+'/'+p.relative_to(new).as_posix(),compress_type=zipfile.ZIP_STORED if p.suffix in ['.pdf','.xlsx','.jpg','.png'] else zipfile.ZIP_DEFLATED)
with zipfile.ZipFile(bundle)as z:
 assert z.testzip()==None and len(z.namelist())==len(allfiles())
 for row in m.read_text(encoding='utf8').splitlines():
  dg,f=row.split('  ',1);assert hashlib.sha256(z.read(new.name+'/'+f)).hexdigest()==dg
 print('zip ok',len(z.namelist()),bundle.stat().st_size,sha(bundle))
