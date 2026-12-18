// From the repository root, run python pipeline/release_views.py to refresh
// the thumbnail cache, then node work_ledger/two_sheets.mjs with @oai/artifact-tool.
// Review the previews, copy work_ledger/figwork/CT.xlsx to bank/CT_VLM.xlsx,
// refresh bank/SHA256SUMS.txt and run python pipeline/two_sets.py --pack.
import fs from 'node:fs/promises';
import { Workbook, SpreadsheetFile } from '@oai/artifact-tool';

const base=new URL('./',import.meta.url), local=name=>new URL(name,base);
const read=async name=>(await fs.readFile(local('../bank/'+name+'.jsonl'),'utf8')).trim().split(/\r?\n/).map(JSON.parse);
const qa=await read('vqa'), articles=await read('text');
const thumbs=JSON.parse(await fs.readFile(local('figwork/github/thumbs.json'),'utf8'));
const wb=Workbook.create();
const v=wb.worksheets.add('论文图像 VQA'),t=wb.worksheets.add('伪影知识');
const navy='#113349',ink='#203B4B',deep='#00675F',link='#075F94';
const white='#FFFFFF',pale='#F0F6F9',mint='#DFF3EE',mist='#F2FAF7';
const font=(color,size=10,bold=false)=>({name:'Microsoft YaHei',size,color,bold});
function format(r,bg,fg=ink,size=10,bold=false,align='left'){
 r.format.fill=bg;r.format.font=font(fg,size,bold);r.format.wrapText=true;
 r.format.horizontalAlignment=align;r.format.verticalAlignment='center';
}
function headline(sh,range,value,...styles){
 const r=sh.getRange(range);r.merge();sh.getRange(range.split(':')[0]).values=[[value]];format(r,...styles);
}
function header(sh,widths,labels,title,subtitle,n){
 sh.showGridLines=false;
 const last='ABCDEFGHIJKLMNOPQRSTUVWXYZ'[widths.length-1];
 widths.forEach((w,j)=>sh.getRangeByIndexes(0,j,n+4,1).format.columnWidthPx=w);
 [46,34,8,38].forEach((px,i)=>sh.getRange('A'+(i+1)).format.rowHeightPx=px);
 headline(sh,'A1:'+last+'1',title,white,navy,17,true);
 headline(sh,'A2:'+last+'2',subtitle,mint,deep,10);
 const bar=sh.getRange('A4:'+last+'4'); bar.values=[labels];format(bar,navy,white,10,true,'center');
 sh.freezePanes.freezeRows(sh===t?2:4);sh.freezePanes.freezeColumns(1);
}
const quote=s=>'"'+String(s).replaceAll('"','""')+'"';
function jump(sh,cell,target,caption){
 const r=sh.getRange(cell);r.formulas=[['=HYPERLINK('+quote(target)+','+quote(caption)+')']];
 r.format.font={...font(link,10,true),underline:'single'};r.format.horizontalAlignment='center';
}
const figs=[...new Set(qa.map(q=>q.image))],papers=new Set(qa.map(q=>q.source.paper_id));
header(v,[318,71,12,252,16,284,117,159],['论文原图','题号','','问题','','参考答案','看原图','查论文'],
 '  01    论文图像问答',
 '   '+papers.size+' 篇论文  ·  '+figs.length+' 幅原图  ·  '+qa.length+' 道题      每道题只看左侧一幅整图。蓝字可打开大图和文献。模拟图已标明，答案待专业复核。',qa.length);
