from common import *
import shutil,zipfile,collections
from html.parser import HTMLParser
from urllib.parse import unquote
from collections import Counter
ds=js(base/'dataset.json')
xfile=base/'CT_QC_ledger.xlsx'
assert xfile.is_file()
shutil.copyfile(xfile,out/xfile.name)
shutil.copyfile(root/'books/48_Seeram_Online.url',out/'books/48_Seeram_Online.url')
ind=['','sources','quotes','pilot','v2','inputs','rules','missing','files','attempts']
checks=Counter()
with zipfile.ZipFile(xfile) as z:
 assert z.testzip()is None
 sis=[''.join(t.itertext())for t in ET.fromstring(z.read('xl/sharedStrings.xml'))]
 wb=ET.fromstring(z.read('xl/workbook.xml'))
 allsheet=[s.get('name')for s in wb.find('{*}sheets')]
 assert len(allsheet)==10
 for j,key in enumerate(ind,1):
  x=ET.fromstring(z.read(f'xl/worksheets/sheet{j}.xml'))
  assert not x.findall('.//{*}c[@t="e"]')
  if j>1:
   assert x.find('.//{*}pane') is not None and x.find('.//{*}tablePart')is not None
   if key in ['pilot','v2','quotes','missing']: assert x.find('.//{*}dataValidation') is not None
   assert len(x.findall('.//{*}sheetData/{*}row'))==len(ds[key])+1
  for c in x.findall('.//{*}c'):
   k=c.get('r');typ=c.get('t');val=c.findtext('{*}v');f=c.findtext('{*}f')
   if typ=='s':val=sis[int(val)]
   if j>1 and int(k[1:])>1:
    expected=ds[key][int(k[1:])-2][ord(k[0])-65]
    if isinstance(expected,dict):expected=expected['t']
    if expected!=None:
     assert val==str(expected),(j,k,repr(val)[:120],repr(expected)[:120])
     checks['cells_matched']+=1
   if f:
    checks['formulas']+=1
    assert val is not None,(j,k,f)
    assert '#REF!' not in f
    if f.startswith('HYPERLINK('):
     dest=f.split('"')[1]
     if dest.startswith('#'):
      sn=dest.split("'")[1];assert sn in allsheet
      if 'MATCH('in f:
       q=f.split('MATCH("')[1].split('"')[0]; refkey=ind[allsheet.index(sn)]
       assert sum(1 for d in ds[refkey]if d[0]==q)==1,(refkey,q)
      checks['sheet_links']+=1
     elif dest.startswith(('https://','http://')):checks['online_links']+=1
     else:
      assert (out/dest).is_file(),dest
      checks['local_links']+=1
for rec in js(out/'audit/catalog.json'):
 for x in rec['excerpts']:
  assert hashlib.sha256(x['quote'].encode()).hexdigest()==x['sha256']
  assert x['quote'] in (out/'records'/(rec['id']+'.txt')).read_text(encoding='utf-8-sig')
  checks['excerpts']+=1
 for f in rec['files']:
  assert sha(out/f['rel'])==f['sha'];checks['source_files']+=1
for k in ['rebuilt_sha256','input_sha256']:
 for path,h in js(out/'provenance/audit.json')[k].items():
  assert sha(out/path)==h,path
  checks['v2_hashes']+=1
class LinkTest(HTMLParser):
 def handle_starttag(self,tag,attrs):
  if tag=='a':
   u=dict(attrs).get('href','')
   if u.startswith(('https://','http://','#')):return
   p=unquote(u).split('#')[0]
   assert (self.d/p).is_file(),(self.d,p)
   checks['html_links']+=1
