<!doctype html>
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CT 图文资料库 · 伪影与影像质量</title>
<style>
*{box-sizing:border-box}body{margin:0;font:15px/1.65 "Segoe UI","Microsoft YaHei",sans-serif;background:#f0f4f7;color:#152f45}header{background:#102e45;color:white;border-top:5px solid #46c8b6}
main,.wide{max-width:1470px;margin:auto;padding:22px 4vw}h1{font-size:29px;margin:5px 0;letter-spacing:.04em}h2,h3{line-height:1.4;margin:9px 0}a{color:#086961;text-decoration:underline;text-underline-offset:4px}header a{color:#9ae6da;margin-right:20px;white-space:nowrap}header p{margin:4px 0 9px;color:#c7dbe5}small{color:#50697c}button,select,input{font:inherit;border:1px solid #c7d5db;padding:8px 13px;background:white;color:#13344a;border-radius:6px;min-width:0}button{cursor:pointer}button:hover,button:focus-visible,a:focus-visible{outline:2px solid #21a993;outline-offset:1px}
nav,.toolbar{display:flex;align-items:center;flex-wrap:wrap;gap:7px}nav{margin-bottom:12px}nav .active{background:#006e68;color:white;border-color:#006e68}input{flex:1;min-width:210px}.toolbar select{max-width:215px}.hint{font-size:14px;margin:14px 0;color:#47677b}#cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(295px,100%),1fr));gap:16px}
article{background:white;border:1px solid #d9e4ea;border-radius:10px;overflow:hidden;box-shadow:0 3px 9px #1c374006;display:flex;flex-direction:column}
.picture{display:flex;background:#122331;padding:8px;border:none;border-radius:0;width:100%;height:218px;align-items:center;justify-content:center;color:#dce9ed}.picture img{width:100%;height:100%;object-fit:contain}.cardbody{padding:14px 16px;display:flex;flex-direction:column;flex:1}.meta{display:flex;justify-content:space-between;gap:10px;align-items:center;color:#38596c;font-variant-numeric:tabular-nums;font-size:13px}.pill{color:#04635c;background:#e5f6f1;border-radius:4px;padding:2px 7px;font-size:13px}.wait{background:#fff2da;color:#8d520d}.cardbody p{font-size:14px;margin:3px 0 13px;line-height:1.5}.go{margin-top:auto;background:#eff5f7;color:#095570;border:0;font-weight:600;font-size:14px}.cardbody h3{font-size:17px;margin-bottom:5px}dialog{padding:0;border:0;border-radius:12px;color:#14324a;background:#f4f8fa;width:min(1380px,96vw);max-height:95vh}dialog::backdrop{background:#071b2cd9}.head{display:flex;align-items:center;gap:7px;padding:13px 19px;background:#153750;color:white;position:sticky;top:0;z-index:2}.head b{margin-right:auto}.head button{font-size:14px;padding:5px 12px}.body{display:grid;grid-template-columns:50% 50%}.pane{background:#0c1c29;display:flex;align-items:center;justify-content:center;align-self:start;position:sticky;top:59px;padding:9px;min-height:340px;min-width:0;flex-direction:column;color:white}.pane img{display:block;max-width:100%;max-height:68vh;margin:auto}.pane a{color:#aae5e2}.info{padding:18px 26px;min-width:0;overflow-wrap:anywhere}.info h2{font-size:21px}.info p{margin:7px 0 11px}.info h3{font-size:16px;margin-top:18px}.pair{background:white;border-left:4px solid #209686;border-radius:5px;padding:12px 15px;margin:11px 0}.pair a{margin-right:10px}.pair p{margin:7px 0}.links{display:flex;gap:14px;flex-wrap:wrap}.note{background:#fff3db;padding:12px 15px;border-radius:6px;font-size:14px}.empty{grid-column:1/-1;padding:30px}.sub{display:flex;justify-content:center;gap:6px;flex-wrap:wrap;margin:10px 0 6px}.sub button{background:#e0f1f4;padding:4px 10px}.sub .active{background:#33bead;color:#082734;border-color:#33bead}#fit{font-size:13px;text-align:center}.copy{color:#577384;font-size:13px}
@media(max-width:850px){.body{display:block}.pane{position:relative;top:0;min-height:130px}.pane img{max-height:52vh}.head{flex-wrap:wrap}.head button{font-size:12px;padding:4px 8px}.info{padding:12px 18px}h1{font-size:23px}} 
.pair.selected{order:-1;background:#def6f0;border:2px solid #0a8c7e}.pairset{display:flex;flex-direction:column}.pair{margin:5px 0}.pick{margin-right:12px;font-size:14px;color:#075f63;padding:4px 10px}#fit{margin:3px 0}
</style>
<header><div class="wide"><small style="color:#8ce5d6">CT QC　 /　 2026-12-13</small><h1>伪影与影像质量 · 图文资料库</h1><p>382 幅整图　·　12 个独立子图　·　45 条双语候选描述　·　39 条缺图记录</p><a href="CT_QC_ledger.xlsx">Excel 生产台账</a><a href="index.html">全部文献</a><a href="使用说明.txt">核查说明</a><a href="provenance/逐句溯源.html">旧语料溯源</a></div></header>
<main><nav id="mode"></nav><div class="toolbar"><input id="search" placeholder="搜索 R008、V001、髋、牙科、ring…" aria-label="搜索图号或文本"><select id="kind" aria-label="图件分类"><option value="">所有图件类型</option></select><select id="source" aria-label="文献来源"><option value="">所有登记来源</option></select><button id="clear">清空筛选</button></div><div class="hint" id="status" aria-live="polite"></div><div id="cards"></div>
<p class="copy">缩略图仅供定位。原图经论文排版和压缩。双语描述尚未通过专业复核，使用前还需核对具体图件的许可和署名。</p></main>
<dialog id="viewer"><div class="head"><b id="name"></b><button id="prev">上一图</button><button id="next">下一图</button><button id="close">关闭 ×</button></div><div id="inside"></div></dialog>
<script>
const {pairs,rs,pm}=__DATA__;
const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const a=(u,t)=>'<a target="_blank" rel="noopener" href="'+esc(u)+'">'+esc(t)+'</a>';
const span=(t,is=false)=>'<span class="pill '+(is?'wait':'')+'">'+esc(t)+'</span>';
const nav=['双语样本','本地整图','全部登记','待补图','R008 牙科对照'];
let chosen=0,shown=[],current='',last='';
const registry=new Map(rs.map(r=>[r.id,r]));
for(const r of rs){r.p=pairs.filter(x=>x.figure===r.id);r.traces=pm.filter(x=>x.related===r.id||x.additional.includes(r.id));r.index=[r.id,r.source,r.lab,r.displaycap,r.subject,r.group,r.title,r.topic,r.typ,r.cites,...r.p.flatMap(x=>[x.id,x.zh,x.en,x.topic,x.target]),...r.traces.map(y=>y.id)].join(' ').toLowerCase()}
for(const s of new Set(rs.map(r=>r.source)))$('source').add(new Option(s+' · '+rs.find(r=>r.source===s).subject,s));
for(const s of new Set(rs.map(r=>r.typ)))$('kind').add(new Option(s,s));
function draw(){
 $('mode').innerHTML=nav.map((n,i)=>'<button class="'+(i===chosen?'active':'')+'" data-nav="'+i+'">'+n+'</button>').join('');
 let q=$('search').value.trim().toLowerCase(),s=$('source').value,k=$('kind').value;
 shown=rs.filter(r=>[r.p.length,!!r.path,true,!r.path,r.source==='R008'&&r.num>=4][chosen]&&(!s||r.source===s)&&(!k||k===r.typ)&&q.split(/\s+/).every(w=>r.index.includes(w)));
 $('status').textContent='当前 '+shown.length+' 幅整图记录，关联 '+shown.reduce((t,r)=>t+r.p.length,0)+' 条双语说明。点击卡片看大图、面板条件、图注及来源。';
 $('cards').innerHTML=shown.map(r=>'<article><button class="picture" data-id="'+r.id+'" aria-label="查看 '+r.id+'">'+(r.path?'<img loading="lazy" src="'+r.path+'" alt="'+r.id+' '+esc(r.lab)+'">':'缺图 · '+esc(r.why))+'</button><div class="cardbody"><div class="meta">'+esc(r.id)+'　'+esc(r.lab)+span(r.typ,!r.path)+'</div><h3>'+esc(r.p.length?r.p[0].topic+' · '+r.p[0].target:r.subject)+'</h3><p>'+esc(r.p.length?r.p[0].zh:r.use)+'</p><button class="go" data-id="'+r.id+'">'+(r.p.length?'查看 '+r.p.length+' 条双语说明':r.path?'查看图件与出处':'回查图注与缺口')+'　↗</button></div></article>').join('')||'<p class="empty">没有匹配项。可选择“全部登记”或清空筛选。</p>';
}
function panel(id){
 const r=registry.get(current),pair=r.p.find(x=>x.id===id),path=pair?pair.file:r.path;
 $('photo').innerHTML=path?'<a target="_blank" href="'+esc(path)+'"><img src="'+esc(path)+'" alt="'+esc(current)+'"></a>':'暂无本地图件';
 $('fit').textContent=pair?pair.id+' · '+pair.where+' · '+pair.condition+' · '+pair.state:'整图 · '+r.lab;
 for(const b of document.querySelectorAll('[data-panel]'))b.classList.toggle('active',b.dataset.panel===id)
 for(const b of document.querySelectorAll('.pair'))b.classList.toggle('selected',b.dataset.key===id);
 if(pair)$('viewer').scrollTop=0;
}
function show(id){
 const r=registry.get(id);if(!r)return;
 current=id;$('name').textContent=r.id+' / '+r.lab;
 const clips=r.p.filter(q=>q.scope==='PDF 子图');
 let bullets=[...new Set(r.traces.map(t=>t.id.split('-')[0]))];
 $('inside').innerHTML='<div class="body"><div class="pane"><div id="photo"></div><div class="sub">'+(clips.length?'<button data-panel="">整图</button>'+clips.map(x=>'<button data-panel="'+x.id+'">'+x.where+'</button>').join(''):'')+'</div><p id="fit"></p></div><div class="info">'+span(r.typ)+' '+span(r.version)+' '+span(r.lic,true)+'<h2>'+esc(r.subject)+'</h2><small>'+esc(r.cites)+' · '+esc(r.loc)+'</small><p>'+esc(r.title)+'</p><div class="links">'+(r.path?a(r.path,'打开整图'):'')+a(r.file+(r.page?'#page='+r.page:''),'本地原件')+a(r.pageurl,'在线来源')+a('records/'+r.source+'.txt','来源卡片')+(r.licenseurl?a(r.licenseurl,'查看许可'):'')+'</div>'+
 (r.why?'<p class="note">'+esc(r.why)+'</p>':'')+'<p><b>用法　</b>'+esc(r.use)+'</p>'+
 (bullets.length?'<div class="note">与旧试点 '+esc(bullets.join(' / '))+' 有关，未逐句配对。<br>'+esc(r.traces[0].review.split('。').slice(0,2).join('。'))+'</div>':'')+
 (r.p.length?'<h3>双语候选描述 · 待专业复核</h3><div class="pairset">':'')+r.p.map(q=>'<div class="pair" data-key="'+q.id+'"><b>'+q.id+'　'+esc(q.where)+'　'+esc(q.target)+'</b><br><small>'+esc(q.condition)+' · '+esc(q.state)+' · '+esc(q.purpose)+'</small><p>'+esc(q.zh)+'</p><p lang="en">'+esc(q.en)+'</p>'+(q.scope==='PDF 子图'?'<button class="pick" data-panel="'+q.id+'">显示本图</button>'+a(q.file,'打开子图'):'<small>定位于整图中的指定面板或图组</small>')+'</div>').join('')+
 (r.p.length?'</div>':'')+'<h3>'+esc(r.caption_label)+'</h3><p lang="en">'+esc(r.displaycap)+'</p><div class="copy">'+esc(r.method)+' · '+esc(r.w?r.w+' × '+r.h+' px':'未取得图片')+'<br>'+esc(r.caption_file)+'<br>SHA-256　'+esc(r.sha||'未生成')+'</div></div></div>';
 if(!$('viewer').open)$('viewer').showModal();$('viewer').scrollTop=0;panel('');$('next').disabled=$('prev').disabled=shown.length<=1;
 if(location.hash!=='#'+id)history.replaceState(null,'','#'+id)
}
function step(n){if(shown.length>1){const i=shown.findIndex(r=>r.id===current);show(shown[(i+n+shown.length)%shown.length].id)}}
function clearAll(){for(const c of ['kind','source','search'])$(c).value=''}
$('close').onclick=()=>$('viewer').close();$('viewer').onclose=()=>{current='';history.replaceState(null,'',location.href.split('#')[0])};
$('next').onclick=()=>step(1);$('prev').onclick=()=>step(-1);
document.addEventListener('keydown',e=>{if(!current)return;if(e.key==='ArrowLeft')step(-1);if(e.key==='ArrowRight')step(1)});
document.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;const o=b.dataset;if(o.nav!==undefined){chosen=+o.nav;clearAll();draw()}if(o.id)show(o.id);if(o.panel!==undefined)panel(o.panel)});
$('clear').onclick=()=>{clearAll();chosen=2;draw()};
$('search').oninput=draw;$('kind').onchange=$('source').onchange=draw;
const first=location.hash.slice(1);if(registry.has(first)&&!registry.get(first).p.length)chosen=2;draw();if(first)show(first);
</script></html>