let row=5;
for(const [k,image] of figs.entries()){
 const set=qa.filter(p=>p.image===image);
 const [width,height,dataUrl]=thumbs[image];
 const h=set.length>2?88:set.length===2?118:Math.min(252,Math.max(140,Math.round(height*296/width)+22));
 const areaH=set.length*h;
 const scale=Math.min(296/width,(areaH-16)/height);
 const wpx=Math.round(width*scale),hpx=Math.round(height*scale);
 const start=row;
 for(const [j,q] of set.entries()){
  if(qa[row-5].id!==q.id)throw Error('Rows must be contiguous by figure');
  const r=v.getRange('A'+row+':H'+row);
  r.values=[[null,q.id,null,q.question,null,q.answer,null,null]];
  format(r,j%2?pale:white,ink,11);r.format.rowHeightPx=h;
  format(v.getRange('B'+row),k%2?mint:'#E1EEF5',deep,10,true,'center');
  const s=q.source,fig='图 '+s.figure.match(/\d+/)[0];
  jump(v,'G'+row,image,s.origin==='论文 CT 图例'?'打开整图':s.origin);
  jump(v,'H'+row,s.url,s.author+' '+s.year+' · '+fig);
  row++;
 }
 const bg=v.getRange('A'+start+':A'+(row-1));bg.format.fill=k%2?'#DDE8ED':'#EAF0F3';
 v.images.add({dataUrl,anchor:{from:{row:start-1,col:0,rowOffsetPx:Math.round((areaH-hpx)/2),colOffsetPx:Math.round((318-wpx)/2)},extent:{widthPx:wpx,heightPx:hpx}}});
}
const topics=Array.from(new Set(articles.map(x=>x.topic_id)));
const kinds=['mechanism','conditions','visibility','example'];
const sources=new Set(articles.flatMap(x=>x.sources.map(s=>s.url)));
const reviewRoles={algorithm:'校正算法',protocol:'实验与采集设置',validation:'评估建议',limitation:'适用局限',training:'训练数据构造',finding:'研究结果'};
const studyBasis={method:'方法',result:'报告结果',inference:'原理推断',proposal:'建议验证'};
const classFocus={site:'部位与形态',diff:'鉴别与反例',mixed:'多伪影并存',post:'校正前后',param:'参数与机制'};
const tags={parameter:'参数变化',anatomy:'解剖与位置',differential:'相似表现',
 pattern:'识别表现',evidence:'证据判断',terminology:'规范表述',verification:'核对方法',impact:'局部影响'};
const startQA=5+topics.length*2;
const nQuestions=articles.filter(x=>x.format==='qa').length;
const extra=articles.filter(x=>x.passage);
const startRead=startQA+topics.length+nQuestions;
const labels={lesson:'新编短文',context:'问答改写',finding:'情境笔记',contrast:'情境对照',joint:'并存表现',distinction:'跨类辨析'};
const basis={synthesis:'原理归纳',inference:'原理推断',source_summary:'原题归纳',proposal:'评估建议',
 teaching:'教学情境',method:'文献方法',result:'文献结果'};
const target=n=>"#'伪影知识'!A"+n;
header(t,[158,15,299,18,293,18,293,18,299],
 ['点击主题读短文','','怎样形成','','什么情况下容易出现','','在哪里看得更清楚','','对照举例'],
 '  02    CT 伪影知识与文字问答',
 '   '+topics.length+' 个主题  ·  '+(articles.length-nQuestions)+' 段短文  ·  '+nQuestions+' 道文字题  ·  '+sources.size+' 项资料      点主题读新增短文，点下方题数查看问答。教学情境可复用原题，均待专业复核。',topics.length*4+nQuestions+extra.length);
