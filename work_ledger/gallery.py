from fig_collect import *
import shutil
v=js(figroot/'visual.json')
s=(base/'gallery.tpl').read_text(encoding='utf8').replace('__DATA__',json.dumps({k:v[k]for k in ['rs','pairs','pm']},ensure_ascii=False).replace('<','\\u003c'))
(new/'gallery.html').write_text(s,encoding='utf8')
shutil.copyfile(figroot/'CT_QC_ledger.xlsx',new/'CT_QC_ledger.xlsx')
idx=(out/'index.html').read_text(encoding='utf8').replace('<aside>','<aside><a href="gallery.html">查看图文资料库 →</a>')
for r in v['scope']:
 sid=r['s'];f='records/'+sid+'.txt'
 matches=[a for a in v['rs']if a['source']==sid]
 if matches:
  use=next((a for a in matches if a['pairids']),matches[0])
  idx=idx.replace(f'<a href="{f}">',f'<a href="gallery.html#{use["id"]}">查看配图</a>　<a href="{f}">')
  b=(out/f).read_text(encoding='utf-8-sig')+'\n图件索引   档案目录下打开 gallery.html，检索来源号 '+sid+'\n'
  for q in matches:
   b+='\n'+q['id']+'   '+q['lab']+'   '+q['typ']+'   '+q.get('path','待补图')+'\n'+q['loc']+'  '+q.get('why','')+'  '+','.join(q['pairids'])+'\n'
  (new/f).write_text(b,encoding='utf-8-sig')
(new/'index.html').write_text(idx,encoding='utf8')
print('done',len(s))
