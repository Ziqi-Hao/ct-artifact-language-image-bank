"""Build public and local offline views. The public bank can be read without these dependencies."""
from build import *
import copy,base64,io
from PIL import Image
STAGING=WORK/'figwork'
def getdata(public):
 v={a:lines(BANK/'audit'/(b+'.jsonl')) for a,b in [('rs','figures'),('pairs','pairs'),('scope','scope'),('pm','pilot_links')]}
 if not public:
  orig={x['id']:x for x in lines(SOURCE/'audit/figures.jsonl')}
  for q in v['rs']:
   q.pop('collection',None)
   x=orig[q['id']]
   for name in ['path','evid','caption','caption_label','displaycap','why']:
    q[name]=x.get(name,'')
   q['published_source']=q['file']
  for p in v['pairs']:p['file']=p['archive_file']
  for r in v['scope']:r['notes']=r['notes'].replace('图件保留在本地资料包，仅发布出处、定位和校验值。','本地资料包可查原件。请另核使用范围。')
 return v
def web(v,folder,public):
 s=rd(WORK/'gallery.tpl')
 count=sum(bool(q.get('path'))for q in v['rs'])
 desc=('默认展示 13 幅伪影与对照图　·　25 条双语候选　·　全库公开 '+str(count)+' 幅整图　·　已移除独立统计图与文档配图' if public else f'{count} 幅整图　·　12 张子图　·　140 条双语候选　·　39 条待补')
 s=s.replace('382 幅整图　·　12 个独立子图　·　45 条双语候选描述　·　39 条缺图记录',desc).replace('2026-12-13','2026-12-15')
 s=s.replace("r.p.length,!!r.path,true,!r.path,r.source", "r.p.length&&!!r.path,!!r.path,true,r.availability==='尚缺图件',r.source")
 s=s.replace("r.num>=4][chosen]","r.num>=4,!!r.p.length,r.availability==='仅本地有图'][chosen]")
 s=s.replace("'R008 牙科对照'];","'R008 牙科对照','全部双语'"+(",'仅本地有图'"if public else "")+"];")
 s=s.replace("r.p.length?r.p[0].topic","r.p.length?r.p[0].topic")
 s=s.replace("if(registry.has(first)&&!registry.get(first).p.length)","if(registry.has(first)&&(!registry.get(first).p.length||!registry.get(first).path))")
 s=s.replace("r.subject,r.group","r.subject,r.modality_scope,r.group").replace("span(r.typ,!r.path)","span(r.modality_scope,!r.path)").replace("span(r.typ)+' '","span(r.modality_scope)+' '")
 s=s.replace("a(r.file+(r.page?'#page='+r.page:''),'本地原件')","(r.published_source?a(r.published_source+(r.page?'#page='+r.page:''),'本地原件'):a(r.origin,'核对来源'))")
 s=s.replace("r.p.length?'查看 '","r.p.length?'查看 '").replace("||'未生成'","||'未生成'")
 s=s.replace("q.scope==='PDF 子图'?", "q.scope==='PDF 子图'&&q.file?")
 s=s.replace("'定位于整图中的指定面板或图组'","'按面板或图组定位'")
 if public:
  s=s.replace('href="provenance/','href="../provenance/').replace('href="index.html"','href="../literature/expanded/文献库.html"')
  s=s.replace('href="使用说明.txt"','href="ATTRIBUTION.md"').replace('核查说明','来源与署名').replace('CT 图文资料库','CT 图文资料库 · 仓库版')
  s=s.replace('双语样本','伪影与对照').replace('本地整图','仓库全部影像').replace('全部登记','全部索引')
  s=s.replace("'仅本地有图'];","'仅本地有图','其他 CT','影像待配文','辅助资料'];")
  s=s.replace('[r.p.length&&!!r.path,',"[r.collection==='伪影与对照',").replace("r.availability==='仅本地有图'][chosen]","r.availability==='仅本地有图',r.collection==='其他 CT',r.collection==='影像待配文',r.collection==='辅助资料'][chosen]")
  s=s.replace("clearAll();chosen=2;draw()","clearAll();chosen=0;draw()")
  s=s.replace("if(registry.has(first)&&(!registry.get(first).p.length||!registry.get(first).path))","if(registry.has(first)&&registry.get(first).collection!=='伪影与对照')")
  s=s.replace("'缺图 · '+esc(r.why)","(r.collection==='归档索引'?'仅存归档索引':'缺图 · '+esc(r.why))")
  s=s.replace("span(r.modality_scope,!r.path)","span(r.collection==='影像待配文'?'影像待配文':r.modality_scope,!r.path)")
 s=s.replace('__DATA__',dump({k:v[k]for k in ['rs','pairs','pm']}).replace('<','\\u003c'))
 save(folder/'gallery.html',s)
