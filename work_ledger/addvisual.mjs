const vv=JSON.parse(await fs.readFile(new URL('figwork/visual.json',base),'utf8'));
const thumbs=JSON.parse(await fs.readFile(new URL('figwork/thumbs.json',base),'utf8'));
const {pairs,rs,pm,scope}=vv;
const [home,sample,figs,review,coverage]=addition;
const jump=(sh,c,t)=>H("#'"+sh+"'!"+c,t);
const lr=(sid)=>Number(sid.slice(1))+1;
const figrow=id=>rs.findIndex(x=>x.id===id)+2;
const jumpFig=(id,txt=id)=>jump("逐图登记","A"+figrow(id),txt);
const jumpSource=id=>'=HYPERLINK("#\'来源清单\'!A"&(MATCH("'+id+'",\'来源清单\'!$A$2:$A$156,0)+1),"'+id+'")';
const jumpPair=id=>jump("图文样本","A"+(Number(id.slice(1))+1),id);
function picture(s,row,col,file,w,h){
 const [iw,ih,dataUrl]=thumbs[file],k=Math.min((w-20)/iw,(h-14)/ih),widthPx=Math.round(iw*k),heightPx=Math.round(ih*k);
 s.images.add({dataUrl,anchor:{from:{row,col,rowOffsetPx:Math.round((h-heightPx)/2),colOffsetPx:Math.round((w-widthPx)/2)},extent:{widthPx,heightPx}}});
}
const anchorFont={...font(blue,10,true),underline:'single'};
const top=(sheet,heads,ds,widths,ht,idx=-1,paths=null,editable=-1,table='')=>{
 const h=heads.split('|'),n=ds.length,m=h.length;
 if(widths.length!==m||ds.some(r=>r.length!==m))throw Error(sheet.name+' column mismatch');
 const R=(i,j,x,y)=>sheet.getRangeByIndexes(i,j,x,y);
 const colR=j=>R(1,j,n,1),rowR=i=>R(i,0,1,m);
 R(0,0,n+1,m).values=[h,...ds.map(r=>r.map(v=>typeof v==='string'&&v.startsWith('=')?'':v))];
 if(table){const tb=sheet.tables.add('A1:'+cols[m-1]+(n+1),true,table);tb.style='TableStyleLight9';tb.showFilterButton=true}
 R(0,0,n+1,m).format.font=font();R(0,0,n+1,m).format.wrapText=true;R(0,0,n+1,m).format.verticalAlignment='center';
 widths.forEach((w,i)=>{R(0,i,n+1,1).format.columnWidthPx=w});
 R(1,0,n,1).format.rowHeightPx=ht;
 rowR(0).format.rowHeightPx=42;prep(rowR(0),navy,white,10,true);
 if(!table)for(let j=1;j<=n;j+=2)rowR(j).format.fill='#EFF5F7';
 if(idx>=0){
  prep(colR(idx),'#DFE9EF',muted,10);colR(idx).format.horizontalAlignment='center';
  paths.forEach((path,i)=>{if(path)picture(sheet,i+1,idx,path,widths[idx],ht)});
 }
 prep(colR(0),sage,teal,10,true);
 if(editable>=0){
  prep(R(0,editable,1,4),'#784C14',white,10,true);
  prep(R(1,editable,n,4),amber,blue,10);
  colR(editable).dataValidation={rule:{type:'list',values:['待专业复核','通过','退回','暂缓']}};
  colR(editable+2).setNumberFormat('yyyy-mm-dd');
 }
 for(let j=0;j<m;j++){
  if(!ds.some(d=>String(d[j]).startsWith('=')))continue;
  colR(j).format.font=anchorFont;
  for(let a=0;a<n;){
   if(!String(ds[a][j]).startsWith('=')){a++;continue}
   let e=a+1;while(e<n&&String(ds[e][j]).startsWith('='))e++;
   R(a+1,j,e-a,1).formulas=ds.slice(a,e).map(d=>[d[j]]);a=e;
  }
 }
 sheet.freezePanes.freezeRows(1);sheet.freezePanes.freezeColumns(idx===1?2:1);
 console.log('added',sheet.name,n);
};
const pr=pairs.map(r=>[r.id,'',jumpFig(r.figure),r.where,r.target,r.condition,r.state,r.zh,r.en,H(r.file,r.scope==='PDF 子图'?'打开子图':'看整图'),r.topic,r.purpose,jumpSource(r.source),r.source_loc,r.license,'待专业复核',null,null,null,r.family,r.sha256,r.file]);
top(sample,'样本号|图像预览|整图索引|面板|目标|成像条件|图中表现|中文候选描述|英文候选描述|查看图像|主题|具体用途|来源号|图注位置|许可线索|审核状态|复核人|审核日期|修改记录|来源分组|配对图片 SHA-256|图片路径',pr,[86,192,125,104,130,148,130,255,321,113,140,175,98,264,161,125,101,125,241,123,240,246],146,1,pairs.map(x=>x.file),15);
const sorted=rs.map(r=>[r.id,r.path?'':'暂无本地图',r.lab,r.typ,jumpSource(r.source),r.path?H(r.path,'看大图'):'待补',r.pairids.length?jumpPair(r.pairids[0]):'—',r.topic||r.subject,r.displaycap.length>200?r.displaycap.slice(0,194)+'…':r.displaycap,r.use,r.loc,H(r.file,r.page?'PDF · p.'+r.page:'源文件'),r.evid,r.version,r.lic,r.cites,r.why||'—',r.pairids.join(' / ')||'—',r.title,H(r.pageurl,'来源页面'),r.url,r.path||'—',r.sha||'—',r.caption_file,r.caption_hash||'—']);
top(figs,'图件 ID|整图预览|原图号|图件类型|来源号|本地原图|首条样本|主题或检索题|图注开头或短摘｜全文回源|计划用途|原文定位|查来源|获取状态|版本|许可线索|首作者与年|缺图原因|全部样本 ID|原文题名|原始入口|来源文件网址|本地图片|图片 SHA-256|图注所在文件|图注提取文本 SHA-256',sorted,[121,204,120,124,88,90,94,181,360,230,245,112,113,133,144,214,186,190,342,124,295,240,273,233,284],144,1,rs.map(r=>r.path));
const links=pm.map(r=>[r.id,jumpSource(r.src),r.xid,r.zh,r.kind,r.related?jumpFig(r.related):'—',r.additional?jumpFig(r.additional.split('、')[0],r.additional):'—',r.review,'未直接配对','暂不入训',r.en]);
top(review,'试点 ID|来源号|原摘录|原中文合成句|图像证据|同源图|其他参考图|未直接配对的原因|配对结论|训练状态|原英文合成句',links,[154,92,100,283,141,125,148,368,135,110,330],117,-1,null,-1,'VisualPilot');
const coverds=scope.map(r=>{const first=rs.find(x=>x.source===r.s);return [jumpSource(r.s),r.label,r.type,r.state,r.figs,r.local,r.missing,r.matched,first?jumpFig(first.id):'—',r.notes,H(r.url,'在线入口'),r.title]});
top(coverage,'来源号|资料检索题|类型|来源状态|登记图件|有图|缺图|配对描述|首个登记图|本次覆盖说明|原始入口|题名',coverds,[98,218,113,130,108,87,87,109,129,295,116,385],84,-1,null,-1,'VisualCoverage');
const getH=a=>home.getRange(a);
if(typeof inventory!=='undefined'){
 const view=wb.worksheets.add('伪影与对照');view.showGridLines=false;
 const focus=(await fs.readFile(new URL('../bank/audit/ct_focus.jsonl',base),'utf8')).trim().split(/\r?\n/).map(x=>JSON.parse(x));
 const display=focus.map(x=>[x.id,'',x.review_target,x.where,x.zh,x.reference_id?H(x.input_files[0],x.reference_id):'—',H(x.file,'查看主图'),jumpFig(x.figure),x.en,x.purpose,x.status,x.source_loc,x.license]);
 top(view,'记录号|主图预览|核对内容|面板范围|中文候选描述|先看参照|主图原件|回查整图|英文候选描述|用途|状态|原文位置|许可线索',display,[85,209,193,116,262,103,106,126,305,154,136,229,114],158,1,focus.map(x=>x.file));
}
const band=(a,t,bg,fg=ink,sz=10,b=false,align='left')=>{
 const r=getH(a);if(a.includes(':'))r.merge();prep(r,bg,fg,sz,b);r.format.horizontalAlignment=align;
 const c=getH(a.split(':')[0]);if(typeof t==='string'&&t.startsWith('=')){c.formulas=[[t]];if(t.startsWith('=HYPERLINK'))c.format.font={...font(fg,sz,b),underline:'single'}}
 else c.values=[[t]];return c;
};
getH('A1:K24').format.fill=white;[22,118,119,114,119,118,119,114,119,145,22].forEach((w,j)=>getH(col(j)+'1:'+col(j)+'24').format.columnWidthPx=w);
getH('A1:K24').format.rowHeightPx=33;
for(let [i,h] of [[1,13],[2,53],[3,36],[4,9],[6,46],[7,10],[9,199],[10,36],[11,52],[12,9],[19,9],[23,44],[24,10]])getH('A'+i+':K'+i).format.rowHeightPx=h;
band('B2:J2','   CT 伪影   /   文献图谱与双语语料台账',navy,white,18,true);
band('B3:J3','   2026-12-13    ·    论文插图与教材图例    /    蓝色下划线可跳转    /    图文说明待专业复核    /    未使用本地患者扫描数据',pale,muted,10);
const cards=[['B','C','登记图件',"=COUNTA('逐图登记'!A2:A422)"],['D','E','本地整图',"=SUM('取图范围'!F2:F156)"],['F','G','缺图记录',"=SUM('取图范围'!G2:G156)"],['H','I','双语候选',"=COUNTA('图文样本'!A2:A46)"],['J','J','复核通过',"=COUNTIF('图文样本'!P2:P46,\"通过\")"]];
cards.forEach(([x,y,t,f],i)=>{const cells=n=>x===y?x+n:x+n+':'+y+n;band(cells(5),t,i===2?'#875520':i%2?teal:navy,white,10,true,'center');band(cells(6),f,i===2?amber:i%2?sage:pale,i===2?rust:teal,16,true,'center')});
band('B8:J8','   R008    /    同一篇论文的三个观察目标     ·     点击下方图名查看每组 A–D 子图及描述',teal,white,11,true);
[['B','D','图 4   活动舌','常规扫描中舌体受遮挡，张口位显示较清楚。'],['E','G','图 5   腭扁桃体','校正后目标部分可见，纹理模糊仍需单独记录。'],['H','J','图 6   口底和舌外肌','张口位反而出现明显条纹。此图的面板顺序与前两图不同。']].forEach(([x,y,title,summary],i)=>{
 const area=n=>x+n+':'+y+n;
 band(area(9),'','#DFE9EF');picture(home,8,1+3*i,'figures/R008-F0'+(i+4)+'.jpg',[351,356,378][i],199);
 band(area(10),jump('图文样本','A'+(2+i*4),title),sage,blue,11,true,'center');
 band(area(11),summary,pale,ink,10,false,'center');
});
band('B13:J13','   查证路径    /    优先核对图件 ID、面板字母和目标部位',navy,white,11,true);
const jumpList=[
 ['图文样本','从 V001 开始。前 12 条有独立子图，其他条目按面板或图组定位。中文、英文与图注分栏保存。'],
 ['逐图登记','每幅整图有独立编号和缩略图，可回查来源、图注、用途、版本和文件哈希。图号以原图号列为准。'],
 ['试点核查','原 24 条合成句仅关联相关图或标记缺口，未将任何一条追认为真实图像标签。'],
 ['取图范围','筛选 155 项来源，逐项核对有图、缺图及未提取原因。作者稿与预印本分别登记。'],
 ['生产总览','进入原有十张表，查文献摘录、1,377 条旧版合成句、365 个底稿片段及获取日志。']];
