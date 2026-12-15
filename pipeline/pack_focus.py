"""Build a small offline CT review package from the public, curated selection."""
import csv, hashlib, html, io, zipfile
from build import BANK, ROOT, dump, lines, rd, sha
from export_pairs import safe
from curate import FOCUS

OUT = ROOT / 'experiments/CT_artifact_focus.zip'
e = html.escape

# Review windows only, in the original image coordinates. Pixels stay unchanged.
def windows(key):
    if key == 'V013':
        return [[0,0,195,194],[205,0,400,194]]
    if key == 'V014':
        return [[0,205,195,400]]
    if key == 'V015':
        return [[205,205,400,400]]
    if key == 'V019':
        return [[x,8,r,156] for x,r in [(7,154),(165,311),(322,466),(478,623),(634,777)]]
    if key == 'V020':
        return [[x,209,r,362] for x,r in [(6,160),(169,317),(324,466),(477,616),(627,774)]]
    return []

def page(records, figures):
    body=['''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>CT 伪影与对照</title>
<style>body{margin:auto;padding:22px;max-width:1000px;font:16px/1.6 "Microsoft YaHei",sans-serif;background:#eef4f5;color:#14334c}
section{padding:20px;background:white;border:1px solid #c9dce0;border-radius:12px;margin:18px auto}
a{color:#086c76}h1,h2{line-height:1.35;margin:8px 0}h2{font-size:21px}small{color:#475c70}
figure{margin:0;flex:1;min-width:118px;text-align:center}figure img{max-width:100%;max-height:520px}
div{display:flex;flex-wrap:wrap;gap:10px;padding:12px;background:#102b40;color:white;border-radius:8px}
span{position:relative;overflow:hidden;display:block;max-width:460px;margin:auto}span img{position:absolute;max-width:none;max-height:none}summary{cursor:pointer;color:#006c66}nav a{display:inline-block;margin:3px 9px 3px 0}</style>
<h1 id="top">CT 伪影与对照</h1><p>7 个来源 · 13 幅整图 · 25 条双语候选。先看指定面板，再展开候选描述。比较题按参照、目标的顺序排列。图中可能有箭头与字母，未通过专业复核。</p>''']
    body.append('<nav>'+''.join(f'<a href="#{r["id"]}">{r["id"]}</a>' for r in records)+'</nav>')
    for p in records:
        f=figures[p['figure']]
        w,h=int(f['w']),int(f['h'])
        body.append(f'<section id="{p["id"]}"><h2>{p["id"]}　{e(p["review_target"])}</h2><p>{f["id"]} · {e(f["lab"])} · {e(p["where"])}</p><div>')
        if p['windows_xyxy_px']:
            for x,y,x2,y2 in p['windows_xyxy_px']:
                assert 0<=x<x2<=w and 0<=y<y2<=h
                a,b=x2-x,y2-y
                body.append(f'<figure><span style="aspect-ratio:{a}/{b}"><img src="{p["file"]}" alt="{p["id"]}" style="width:{100*w/a}%;left:{-100*x/a}%;top:{-100*y/b}%"></span></figure>')
        else:
            for path in p['input_files']:
                label='参照 '+p['reference_id'] if path!=p['file'] else e(p['where'])
                body.append(f'<figure><img loading="lazy" src="{e(path)}" alt="{label}"><figcaption>{label}</figcaption></figure>')
        body.append(f'''</div><p><a href="{f['path']}">打开完整原图</a>　<a href="{e(p['source_url'])}">原文图号</a>　<a href="#top">回目录</a></p>
<details><summary>查看双语候选与适用范围</summary><p>{e(p['zh'])}</p><p lang="en">{e(p['en'])}</p>
<small>{e(p['condition'])} · {e(p['purpose'])} · {e(p['review_note'])}</small></details>
<p><small>{e(f['cites'])} · {e(f['title'])} · {e(f['lic'])}</small></p></section>''')
    return '\n'.join(body)+'</html>'

def pack():
    records=lines(BANK/'audit/ct_focus.jsonl')
    figures={f['id']:f for f in lines(BANK/'audit/figures.jsonl') if f['id']in FOCUS}
    sources={p['source'] for p in records}
    assert len(records)==25 and len(figures)==13 and len(sources)==7
    files={f['path']:f['sha']for f in figures.values()}
    for r in records:
        assert r['figure']in figures and r['modality_scope']=='CT 示例' and not r['training_eligible']
        r['windows_xyxy_px']=windows(r['id'])
        files[r['file']]=r['sha256']
    assert len(files)==25 and all(path in files for r in records for path in r['input_files'])
    assert all(sha(BANK/path)==digest for path,digest in files.items())
    attrs=rd(BANK/'ATTRIBUTION.md').split('### ')
    credits=''.join('### '+a for a in attrs[1:] if a[:4] in sources)
    assert credits.count('### ')==7
    csv_data=io.StringIO()
    columns=['id','review_target','figure','where','reference_id','file','zh','en','purpose','source','source_url','license','training_eligible']
    writer=csv.writer(csv_data,lineterminator='\r\n')
    writer.writerow(columns)
    for r in records:
        writer.writerow([safe(r[c])for c in columns])
    content={
        'index.html':page(records,figures),
        'review.csv':'\ufeff'+csv_data.getvalue(),
        'pairs.jsonl':''.join(dump(r)+'\n'for r in records),
        'figures.jsonl':''.join(dump({k:v for k,v in f.items() if k in ('id','source','lab','title','cites','pageurl','loc','path','sha','lic','licenseurl','w','h','method','pairids')})+'\n'for f in figures.values()),
        'ATTRIBUTION.md':'# 图件来源与署名\n\n整图保留原文件。R008 子图按原文版面截取，保留面板字母。网页选区不修改原件。双语描述为项目编写。\n\n'+credits,
        'README.txt':'''完整解压，双击 index.html 查看。review.csv 可用 Excel 筛选。
选自 7 个来源。13 幅整图和 12 个独立面板对应 25 条双语候选，主图文件去重后为 22 份。不可当作 25 名患者。
以 pairs.jsonl 为准。input_files 按参照与目标的顺序排列。windows_xyxy_px 为审阅窗口，按原图左上角起算，右下边界不含。其他拼图请按 where 核对。
V019 仅适用于上排，V020 仅适用于下排，不要将相反标签赋予整个文件。可见性、比较关系与类别有无应分别复核。
保留原始字母、箭头、测量标记和拼图。按同图、同病例与同来源分组。全部为研究复核候选，未授权直接训练。来源见 ATTRIBUTION.md。
'''}
    blobs={k:v.encode('utf8') for k,v in content.items()}
    blobs.update({path:(BANK/path).read_bytes() for path in files})
    blobs['SHA256SUMS.txt']=''.join(hashlib.sha256(blobs[k]).hexdigest()+'  '+k+'\n'for k in sorted(blobs)).encode()
    with zipfile.ZipFile(OUT,'w')as z:
        for name in sorted(blobs):
            info=zipfile.ZipInfo('CT_artifact_focus/'+name,(2026,12,15,0,0,0))
            z.writestr(info,blobs[name],compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(OUT)as z:
        assert z.testzip()is None and len(z.namelist())==len(blobs)
        assert all(z.read('CT_artifact_focus/'+k)==v for k,v in blobs.items())
    print(OUT.name,OUT.stat().st_size,'bytes')

if __name__=='__main__':
    pack()