def prep(public):
 v=getdata(public);folder=BANK if public else ROOT/'outputs/CT_QC_v2'
 name='github'if public else 'offline'
 if not public:
  shutil.copytree(SOURCE,folder,dirs_exist_ok=True)
  for k,n in [('rs','figures'),('pairs','pairs'),('scope','scope'),('pm','pilot_links')]:rows(folder/f'audit/{n}.jsonl',v[k])
  for p in (BANK/'records').glob('*.txt'):shutil.copyfile(p,folder/'records'/p.name)
  shutil.copyfile(BANK/'audit/documents.jsonl',folder/'audit/documents.jsonl')
  shutil.copyfile(BANK/'ATTRIBUTION.md',folder/'公开文件署名.md')
  shutil.copyfile(WORK/'pairs.psv',folder/'audit/pairs_original.psv')
  shutil.copyfile(ROOT/'pipeline/extra.psv',folder/'audit/extra.psv')
  for path in ['work_ledger/pairs.psv','pipeline/extra.psv']:
   (folder/path).parent.mkdir(exist_ok=True);shutil.copyfile(ROOT/path,folder/path)
  save(folder/'使用说明.txt',"""图文资料包 v2　2026-12-14
打开 gallery.html 或 CT_QC_ledger.xlsx。覆盖 124 个整图编号和 140 条候选描述。V001–V045 保留，V046–V140 为新增，含定位像、体模设置和算法输出。所有图文样本均待专业复核，未开放训练。旧版本的 24 条试点和 1,377 条模板及底稿合成文本单列。
本地整图 382 幅，另有 39 条缺图。部分文件仅保存在本包，未随 GitHub 公开。audit/documents.jsonl 中的 public_file 只表示是否纳入 GitHub。audit/pairs.jsonl 的 file 指本地文件。请按原件和原出版许可检查用途。
历史核验数字保存在 audit/visual_checks.json，适用于上次采集快照。新统计见 audit/v2_checks.json。以下内容仅供追溯 v1 历史批次。

"""+rd(SOURCE/'使用说明.txt'))
 web(v,folder,public)
 target=STAGING/name;target.mkdir(exist_ok=True,parents=True)
 save(target/'visual.json',dump(v))
 if (WORK/'dataset.json').exists():
  d=js(WORK/'dataset.json')
  if public:
   for k,group in d.items():
    for row in group:
     for j,cell in enumerate(row):
      if isinstance(cell,dict)and not cell['u'].startswith(('http:','https:')):
       rel=cell['u']
       if (folder/rel).is_file():continue
       if (ROOT/rel).is_file() and rel.startswith('data/'):cell['u']='../'+rel
       elif k=='files':row[j]=dict(u=row[-1],t='原始入口')
       elif k=='sources':row[j]=dict(u=row[18],t='仅索引')
       else:row[j]='查原址'
  save(target/'dataset.json',dump(d))
  if public:save(BANK/'audit/text_tables.json',dump(d))
 else:shutil.copyfile(BANK/'audit/text_tables.json',target/'dataset.json')
 thumbs={}
 for path in sorted({q['path']for q in v['rs'] if q.get('path')} | {q['file']for q in v['pairs'] if q.get('file')}):
  with Image.open(folder/path)as im:
   im.thumbnail((315,244));buf=io.BytesIO();im.convert('RGB').save(buf,format='JPEG',quality=86)
   thumbs[path]=[im.width,im.height,'data:image/jpeg;base64,'+base64.b64encode(buf.getvalue()).decode()]
 save(target/'thumbs.json',dump(thumbs))
 workbook_script(public)
 print(name,len(thumbs))
