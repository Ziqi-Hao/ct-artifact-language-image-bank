from fig_render import *
import shutil,base64,unicodedata,html
from PIL import ImageOps
def morepdf():
 for i in [138,141]:
  f=next(f for f in original[i-1]['files']if f['file'].endswith('pdf'));d=fitz.open(out/f['rel'])
  for k,j in enumerate([2]if i==141 else [7,8,10,11,12,13,15,32],1):
   p=d[j-1]
   if i==141:lab='Graphical Abstract';cap='';area=(53,71,542,358)
   else:
    b=next(b for b in p.get_text('blocks')if b[4].startswith(f'Figure {k}:'))
    lab=f'预印本 Fig. {k}';cap=' '.join(b[4].split(':',1)[1].split());area=(72,62 if j!=32 else 136,542,b[1]-1)
   r=rec(i,k,lab,cap,f['url'],'PDF 图区',f'PDF 第 {j} 页 · '+lab,'核对授权',f['url'])
   if i==138:r['id']=r['id'].replace('-F','-P')
   r['pageurl']=f['url'];render(r,p,area);yield r
# Type assigned after reviewing each contact sheet and source captions.
typecodes={'C':'CT 影像示例','P':'体模与模拟','G':'图表与统计','M':'方法与示意','Q':'混合图与标注','D':'文档与其他'}
types={
8:'CGGCCC',9:'PPCGGG',10:'PGGP',11:'CCCPCCCM',20:'CMMMGG',21:'MGPPP',22:'QC GMQMGGQQGGQ',23:'PGGGP GG',26:'MM',28:'QGGG',31:'MMGMP',
32:'QGQGQGQQGGGGGQQ',33:'MQMQGGQ',34:'GMGD',35:'MMGM',37:'CCCCC',38:'CMGCC',40:'CCC',42:'MMGGGG',
47:'C',50:'PP',58:'MQPG',59:'CCCCCCG',61:'CGGC',62:'PPPPPGG',63:'PPPGPGGG',64:'PPP',66:'PMP CMP C',68:'PMQQQ',71:'PPPGGGGPG',72:'MCGG',
80:'MPPPPPPGPPP',87:'PPPC CCP',88:'MMGCC',97:'MMQPPGGCC',99:'MMMGG GGG',100:'QPGGGG',101:'MGPGGGGGGGG',105:'MCC',106:'PPPPP',
111:'CGGG',117:'PGGGG',118:'PGPGGG',122:'MQGGGG',123:'CCCCCCG',124:'PMGGGC',125:'MGG',127:'QGG',128:'CQQGCGG GCGCG',130:'CCGGGQQQ',
131:'PQQQMPGPGPGPG',133:'MQQQGQ',135:'QMGGGDGG',138:'QGQQGQQD',140:'MGGG',141:'M',142:'MDDDDDDD',143:'GGM',146:'MM',147:'MMMGG',148:'QQQQQQ',149:'DMM',151:'MM',152:'MGG',153:'MG',154:'DMG',155:'DMDD'}
uses={'C':'核对可见表现、位置和受影响的目标。','P':'比较受控条件与模拟失真，和患者图像分开评估。','G':'查阅指标、分布或统计结果，排除出影像训练。','M':'了解获取、处理或模型方法，排除出影像训练。','Q':'核对面板与标注，分离示意、图表和影像后再评估。','D':'参考文本、报告或非 CT 内容，排除出影像训练。'}
def pilmap():
 mapping={
 'E01':('','R105-F03','原文 R007 图 2 未落盘。备选图为下颌骨，不能验证脊柱螺钉下缘是否新增暗弧。'),
 'E02':('R008-F04','R008-F05、R008-F06','表 1 是评分定义。图 4 涉及活动舌，没有指定左侧舌缘中段，图 5、6 的目标也不同。'),
 'E03':('','','R036 未取得相应影像。需提供连续层面追踪强化静脉与条纹的起点。'),
 'E04':('R037-F04','R037-F05','图中给出舌根或扁桃体与颈椎对照，未逐项标明咽后壁副本或椎体前缘。'),
 'E05':('R050-F01','','手册图 11 支持水模环纹示例，不保证为单一闭合窄亮环，未提供另两种反例。'),
 'E06':('','','教材段落解释部分容积，邻近图 11.25 展示环纹和金属条纹，缺同位置薄厚层对照。'),
 'E07':('R047-F01','R009-F03','教材右图支持髋假体放射条纹。外侧肌群范围需另行标注，未提供阴性和裁剪对照。'),
 'E08':('','R072-F02','R039 只取得摘要依据。备选图为肺动脉 CTA 运动示例，无法检验连续层面的膈缘位移。')}
 ds=[]
 for a in map(json.loads,(out/'provenance/pilot_24.jsonl').read_text(encoding='utf8').splitlines()):
  k=a['case_family'];src=label(a['evidence_ref']);main,other,note=mapping[k];kind='同源相关图'if main else '仅跨文献参考'if other else '缺少对应图'
  extra={'yes':'需复核阳性部位与范围。','no':'阴性须单独核查目标可见且满足否定条件。','uncertain':'有意设定证据缺口，不能据整图认定。'}[a['answer']]
  if k=='E02'and a['answer']=='no':extra='图 4B 的牙修复体与舌体不在同层，不能证明条纹止于舌缘之前。'
  ds.append(dict(id=a['id'],src=src,xid='X'+src[1:]+('B'if k=='E07'else 'A'),kind=kind,related=main,additional=other,zh=a['zh'],en=a['en'],review=note+extra,direct_image=None,training_eligible=False))
 return ds
