import {Workbook,SpreadsheetFile} from '@oai/artifact-tool';
import fs from 'node:fs/promises';
const base=new URL('./',import.meta.url), out=new URL('../outputs/ct_qc_ledger/',base);
const data=JSON.parse(await fs.readFile(new URL('dataset.json',base),'utf8'));
const wb=Workbook.create(), main=wb.worksheets.add('生产总览');
const navy='#12334B',ink='#1D354B',teal='#076B6C',cyan='#CFECE9',sage='#E4F4F1',pale='#EDF3F7',white='#FFFFFF',muted='#466072',amber='#FFF2D9',rust='#8C4D03',blue='#125B94';
const cols='ABCDEFGHIJKLMNOPQRSTUVWXYZ',font=(color=ink,size=10,bold=false)=>({name:'Microsoft YaHei',size,color,bold});
const H=(u,t)=>'=HYPERLINK("'+u.replaceAll('"','""')+'","'+t.replaceAll('"','""')+'")';
const col=n=>cols[n], sheets={};
const specs=[
['sources','来源清单','来源号|中文检索题|分类|获取状态|本地阅读|原始入口|摘录号|关联性质|项目拟用法与边界|主题|原题名|年份|文献类型|刊源或机构|作者或编者|DOI 或 ISBN|PMID|PMCID|原始网址|建议阅读位置|主题关联数|复核候选数|试点句数|版本及获取说明|来源卡片|阅读路径',[90,222,110,124,106,107,125,150,360,143,430,80,108,264,340,216,122,136,324,242,112,112,103,275,112,246],'E6',2],
['quotes','原文短摘','摘录号|来源号|原文短摘｜连续片段|取材位置|定位信息|在线核对|本地对照|项目解读或拟用法|证据组|使用边界|核对状态|核对人|核对日期|修订记录|摘录网址|本地对照文件|短摘 SHA-256',[97,86,367,135,240,107,112,324,98,292,119,117,133,248,305,270,280],'G6',2,10],
['pilot','试点对照','样本号|来源号|摘录号|判定问题|回答|中文合成句|原文支持的概念|不能推出的结论|英文合成句|类别|原证据定位|双语底稿行|结果文件行|预定用途|训练许可|复核状态|复核人|复核日期|修订记录',[152,89,90,245,96,322,269,268,386,166,264,267,266,237,110,114,112,135,250],'G6',1,15],
['v2','逐句流水','语料 ID|类型|中文合成句|底稿号|生成方式|生成规则|预定用途|标签与判断范围|程度|英文合成句|父句 ID|原始输入行|程序位置|原型主题来源号|后补复核候选号|逐句引文|句族 ID|依赖组 ID|所需证据|情境|输出行号|复核状态|复核人|复核日期|修订记录|类别代码',[218,111,354,145,114,262,238,226,85,432,247,274,241,194,306,106,218,244,191,147,108,112,120,139,235,240],'F6',1,21],
['inputs','底稿片段','底稿号|输入类型|实际取用的底稿内容｜项目编写|引用次数|文件行与列|查看文件|底稿整行 SHA-256|原始路径',[97,142,465,115,304,113,292,282],'F6',1],
['rules','生产规则','类型|产出条数|程序标识|生成方法|下游用途与限制|示例 ID|中文示例|示例程序行',[131,106,149,288,280,222,338,238],'E6',1],
['missing','待补全文','来源号|中文检索题|检索线索|未能落盘的原因|复查入口|建议操作|跟进状态|经办人|处理日期|补件路径或说明|原题名|DOI|推荐网址|OpenAlex 状态',[90,225,118,250,110,205,114,109,136,245,420,190,363,162],'G7',1,6],
['files','文件核验','来源号|打开文件|格式及版本|本地路径|页数|字节数|文件 SHA-256|下载原址',[91,110,213,249,80,130,313,358],'G6',1],
['attempts','获取日志','来源号|尝试序号|响应或异常|响应处置|请求地址｜本批次有记录的文件获取与查询',[99,110,172,177,548],'E7',1]];
const prep=(r,bg,fg,size,bold=false)=>{r.format.fill=bg;r.format.font=font(fg,size,bold);r.format.verticalAlignment='center';r.format.wrapText=true};
const letters=s=>Array.from(s).reduce((n,t)=>n+(/[\u2e80-\uffff]/.test(t)?1: /[A-Z]/.test(t)?.67:.53),0);
const vis=x=>x&&typeof x==='object'?x.t:String(x??'');
const header=spec=>spec[2].split('|');
const specBy=Object.fromEntries(specs.map(o=>[o[0],o]));
const rows=(k,c)=>"'"+specBy[k][1]+"'!$"+c+"$2:$"+c+'$'+(data[k].length+1);
const cnt=(k,c,p)=>'COUNTIF('+rows(k,c)+',"'+p+'")';
for(const spec of specs){
 const [k,title,_,widths,preview,fz,edit]=spec;
 const sh=wb.worksheets.add(title);sheets[k]=sh; sh.showGridLines=false;
 const head=header(spec),arr=data[k];const n=arr.length+1,m=head.length;
 if(m!==widths.length||arr.some(x=>x.length!==m))throw Error('width '+title);
 const area=sh.getRangeByIndexes(0,0,n,m),end=col(m-1)+n,body=sh.getRangeByIndexes(1,0,n-1,m);
 area.values=[head,...arr.map(row=>row.map(x=>x&&typeof x==='object'?x.t:x))];
 const tab=sh.tables.add('A1:'+end,true,'CtLog_'+k);tab.style='TableStyleLight9';tab.showFilterButton=true;tab.showTotals=false;
 area.format.font=font();area.format.wrapText=true;area.format.verticalAlignment='center';
 const column=(j)=>sh.getRangeByIndexes(1,j,n-1,1);
 widths.forEach((v,j)=>sh.getRangeByIndexes(0,j,n,1).format.columnWidthPx=v);
 sh.getRangeByIndexes(0,0,1,m).format.rowHeightPx=40;
 prep(sh.getRangeByIndexes(0,0,1,m),['v2','pilot','rules','inputs'].includes(k)?teal:navy,white,10,true);
 const heights=arr.map(r=>Math.min(320,Math.max(k==='attempts'?42:k==='v2'?82:64,Math.max(...r.map((t,j)=>vis(t).split('\n').reduce((a,ln)=>a+Math.max(1,Math.ceil(letters(ln)/((widths[j]-13)/14.1))),0)))*20+13)));
 for(let i=0;i<arr.length;){let e=i+1;while(e<arr.length&&heights[i]===heights[e])e++;sh.getRangeByIndexes(i+1,0,e-i,1).format.rowHeightPx=heights[i];i=e}
 const setcol=(j,bg,fg,b=false)=>{const r=column(j);if(bg)r.format.fill=bg;r.format.font=font(fg,10,b)};
 setcol(0,sage,teal,true);column(0).format.horizontalAlignment=k==='v2'?'left':'center';
 if(k==='sources'){setcol(3,pale,ink,true);setcol(8,'#F2F9F8',ink);column(11).setNumberFormat('0');for(let j=20;j<=22;j++)column(j).setNumberFormat('0');}
 if(k==='quotes'){setcol(2,'#F1F6FA',ink);setcol(7,'#EFF8F5',ink);setcol(1,null,muted,true)}
 if(k==='pilot'){setcol(5,'#F3F8FB',ink);setcol(4,'#E9EFF7',blue,true);setcol(7,amber,rust);setcol(14,amber,rust,true);}
 if(k==='v2'){setcol(2,'#F4F8FA',ink);setcol(3,null,teal,true);setcol(14,'#F2F5F8',muted);setcol(15,'#F8F0E3',rust);}
 if(k==='attempts'){column(1).format.horizontalAlignment='center';column(2).format.horizontalAlignment='center'}
 if(k==='files'){column(5).setNumberFormat('#,##0');column(4).format.horizontalAlignment='center';column(5).format.horizontalAlignment='center';setcol(6,pale,muted);}
 if(k==='inputs'){setcol(2,'#F4F8FA',ink);column(3).setNumberFormat('0');column(3).format.horizontalAlignment='center'}
 if(k==='rules'){column(1).formulas=arr.map(r=>['='+cnt('v2','B',r[0])]);setcol(1,pale,teal,true)}
 if(k==='missing'){setcol(2,'#FFF7E7',rust,true)}
 if(edit!==undefined){
  const range=sh.getRangeByIndexes(1,edit,n-1,4);
  range.format.fill=amber;range.format.font=font(blue);
  prep(sh.getRangeByIndexes(0,edit,1,4),'#83511C',white,10,true);
  const options=k==='missing'?['待补','处理中','已补待验','已核验','暂缓']:['待复核','通过','退回','暂缓'];
  column(edit).dataValidation={rule:{type:'list',values:options}};
  column(edit+2).setNumberFormat('yyyy-mm-dd');
 }
 for(let j=0;j<m;j++){
  if(!arr.some(r=>r[j]?.u))continue;
  const target=column(j);target.format.font={...font(blue,10,true),underline:'single'};target.format.horizontalAlignment='center';
  for(let i=0;i<arr.length;){
   if(!arr[i][j]?.u){i++;continue;}
   let z=i+1;while(z<arr.length&&arr[z][j]?.u)z++;
   sh.getRangeByIndexes(i+1,j,z-i,1).formulas=arr.slice(i,z).map(r=>[H(r[j].u,r[j].t)]);i=z;
  }
 }
 sh.freezePanes.freezeRows(1);sh.freezePanes.freezeColumns(fz);
 console.log('sheet',k,n)
}
for(const [k,j,target] of [['sources',6,'quotes'],['quotes',1,'sources'],['pilot',1,'sources'],['pilot',2,'quotes'],['missing',0,'sources'],['files',0,'sources'],['v2',3,'inputs']]){
 const cells=sheets[k].getRangeByIndexes(1,j,data[k].length,1), title=specBy[target][1];
 const fm=data[k].map(r=>{
  const id=r[j].split(/[、/]/)[0];
  return ['=HYPERLINK("#\''+title+'\'!A"&(MATCH("'+id+'",'+rows(target,'A')+',0)+1),"'+r[j]+'")'];
 });
 cells.formulas=fm;cells.format.font={...font(blue,10,true),underline:'single'};
}
main.showGridLines=false;
const a=addr=>main.getRange(addr);
const zone=(addr,txt,bg,fg=ink,sz=10,b=false,align='left')=>{
 const r=a(addr);if(addr.includes(':'))r.merge();prep(r,bg,fg,sz,b);r.format.horizontalAlignment=align;
 const c=a(addr.split(':')[0]);if(typeof txt==='string'&&txt.startsWith('='))c.formulas=[[txt]];else c.values=[[txt]];
 return c;
};
a('A1:I27').format.fill=white;[24,144,97,144,93,147,98,343,24].forEach((w,i)=>a(col(i)+'1:'+col(i)+'27').format.columnWidthPx=w);
a('A1:I27').format.rowHeightPx=32;
const height=(n,x)=>a('A'+n+':I'+n).format.rowHeightPx=x;
height(1,15);height(2,53);height(3,34);height(4,10);height(10,11);height(21,12);height(27,12);
zone('B2:H2','   CT 伪影语料    /    数据生产与来源台账',navy,white,17,true);
zone('B3:H3','   2026-12-13     采集快照      ·      中英双语合成文本      ·      未使用本地患者 CT 或真实报告      ·      试点与旧版分开统计',pale,muted,10);
zone('B5:H5','   01     记录范围与复核进度',teal,white,11,true);
const count=k=>'COUNTA('+rows(k,'A')+')';
const top=[
 ['全部来源',count('sources'),'论文',cnt('sources','C','论文'),'待补全文',cnt('missing','G','<>已核验'),'来源含书籍、技术报告和行业标准。'],
 ['有正文的论文',cnt('sources','C','论文')+'-'+cnt('sources','D','缺全文'),'其中预印本',cnt('sources','D','PDF 预印本'),'原文短摘',count('quotes'),'按来源号去重。获取情况按采集快照统计。'],
 ['旧版合成句',count('v2'),'AI 底稿',cnt('v2','E','AI 底稿'),'程序组合',cnt('v2','E','程序组合'),'原型主题与复核候选均未作为逐句引文。'],
 ['试点样本',count('pilot'),'短摘通过',cnt('quotes','K','通过'),'试点通过',cnt('pilot','P','通过'),'通过数随复核状态更新。试点暂不入训。']];
