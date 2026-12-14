from more import *
a=[x for x in articles if not js(apath(x['id']))['files'] and x['doi']]
def alternative(item):
 i=item['id']
 time.sleep(1.2)
 u='https://api.semanticscholar.org/graph/v1/paper/DOI:'+item['doi']+'?fields=title,openAccessPdf'
 try:
  r=fetch(u,timeout=6)
  if r.status_code==429:time.sleep(6);return 'rate'
  if r.ok:
   data=r.json()
   if not check(item,data.get('title') or ''):return
   url=(data.get('openAccessPdf')or{}).get('url')
   lg=js(apath(i));lg['s2']=url or ''
   if url and url not in [z[0] for z in lg['attempts']]:
    print(i,url[:125],flush=True)
    tryget(i,url.replace('http:','https:',1),lg)
   write(apath(i),lg)
 except Exception:pass
for idx,item in enumerate(a):
 if alternative(item)=='rate' and idx>1:break
