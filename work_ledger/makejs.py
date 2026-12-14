from common import *
s=(base/'ledger.mjs').read_text(encoding='utf8')
s=s.replace("const wb=Workbook.create(), main=wb.worksheets.add('生产总览');","const wb=Workbook.create(), addition=['看图入口','图文样本','逐图登记','试点核查','取图范围'].map(t=>wb.worksheets.add(t)), main=wb.worksheets.add('生产总览');addition.forEach(z=>z.showGridLines=false);")
s=s.split("await fs.mkdir(new URL('previews/'")[0]
s+='\n{\n'+(base/'addvisual.mjs').read_text(encoding='utf8')+'\n}'
(base/'visual.mjs').write_text(s,encoding='utf8')