for(let i=0;i<4;i++){
 const n=i+6;height(n,37);
 for(let j=0;j<7;j++){const num=j%2===1;const warn=j===5&&i===0;
 const x=zone(col(j+1)+n,num?'='+top[i][j]:'  '+top[i][j],warn?amber:i%2?'#F4F8FA':'#E9F1F5',warn?rust:num?teal:j===6?muted:ink,num?13:10,num,num?'center':'left');if(num)x.setNumberFormat('#,##0');}
}
zone('B11:H11','   02     按编号追查来源     /     点击左侧表名跳转',teal,white,11,true);
const nav=[
['来源号 R001–R155','先查题名、获取状态、版本与项目拟用法。点击本地阅读或原始入口。'],
['摘录号 X001A–X155A','原文与项目解读分栏。R047 有两段，第二段为 X047B。'],
['样本号 E01-yes 等','每组含是、否和不确定三种回答。按摘录号查看概念证据。'],
['语料 ID → 底稿号','查看生成规则、父句、输出行及预定用途。旧版未建立逐句文献依据。'],
['底稿号 B001–B365','查看实际输入、引用次数、文件及行列号。底稿由项目编写。'],
['语料类型','按生产方法汇总条数，对照每类示例和使用限制。'],
['来源号 → 跟进状态','记录补件、经办人、日期及新文件位置。先核对题名和 DOI。'],
['来源号 → SHA-256','核对论文、试读本和报告的源文件。一篇可同时保留 PDF 和 XML。'],
['来源号 → 尝试序号','查询采集时的请求与响应。HTTP 200 也可能只返回网页。']];
specs.forEach(([k,sh],i)=>{
 const n=12+i,bg=i%2?'#F0F5F8':'#F9FBFC';
 zone('B'+n,'='+H("#'"+sh+"'!A1",sh),pale,blue,10,true,'center');
 zone('C'+n,'='+count(k),bg,teal,11,true,'center').setNumberFormat('#,##0');
 zone('D'+n+':E'+n,'  '+nav[i][0],bg,muted,10,true);
 zone('F'+n+':H'+n,'  '+nav[i][1],bg,ink,10);
});
zone('B22:H22','   03     先试一条，再批量复核',navy,white,11,true);
const notes=[
 ['示例','R008  →  X008A  →  E02-yes     牙科条纹强度和舌缘可见性分开记录。短摘支持概念，具体情境由项目构造。'],
 ['复核','蓝色下划线编号可跳转，多项定位到首项。浅黄色输入区填写复核状态、经办人、日期及理由，修改后另存新版本。'],
 ['使用边界','旧版输出行对应 data/v2/ct_qc_bilingual.jsonl。按依赖组防止母句泄漏，合成文本不能作为临床真值。'],
 ['本地阅读','将整包解压，保留工作簿与 papers、books、records 等目录的相对位置。也可在浏览器打开 index.html。']];