def workbook_script(public):
 name='github' if public else 'offline'
 template=rd(WORK/'ledger.mjs').replace("const wb=Workbook.create(), main=wb.worksheets.add('生产总览');","const wb=Workbook.create(), addition=['看图入口','图文样本','逐图登记','试点核查','取图范围'].map(t=>wb.worksheets.add(t)), main=wb.worksheets.add('生产总览');addition.forEach(z=>z.showGridLines=false);")
 template=template.split("await fs.mkdir(new URL('previews/'")[0].replace("new URL('dataset.json'","new URL('figwork/"+name+"/dataset.json'")
 if public:
  template=template.replace('原始入口|摘录号','文献入口|摘录号').replace('获取状态|本地阅读','历次采集|仓库阅读').replace('有正文的论文','采集有正文').replace('本地路径|页数','历史归档路径|页数').replace('本地对照文件','原归档对照文件').replace('将整包解压，保留工作簿与 papers、books、records 等目录的相对位置。也可在浏览器打开 index.html。','仓库版只含部分原件。历史采集数字含未随仓库发布的文件。可用文件见 audit/documents.jsonl。')
 p=rd(WORK/'addvisual.mjs').replace('figwork/',f'figwork/{name}/').replace('2026-12-13','2026-12-14').replace('A2:A46','A2:A141').replace('P2:P46','P2:P141')
 p=p.replace("r.id,'',jumpFig(r.figure)","r.id,r.file?'':'见原始入口',jumpFig(r.figure)").replace("H(r.file,r.scope===","r.file?H(r.file,r.scope===").replace("'看整图'),r.topic","'看整图'):H(r.source_url,'查出处'),r.topic")
 p=p.replace("r.license,'待专业复核'","r.license,'待专业复核'").replace("r.sha256,r.file]","r.sha256,r.file||r.archive_file,r.availability,r.modality_scope,r.review_note,r.draft_line]").replace("SHA-256|图片路径'","SHA-256|归档图片路径|发布范围|材料类别|核对边界|编写底稿'").replace('240,246],146','240,246,155,164,252,213],146')
 p=p.replace("r.lab,r.typ,jumpSource","r.lab,r.modality_scope,jumpSource").replace("H(r.file,r.page?'PDF · p.'+r.page:'源文件')","r.published_source?H(r.file,r.page?'PDF · p.'+r.page:'源文件'):H(r.origin,'原始入口')")
 p=p.replace("r.local,r.missing,r.matched","r.local,r.missing,r.matched").replace("H(r.url,'在线入口'),r.title]","H(r.url,'在线入口'),r.title,r.public,r.local_only]").replace("原始入口|题名'","原始入口|题名|仓库有图|仅本地有图'").replace('116,385],84','116,385,112,119],84')
 p=p.replace('382,39,45,0','382,39,140,0').replace('输入区','输入区').replace('其他条目按面板或图组定位','其他条目按面板或图组定位')
 if public:
  p=p.replace("D','E','本地整图',\"=SUM('取图范围'!F2:F156)","D','E','仓库整图',\"=SUM('取图范围'!M2:M156)").replace('[421,382,39,140,0]','[421,255,39,140,0]').replace('缺图记录','未取到图').replace('本地原图','仓库图像').replace('每幅整图有独立编号和缩略图，可回查来源、图注、用途、版本和文件哈希。图号以原图号列为准。','255 幅随仓库提供。其余 127 幅仅存本地，39 条尚未取得图片。可按原图号核查。').replace('来源状态|登记图件|有图','采集状态|登记图件|原包有图').replace('文献图谱与双语语料台账','文献图谱与双语语料台账 · 仓库版').replace('整包解压后打开','克隆仓库后打开')
 p=p.replace("'A2:I4'","'A12:I14'")
 if public:
  p=p.replace('[421,255,39,140,0]','[421,86,39,140,0]').replace('255 幅随仓库提供。其余 127 幅仅存本地，39 条尚未取得图片。可按原图号核查。','86 幅随仓库提供，含 3 幅未配文影像。仅归档的论文图表保留来源信息。').replace('2026-12-14','2026-12-15')
  p=p.replace("r.path?'':'暂无本地图'","r.path?'':r.collection==='归档索引'?'归档索引':'暂无本地图'").replace("r.path?H(r.path,'看大图'):'待补'","r.path?H(r.path,'看大图'):r.collection==='归档索引'?'仅索引':'待补'")
 template=template.replace("const wb=Workbook.create(), addition=","const wb=Workbook.create(), inventory=wb.worksheets.add('数据总览'), addition=")
 p=p.replace("band('B21:J21','   整图、子图、描述分别计数。同一张图可有多条描述，附带的统计图、方法图和模拟图均有单独分类。',pale,muted);",
             "band('B21:J21',jump('数据总览','A1','查看全库与 GitHub 的图文对、纯文本和未配文整图数量'),sage,blue,11,true,'center');")
 p=p.replace('wb.recalculate();',f"await writeInventory(wb,inventory,{{preview:new URL('figwork/{name}/inventory.png',base)}});")
 save(WORK/('publish_'+name+'.mjs'),"import {writeInventory} from './inventory.mjs';\n"+template+'\n{\n'+p+'\n}')
if __name__=='__main__':
 public='--offline'not in sys.argv
 if '--workbook-only' in sys.argv:workbook_script(public)
 else:prep(public)