jumpList.forEach(([t,desc],j)=>{const n=j+14;band('B'+n+':C'+n,jump(t,'A1',t),sage,blue,11,true,'center');band('D'+n+':J'+n,'  '+desc,j%2?pale:'#F6F8FA',ink)});
band('B20:C20',H('gallery.html','打开离线图库'),teal,white,11,true,'center');
band('D20:J20','  整包解压后打开 gallery.html。可按图号、来源、伪影、图件类型和有无配对检索。',sage,teal,10,true);
band('B21:J21','   整图、子图、描述分别计数。同一张图可有多条描述，附带的统计图、方法图和模拟图均有单独分类。',pale,muted);
band('B22:J22','   缩略图按初始行固定。检索或排序请使用图库和取图范围，避免在含图片的表上直接移动行。',pale,muted);
band('B23:J23','   复核前不入训。来源许可仅作查证线索，单图署名和第三方材料需另查。展示的是论文选图，不能替代完整序列。',amber,rust);
wb.recalculate();
console.log('kpi',getH('B6:J6').values);
const kk=[421,382,39,45,0];
cards.forEach(([x],i)=>{if(getH(x+6).values[0][0]!==kk[i])throw Error('bad count '+x)});
for(const [i,a] of ['A1:K24','A1:H4','A2:I4','A1:H4','A1:J5'].entries()){
 const img=await wb.render({sheetName:addition[i].name,range:a,scale:0.94,format:'png'});
 await fs.writeFile(new URL('figwork/visual'+i+'.png',base),new Uint8Array(await img.arrayBuffer()));
}
console.log((await wb.inspect({kind:'region',range:'图文样本!A1:H3',maxChars:300})).ndjson);
console.log('export visual');
await (await SpreadsheetFile.exportXlsx(wb)).save('work_ledger/figwork/CT_QC_ledger.xlsx');