let nextHeader=startQA, nextRead=startRead;
for(const [i,topic] of topics.entries()){
 const group=articles.filter(x=>x.topic_id===topic&&x.format==='passage'&&!x.passage);
 const prose=extra.filter(x=>x.topic_id===topic);
 const questions=articles.filter(x=>x.topic_id===topic&&x.format==='qa');
 const dest=nextHeader;
 nextHeader+=1+questions.length;
 if(group.length!==4||group.some((x,j)=>x.kind!==kinds[j]))throw Error(topic);
 const n=5+2*i, shade=i%2?pale:white;
 const row=t.getRange('A'+n+':I'+n), refs=t.getRange('A'+(n+1)+':I'+(n+1));
 const paragraphs=group.map(x=>x.text.split('\n')[1]);
 row.values=[[null,...paragraphs.flatMap(p=>[null,p])]];
 format(row,shade,ink,11);format(refs,shade,ink,10);
 row.format.rowHeightPx=Math.max(...paragraphs.map(p=>Math.ceil(p.length/18)))*21+24;
 refs.format.rowHeightPx=32;
 format(t.getRange('A'+n+':A'+(n+1)),i%2?mint:mist,deep,11,true,'center');
 jump(t,'A'+n,target(nextRead),group[0].type+'  ↓');
 jump(t,'A'+(n+1),target(dest),'查看 '+questions.length+' 道题 ↓');
 for(const [j,x] of group.entries()){
  const primary=x.sources[0];
  jump(t,'CEGI'[j]+(n+1),primary.url,primary.label);
 }
 const nav=t.getRange('A'+dest+':I'+dest);
 format(nav,navy,white,11,true,'center');nav.format.rowHeightPx=44;
 const firstClass=questions.findIndex(x=>x.kind==='classification');
 if(firstClass<0)throw Error(topic);
 headline(t,'C'+dest+':E'+dest,'',mist,link,11,true,'center');
 jump(t,'C'+dest,target(dest+1+firstClass),group[0].type+'    ·    跳到分类练习 ↓');
 t.getRange('G'+dest).values=[['参考答案']];
 t.getRange('I'+dest).values=[['主要参考文献']];
 format(t.getRange('A'+dest),mint);jump(t,'A'+dest,target(n),'↑ 返回本主题');
 for(const [j,x] of questions.entries()){
   const m=dest+j+1, bg=j%2?pale:white;
   const r=t.getRange('A'+m+':I'+m);
   format(r,bg,ink,11);
   r.format.rowHeightPx=24+22*Math.max(2,Math.ceil(x.question.length/35),Math.ceil(x.answer.length/17));
   const tag=x.classification?classFocus[x.classification.focus]:x.correction_review?reviewRoles[x.correction_review.role]:tags[x.kind];
   if(!tag)throw Error(x.id);
   t.getRange('A'+m).values=[[tag]];
   const study=x.kind==='study';
   format(t.getRange('A'+m),study?'#EDE9FB':x.seed_id?'#E1EEF5':mint,study?'#513788':x.seed_id?navy:deep,10,true,'center');
   if(x.classification) format(t.getRange('A'+m),'#FDE8D2','#843A0D',10,true,'center');
   headline(t,'C'+m+':E'+m,x.question,bg,ink,11);
   t.getRange('G'+m).values=[[x.answer]];
   const paper=x.sources[0];
   const note=x.classification?'教学题依据':study?(x.teaching_example?'教学演算':studyBasis[x.correction_review.basis]):x.seed_id?'情境题原理':'';
   jump(t,'I'+m,paper.url,paper.label+(note?' · '+note:''));
 }
 const h=nextRead++;
 const line=t.getRange('A'+h+':I'+h);
 format(line,navy,white,11,true,'center');line.format.rowHeightPx=44;
 format(t.getRange('A'+h),mint);jump(t,'A'+h,target(n),'↑ 返回本主题');
 headline(t,'C'+h+':E'+h,group[0].type+'  ·  新增 '+prose.length+' 段',navy,white,11,true,'center');
 t.getRange('G'+h).values=[['编写依据与原记录编号']];
 t.getRange('I'+h).values=[['主要参考资料与证据范围']];
 for(const [j,x] of prose.entries()){
   const m=nextRead++, bg=j%2?pale:white;
   const body=x.text.split('\n')[1], p=x.passage;
   const ids=p.reference_ids.map(k=>k.startsWith(topic+'.')?k.slice(topic.length+1):k);
   const src=basis[p.basis]+'\n'+ids.join(' · ');
   const r=t.getRange('A'+m+':I'+m);
   format(r,bg,ink,10);
   r.format.rowHeightPx=Math.max(84,22+21*Math.ceil(body.length/36),42+19*Math.ceil(ids.join(' · ').length/29));
   const tag=t.getRange('A'+m);
   tag.values=[[labels[x.kind]+'\n'+x.id]];
   const color=x.kind==='lesson'?[mint,deep]:x.kind==='context'?['#E1EEF5',navy]:['#FCF0DE','#854419'];
   format(tag,...color,10,true,'center');
   headline(t,'C'+m+':E'+m,body,bg,ink,11);
   t.getRange('G'+m).values=[[src]];
   const primary=x.sources[0];
   jump(t,'I'+m,primary.url,primary.label+(p.basis==='teaching'?' · 仅支持原理':' · 查看资料'));
 }
}
wb.recalculate();
for(const [i,sh,area] of [[1,v,'A1:H10'],[2,t,'A1:I10'],[3,t,'A73:I80'],[4,t,'A51:I55'],[5,t,'A'+(nextRead-6)+':I'+(nextRead-1)],[6,t,'A'+startRead+':I'+(startRead+10)]]){
 const png=await wb.render({sheetName:sh.name,range:area,scale:0.91,format:'png'});
 await fs.writeFile(local('figwork/preview_two_'+i+'.png'),new Uint8Array(await png.arrayBuffer()));
}
console.log((await wb.inspect({kind:'table',range:'论文图像 VQA!A4:H7',include:'values,formulas',tableMaxRows:4,tableMaxCols:8,maxChars:480})).ndjson);
console.log((await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:10},maxChars:700})).ndjson);
await (await SpreadsheetFile.exportXlsx(wb)).save('work_ledger/figwork/CT.xlsx');