(out/'使用说明.txt').write_text("""CT 伪影语料｜文献与生产台账
2026-12-13 采集快照 · 仅用于研究和文本质控

一　从哪个文件开始
先解压整个目录，再打开 CT_QC_ledger.xlsx。通过生产总览跳转工作表，蓝色下划线编号链接到对应记录，多项时指向首项。筛选可能隐藏目标行，必要时先清除筛选。若 Excel 限制文件链接，可按路径在文件夹中打开，或用浏览器打开 index.html。索引页支持离线搜索和按获取状态筛选。单独复制工作簿仍可查看题录、短摘、生成记录和线上链接，但本地链接依赖配套文件。
所有编号沿用原目录的数值。R008 指文献编号 8。日期为本批整理日期，旧版语料没有逐条生成时间。本次未推断历史经办人、时间或临床审核结论。

二　文献与摘录
155 项共含 147 篇论文、5 本书、2 份技术报告和 1 项行业标准。按论文编号去重，71 篇有本地正文。其中 62 篇以非预印本 PDF 为主，5 篇以作者稿 XML 为主，2 篇只取得 arXiv 预印本，2 篇存为期刊网页正文文本。R138 以作者稿为准，另附不同题名的早期预印本。papers 中共 65 个 PDF、54 个 XML 和 2 个 TXT，文件数与论文数不同。read 中的 5 个 HTML 是从作者稿 XML 整理的阅读版。图表、公式、格式及补充材料以原站为准。
仍有 76 篇没有保存正文。待补全文按开放线索与其他入口分类，其中 27 篇有可复查的公开线索。入口可能过期或受限。返回 200 不能证明取得正文。已附已记录的请求结果，不把摘要卡片计为全文。通过图书馆、作者或期刊拿到补件后，先核对题名、DOI、年份、版本和页数，记录文件位置和 SHA-256。将跟进状态改为已核验后，首页待补数随之改变。首页有正文数和来源清单均保留本次采集值。
5 本书中 R047 为全本，R044–R046 为试读，R048 仅提供在线入口和目录短摘，3 份报告及标准均有本地 PDF。

每个来源有独立卡片 records/Rxxx.txt。原文短摘共 156 条，R047 取了两段。短摘号 X 与来源号 R 的数字相同，末尾字母区分同一来源的不同片段。摘录可能为句子的一部分，引用时请回读上下文。大部分是摘要片段。中文解释、阅读建议和用途均由项目编写，没有当作原文。
PubMed 摘要以 XML 中的 AbstractText 段为单位，保留行内文字，连续空白合为一个空格。段号与字符位置从 1 开始、含两端，不含栏目名。R137 取 OtherAbstract。PDF 可能合并断行、连字和空格。当地文件与在线版本核对时允许大小写、标点、连字符及空白差异，精确引用请查指定原件。短摘哈希仅对表内可见文本按 UTF-8 编码计算。原文件哈希按完整字节计算。
文件核验仅统计来源文件。audit/catalog.json 保存来源、短摘和文件映射。audit/downloads.json 为本批论文下载日志，包含部分技术参数。检索线索与访问结果不代表转载、训练或分发授权。使用前按实际版本确认许可。请勿直接将原文短摘并入语料。

三　两条可复查的生产路径
试点可按 R008 → X008A → E02-yes 查阅。研究表格中的条纹程度和整体质量评分提供思路，项目把问题具体化成舌缘是否受限，写出是、否和不确定三条双语对照。具体情境属于合成设定。8 组试点共 24 条，底稿和结果在 provenance 中。试点状态为待复核，暂不入训。
旧版 v0.2 可按 metal_star-1-mild → B186 和 B185 回溯，两个底稿项分别给出观察句与目标，程度短语另见程序行。逐句流水的输出行号指 data/v2/ct_qc_bilingual.jsonl 和 provenance/lineage.jsonl 的一基行号。B 编号按文件及行列排序，指实际使用的 365 个输入片段。底稿整行哈希取去除换行及文件起始 BOM 后的原始整行。JSONL 类别底稿只显示名称，哈希仍按整行计算。生成程序及其输入目录随包保留。
1,377 条旧版文本由 230 条 AI 底稿和 1,147 条程序组合构成。原型主题号仅为早期主题联系，后补复核候选用于寻找证据，已验证的逐句引文为零。语料没有对应的真实患者图像，正常、分级、质量与混合情境是设定条件。避免随机拆分复用同一底稿或组合来源的句子。实际切分请先检查依赖组大小，参见语料生成与扩充计划.md。

四　下一批记录
新增来源时保留原编号，为新资料和新短摘分配未使用的编号，记录文件版本、原址、提取日期、精确位置、短摘、原件哈希和允许用途。再写明支持的概念、不能推出的结论、底稿、转换规则、父句和输出 ID。新增样本要保留疑难、阴性和证据不足对照。固定范围汇总对应当前批次，增加行后需扩展汇总和链接的引用范围。
使用浅黄色输入列填写经办人、核对日期、状态和原因。错误应登记原值、新值、理由和关联 ID，每轮另存带日期的版本，原批次不变。Excel 未自动记录每次编辑。通过状态仅表示本环节已核对，不能自动代替专业审阅或改变训练资格。
audit/checks.json 记录本次验证结果，SHA256SUMS.txt 为本包出厂时的哈希清单，不包括清单自身。编辑后的工作簿哈希会改变，务必保留初始版本。
""".replace("当地文件","本地文件"),encoding='utf-8-sig')
for p in [out/'index.html',*(out/'read').glob('*.html')]:
 t=LinkTest();t.d=p.parent;t.feed(p.read_text(encoding='utf8'))
assert checks['source_files']==128 and checks['excerpts']==156
print(dict(checks))
write(out/'audit/checks.json',dict(batch='2026-12-13',sheets=allsheet,checks=dict(checks),counts={k:len(a)for k,a in ds.items()},status=Counter(r[3]for r in ds['sources']),scope='文件完整性、记录一致性、工作簿数值与跳转目标存在性。未核准文献解读或临床适用性。'))
manifest=out/'SHA256SUMS.txt'
def filelist():return sorted([p for p in out.rglob('*')if p.is_file()])
manifest.write_text(''.join(f'{sha(p)}  {p.relative_to(out).as_posix()}\n'for p in filelist() if p!=manifest),encoding='utf8')
dest=out.parent/'CT_QC_delivery.zip'
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5)as z:
 for p in filelist():
  z.write(p,arcname='ct_qc_ledger/'+p.relative_to(out).as_posix(),compress_type=zipfile.ZIP_STORED if p.suffix in ['.pdf','.xlsx']else zipfile.ZIP_DEFLATED)
with zipfile.ZipFile(dest)as z:
 assert len(z.namelist())==len(filelist())
 assert z.testzip()is None
 for line in manifest.read_text(encoding='utf8').splitlines():
  h,n=line.split('  ',1);assert hashlib.sha256(z.read('ct_qc_ledger/'+n)).hexdigest()==h,n
 print(dest,len(z.namelist()),dest.stat().st_size,sha(dest))