def main():
 for p in out.iterdir():
  if p.name in ['CT_QC_ledger.xlsx','SHA256SUMS.txt','使用说明.txt']:continue
  if p.is_dir():shutil.copytree(p,new/p.name,dirs_exist_ok=True)
  else:shutil.copyfile(p,new/p.name)
 shutil.copyfile(out/'使用说明.txt',new/'原文字台账说明.txt')
 (new/'panels').mkdir(exist_ok=True)
 rs=js(figroot/'inventory.json')+list(morepdf());rs.sort(key=lambda q:q['id'])
 for i,codes in types.items():
  assert len(codes.replace(' ',''))==len([r for r in rs if r['source']==label(i) and r.get('path')]),(i,codes)
 ff={q['id']:q for q in rs}
 assert len(ff)==len(rs)
 for r in rs:
  s=r['source'];i=order_key(s);a=original[i-1]['source'];path=r.get('path')
  r['subject']=a['label'];r['title']=a['title'];r['cites']=a['authors'][0]+(' 等' if len(a['authors'])>1 else '')+' · '+str(a['year'])
  r['article']=a['url'];r['doi']=a.get('doi','')
  r['pairids']=[]
  r['evid']='图注待补图' if not path else '已取整图'
  if i==138 and path:r['evid']='预印本图'
  r['group']=a['topic']
  r['version']='预印本' if i==138 and path or i in [136,149] else '作者稿'if i in [73,98,119,138,145]else '书刊或报告'
  if not path:r.update(typ='未核图',use='保留出处和图注，补齐同版本图件并核对后再使用。',why='源站图链跳至其他网页'if i==2 else '作者稿存储目录未提供相应图像文件')
  else:
   code=types[i].replace(' ','')[r['num']-1];r.update(typ=typecodes[code],use=uses[code])
   assert sha(new/path)==r['sha']
  if i==138 and not path:r['why']='作者稿缺图，不以同文预印本图替换。'
  f=original[i-1]['files']
  if i==138 and not path:r['file']='papers/R138.xml'
  elif r.get('page'):r['file']=next(x['rel']for x in f if x['file'].endswith('.pdf'))
  elif any(x['file'].endswith('.xml')for x in f):r['file']=next(x['rel']for x in f if x['file'].endswith('.xml'))
  else:r['file']=f[0]['rel']
  r['srcsha']=sha(new/r['file'])
  if r.get('page') and 'PDF'not in r['loc']:r['loc']='PDF 第 '+str(r['page'])+' 页 · '+r['lab']+' / '+r['loc']
  r['caption_hash']=hashlib.sha256(r['caption'].encode()).hexdigest()if r['caption'] else ''
  r['caption_file']='papers/'+s+'.xml' if r.get('xmlid')else r['file']
  r['caption_label']='原文图注'if r.get('xmlid')else '图注定位片段'
  if not r['caption']:r['caption_label']='未标独立图注'
  r['displaycap']=r['caption'] if r['lic'].startswith('CC ')and r.get('xmlid')else ' '.join(r['caption'].split()[:18])+(' …' if len(r['caption'].split())>18 else '')
  if r['lic'].startswith('CC '):
   cc=r['lic'].split()
   r['licenseurl']='https://creativecommons.org/licenses/'+cc[1].lower()+'/'+cc[2]+'/'
  r['caption']=r['displaycap']
  if r.get('xmlid') and r['lab']=='undfig1':r['lab']='未编号 · 图文摘要'
 pairs=[];doc=fitz.open(papers/'R008.pdf')
 for j,l in enumerate((base/'pairs.psv').read_text(encoding='utf8').splitlines(),1):
  tag,where,topic,target,cond,state,zh,en,purpose=l.split('|');r=ff[tag]
  pair={'id':f'V{j:03d}','figure':tag,'source':r['source'],'where':where,'topic':topic,'target':target,'condition':cond,'state':state,'zh':zh,'en':en,'purpose':purpose,'file':r['path'],'scope':'整图定位','family':r['source'],'status':'待专业复核','training_eligible':False,'origin':'AI 按公开图注和图面整理','source_loc':r['loc'],'license':r['lic'],'caption_file':r['caption_file'],'figure_sha256':r['sha']}
  if tag.startswith('R008'):
   p=doc[r['page']-1];rect=fitz.Rect(p.get_image_info()[0]['bbox']);x0,y0,x1,y1=rect;w=rect.width/2;h=rect.height/2;ix='ABCD'.index(where)
   q=fitz.Rect(x0+ix%2*w,y0+ix//2*h,x0+(ix%2+1)*w,y0+(ix//2+1)*h)
   dest='panels/'+tag+'-'+where+'.png'
   pix=p.get_pixmap(matrix=fitz.Matrix(3.5,3.5),clip=q);pix.save(new/dest)
   pair.update(file=dest,scope='PDF 子图',clip_points=list(q),page=p.number+1,original_pdf_sha=sha(papers/'R008.pdf'),family=tag)
  if tag.startswith('R008'):pair['family']='R008'
  pair['sha256']=sha(new/pair['file']);pairs.append(pair);r['pairids'].append(pair['id'])
  if 'topic' not in r:r['topic']=topic
 for q in rs:
  if q['pairids']:q['use']='、'.join(dict.fromkeys(x['purpose']for x in pairs if x['figure']==q['id']))+'。仅作候选，需核对图注与适用范围。'
  if q['source']=='R008':q['topic']='牙科条纹'
  if not q['caption']:q['displaycap']='图文摘要无独立图注，请查原件。'
 sc=[]
 for a in original:
  s=a['id'];i=order_key(s);items=[q for q in rs if q['source']==s];num=sum(bool(q.get('path'))for q in items)
  note='按当前正文件名及图号收录，未包含外部补充材料。'
  if i in (47,50):note='仅收录试点相关的重点图页，未扫描整本。'
  elif i in (44,45,46,48,49,51):note='非论文资料，保留入口，未逐图抽取。'
  elif i==136:note='本地预印本未检出编号插图。'
  elif not a['files']:note='待取得论文全文，当前未建立本地图件。'
  elif i==138:note='作者稿与预印本分开登记，不能按图号跨版替换。'
  elif len(items)>num:note=items[0]['why']
  sc.append(dict(s=s,label=a['source']['label'],state=a['state'],title=a['source']['title'],url=a['source']['url'],figs=len(items),local=num,missing=len(items)-num,matched=sum(len(q['pairids'])for q in items),notes=note,type=a['source']['type']))
 pm=pilmap()
 for cat,recs in [('figures',rs),('pairs',pairs),('pilot_links',pm),('scope',sc)]:
  (new/'audit'/(cat+'.jsonl')).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n'for r in recs),encoding='utf8')
 print('counts',len(rs),len(pairs),len(set(r['figure'] for r in pairs)),len(set(r['source']for r in pairs)),Counter(q['typ']for q in rs),sum(q['local']>0 for q in sc))
 print('distinct',len(set(q['sha']for q in rs if q.get('path'))))
 print('thumbs')
 thumbs={}
 for s in sorted(set([r['path']for r in rs if r.get('path')]+[x['file']for x in pairs])):
  with Image.open(new/s) as im:
   im.load();im.thumbnail((315,244));buf=io.BytesIO();im.convert('RGB').save(buf,format='JPEG',quality=86)
   thumbs[s]=[im.width,im.height,'data:image/jpeg;base64,'+base64.b64encode(buf.getvalue()).decode()]
 write(figroot/'thumbs.json',thumbs);write(figroot/'visual.json',dict(rs=rs,pairs=pairs,scope=sc,pm=pm))
if __name__=='__main__':main()
