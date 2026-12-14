from fig_collect import *
from PIL import ImageDraw,ImageFont
def pdfpanels():
 pairs=[]
 for f in sorted(papers.glob('*.pdf')):
  if f.with_suffix('.xml').exists():continue
  i=order_key(f.stem);d=fitz.open(f)
  caps=[]
  for j,p in enumerate(d,1):
   bs=p.get_text("blocks")
   for b in bs:
    t=' '.join(b[4].split())
    m=re.match(r'^(Fig(?:\.|ure) ?(\d+))([.:]| (?=Mandibular|CT Sca|ROI setting|Three-dimensional|CT-recon))\s*(.*)',t,re.I)
    if not m:continue
    k=int(m[2]);capt=m[4];lab=m[1]
    caps.append(dict(i=i,k=k,j=j,lab=lab,box=[round(x,1)for x in b[:4]],capt=capt))
  print(i,len(caps),[a['k']for a in caps if a['k']>len(caps)])
  if i not in [21,87,106,125,149]:
   for j in sorted(set(a['j'] for a in caps)):
    p=d[j-1];w=218;scale=w/p.rect.width;pix=p.get_pixmap(matrix=fitz.Matrix(scale,scale))
    im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
    draw=ImageDraw.Draw(im)
    for a in (c for c in caps if c['j']==j):draw.rectangle(tuple(round(x*scale)for x in a['box']),outline='red')
    pairs.append((str(i)+' / '+str(j)+'  '+str(round(p.rect.width))+' x '+str(round(p.rect.height)),im))
  write(figroot/(f.stem+'_pcap.json'),caps)
 for l in range(0,len(pairs),20):
  tile=Image.new('RGB',(1115,340*4),'#ddd');draw=ImageDraw.Draw(tile)
  for z,(n,im) in enumerate(pairs[l:l+20]):
   x=z%5*223;y=z//5*340
   tile.paste(im,(x,y+16));draw.text((x,y),n,fill='black')
  tile.save(figroot/f'pg{l}.jpg',quality=89)
def proofs(recs,tag='qa',block=80,sz=128):
 for j in range(0,len(recs),block):
  part=recs[j:j+block];sheet=Image.new('RGB',(10*(sz+3),((len(part)+9)//10)*(sz+17)),'#edf2f7');draw=ImageDraw.Draw(sheet)
  for k,r in enumerate(part):
   x=(k%10)*(sz+3);y=k//10*(sz+17);draw.text((x+3,y),r['id'],fill='black')
   with Image.open(new/r['path'])as im:
    im.thumbnail((sz,sz));sheet.paste(im,(x,y+14))
  sheet.save(figroot/(tag+str(j)+'.jpg'),quality=87)
if __name__=='__main__':
 pdfpanels()
 proofs([r for r in js(figroot/'got.json') if r.get('path')])
