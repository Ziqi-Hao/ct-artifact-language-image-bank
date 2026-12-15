"""Finalize the local offline evidence package, excluding it from public Git."""
import json,zipfile,shutil,base64
from build import ROOT,WORK,BANK,js,sha,save,dump,lines
from verify import verify
from export_pairs import export
from xml.etree import ElementTree as ET
def media(folder,stage):
 supplied=js(WORK/f'figwork/{stage}/thumbs.json')
 pairs=lines(folder/'audit/pairs.jsonl');rs=lines(folder/'audit/figures.jsonl')
 n=0
 with zipfile.ZipFile(folder/'CT_QC_ledger.xlsx') as z:
  focus=lines(BANK/'audit/ct_focus.jsonl')
  for k in range(1,5 if 'xl/drawings/drawing4.xml' in z.namelist() else 4):
   coords=ET.fromstring(z.read(f'xl/drawings/drawing{k}.xml'))
   rels={e.get('Id'):e.get('Target').lstrip('/')for e in ET.fromstring(z.read(f'xl/drawings/_rels/drawing{k}.xml.rels'))}
   for a in coords:
    col=int(a.findtext('{*}from/{*}col'));row=int(a.findtext('{*}from/{*}row'))
    if k==1:key='figures/R008-F0'+str(4+(col-1)//3)+'.jpg'
    elif k==2:key=pairs[row-1]['file']
    elif k==3:key=rs[row-1]['path']
    else:key=focus[row-1]['file']
    img=rels[a.find('.//{*}blip').get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed')]
    assert z.read(img)==base64.b64decode(supplied[key][2].split(',')[1]),key
    n+=1
 return n
def finalize():
 data=ROOT/'outputs/CT_QC_v2'
 for path,stage in [(BANK,'github'),(data,'offline')]:
  results=verify(path)
  results.update(image_bytes_matched=media(path,stage),review_rows=export(path,path/'review.csv'),batch='2026-12-15' if path==BANK else '2026-12-14',clinical_review=False)
  assert results['embedded_previews']==results['image_bytes_matched']
  save(path/'audit/v2_checks.json',json.dumps(results,ensure_ascii=False,indent=2)+'\n')
  manifest=path/'SHA256SUMS.txt'
  save(manifest,''.join(sha(p)+'  '+p.relative_to(path).as_posix()+'\n'for p in sorted(path.rglob('*'))if p.is_file() and p!=manifest))
 zfile=ROOT/'outputs/CT_QC_v2.zip'
 with zipfile.ZipFile(zfile,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5)as z:
  for p in sorted(data.rglob('*')):
   if p.is_file():
    z.write(p,arcname=data.name+'/'+p.relative_to(data).as_posix(),compress_type=zipfile.ZIP_STORED if p.suffix in ('.jpg','.png','.xlsx','.pdf')else zipfile.ZIP_DEFLATED)
 import hashlib
 with zipfile.ZipFile(zfile)as z:
  assert z.testzip()==None
  for line in (data/'SHA256SUMS.txt').read_text(encoding='utf8').splitlines():
   h,f=line.split('  ',1)
   assert hashlib.sha256(z.read(data.name+'/'+f)).hexdigest()==h
  print('Release:',len(z.namelist()),'files;',zfile.stat().st_size,'bytes')
if __name__=='__main__':finalize()
