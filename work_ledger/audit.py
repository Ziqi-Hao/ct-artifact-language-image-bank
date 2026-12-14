from common import *
from collections import Counter
dist=Counter()
for a in articles:
 k=label(a['id'])
 f=cache/(k+'.json')
 if not f.exists():continue
 r=js(f)
 dist[r.get('oa_status','-')]+=1
 if not r['files'] or not (papers/(k+'.pdf')).exists():
  print(k,r.get('oa_status','-'),ids[str(a['id'])]['pmc'] or '',','.join(str(x[-1]) for x in r['attempts'])[:70],a['doi'][:42],r.get('error',''),str(r['oa'])[:118] if r['oa'] else '')
print(dist)
print([p.name for p in cache.glob('*.check')])
print(len(list(papers.glob('*.pdf'))),len(list(papers.glob('*.xml'))))