notes.forEach(([key,content],i)=>{const n=23+i;height(n,35);zone('B'+n,key,i===1?amber:sage,i===1?rust:teal,10,true,'center');zone('C'+n+':H'+n,'  '+content,'#F4F8FA',ink,10)});
wb.recalculate();
console.log('initial',JSON.stringify(a('B6:H9').values));
for(const [j,v]of [['C6',155],['E6',147],['G6',data.missing.length],['C7',147-data.missing.length],['E7',2],['G7',156],['C8',1377],['E8',230],['G8',1147],['C9',24],['E9',0],['G9',0]]) if(a(j).values[0][0]!==v)throw Error('total '+j+' '+a(j).values[0][0]);
const change=sheets.quotes.getRange('K2');change.values=[['通过']];wb.recalculate();if(a('E9').values[0][0]!==1)throw Error('edit test');
change.values=[['待复核']];wb.recalculate();if(a('E9').values[0][0]!==0)throw Error('reset test');
const check=await wb.inspect({kind:'region',range:'生产总览!B5:H9',maxChars:650}); console.log(check.ndjson);
for(const [i,x] of data.rules.entries())if(sheets.rules.getRange('B'+(i+2)).values[0][0]!==x[1])throw Error('recount');
await fs.mkdir(new URL('previews/',base),{recursive:true});
for(const [k,title,_,__,stop] of [['overview','生产总览',0,0,'I27'],...specs]){
 const pic=await wb.render({sheetName:title,range:'A1:'+stop,scale:1,format:'png'});
 await fs.writeFile(new URL('previews/'+k+'.png',base),new Uint8Array(await pic.arrayBuffer()));
}
console.log('exporting');
await(await SpreadsheetFile.exportXlsx(wb)).save('work_ledger/CT_QC_ledger.xlsx');
