"""Export the public review queue as UTF-8 CSV. Does not authorize training."""
from build import BANK, ROOT, lines, rd
from pathlib import Path
import argparse,csv
FIELDS=['id','source','figure','panel_label','where','modality_scope','topic','target','condition','state','zh','en','purpose','review_note','availability','file','status','training_eligible','family','source_loc','source_url','draft_line','sha256']
def safe(v):
 if v is None:return ''
 s=str(v)
 return "'"+s if s.lstrip().startswith(('=','+','-','@')) else s
def export(folder,dest):
 records=lines(folder/'audit/pairs.jsonl')
 with dest.open('w',encoding='utf-8-sig',newline='')as f:
  writer=csv.writer(f,lineterminator='\r\n')
  writer.writerow(FIELDS)
  for q in records:writer.writerow([safe(q[k]) for k in FIELDS])
 return len(records)
if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--offline-pack',action='store_true')
 opts=parser.parse_args()
 folder=ROOT/'outputs/CT_QC_v2'if opts.offline_pack else BANK
 print(export(folder,folder/'review.csv'),'rows')
