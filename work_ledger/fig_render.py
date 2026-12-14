from fig_qa import *
# PDF-space coordinates (points from the top left). Keep whole composite figures intact.
regions={23:[(37,52,558),(39,52,558),(39,181,289),(37,51,559),(37,52,559),(37,180,559),(304,50,560)],
34:[(299,282,543),(65,120,294),(65,433,294),(60,100,542)],35:[(300,214,544),(64,62,543),(62,61,545),(92,61,512)],
42:[(310,234,561),(55,64,562),(56,318,301),(55,64,557),(55,64,557),(54,244,559)],151:[(66,61,294),(301,61,532)],
152:[(63,61,534),(300,61,540),(62,222,294)],153:[(65,61,530),(64,162,530)],
154:[(306,251,532),(306,352,535),(301,213,524)],155:[(302,201,537),(303,58,538),(65,64,536),(65,235,535)]}
def render(r,p,area,kind='PDF 图区'):
 area=fitz.Rect(area)&p.rect
 assert not area.is_empty and area.height>12
 dst=assets/(r['id']+'.png')
 scale=min(3.2,1780/max(area.width,area.height))
 if r['source']=='R023':
  sys.path.insert(0,str(base/'figdeps'))
  import pypdfium2 as pdfium
  with pdfium.PdfDocument(str(papers/'R023.pdf')) as f:
   pp=f[p.number];pix=pp.render(scale=scale,crop=(area.x0,pp.get_height()-area.y1,pp.get_width()-area.x1,area.y0)).to_pil()
   pix.save(dst)
 else:
  pix=p.get_pixmap(matrix=fitz.Matrix(scale,scale),clip=area);pix.save(dst)
 r.update(method=kind,page=p.number+1,path='figures/'+dst.name,box=[round(x,2)for x in area],sha=sha(dst),w=pix.width,h=pix.height)
def pdfset():
 for f in sorted(figroot.glob('*_pcap.json')):
  i=order_key(f.stem);src=original[i-1]['files'][0];doc=fitz.open(out/src['rel'])
  for cb in js(f):
   k=cb['k'];j=cb['j'];p=doc[j-1];b=cb['box']
   r=rec(i,k,cb['lab'],cb['capt'],src['url'],'PDF 图区',f'PDF 第 {j} 页 · '+cb['lab'],'核对授权',src['url'])
   r['pageurl']=refs[i-1]['url']
   if i in regions:
    x,y,w=regions[i][k-1];area=[x,y,w,b[1]-1]
    if (i,k)==(34,3):area[1]=446
   else:
    if i==149 and k==1:area=[71,603,311,693]
    else:
     imgs=[x['bbox']for x in p.get_image_info()if x['width']>95 and x['height']>44 and x['bbox'][3]<b[1]+5]
     pos=min(imgs,key=lambda a:abs(b[1]-a[3]))
     area=[pos[0]-1,pos[1]-1,pos[2]+1,pos[3]+1]
   render(r,p,area);yield r
 for i,j,k,lab,area in [(47,316,1,'Fig. 11.25',[57,246,399,413]),(50,34,1,'Fig. 11',[105,61,347,295]),(50,34,2,'Fig. 12',[107,328,345,563])]:
  src=original[i-1]['files'][0];d=fitz.open(out/src['rel']);p=d[j-1]
  b=next(b for b in p.get_text('blocks')if lab.split()[-1]+'.' in b[4] and 'FIG'in b[4])
  r=rec(i,k,lab,' '.join(b[4].split()),src['url'],'PDF 图区',f'PDF 第 {j} 页 · '+lab,'核对授权',src['url'])
  r['pageurl']=src['url'];render(r,p,area);yield r
def xmlpp(rs):
 for s in sorted(set(x['source']for x in rs)):
  f=papers/(s+'.pdf')
  if not f.exists()or s=='R138':continue
  doc=fitz.open(f);pages=[' '.join(p.get_text().split()) for p in doc]
  for r in (q for q in rs if q['source']==s):
   cap=re.sub(r'[^a-z0-9]+','',r['caption'].lower())[:45]
   if len(cap)<9:continue
   page=next((j for j,t in enumerate(pages,1)if cap in re.sub(r'[^a-z0-9]+','',t.lower())),None)
   if page:r['page']=page
def main():
 rs=js(figroot/'got.json')
 xmlpp(rs)
 part=list(pdfset());proofs(part,'pdfqa',70,137)
 rs+=part
 rs.sort(key=lambda r:r['id'])
 print('count',len(rs),sum('path'in r for r in rs),sum('page'in r for r in rs))
 print('miss',[(r['id'],r['caption'][:18]) for r in part if len(r['caption'])<12])
 write(figroot/'inventory.json',rs)
if __name__=='__main__':main()
