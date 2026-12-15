// Shared inventory for the GitHub evidence workbook and the local VLM workbook.
import fs from 'node:fs/promises';

async function rows(file) {
  const text=await fs.readFile(new URL('../'+file,import.meta.url),'utf8');
  return text.trim().split(/\r?\n/).map(line=>JSON.parse(line));
}
const distinct=(items,key)=>new Set(items.map(r=>r[key])).size;
const count=(items,key,val)=>items.filter(r=>r[key]===val).length;
function summarize(figures,pairs,publicOnly) {
  const images=figures.filter(f=>publicOnly?f.path:f.archive_path);
  const matches=pairs.filter(p=>publicOnly?p.file:p.archive_file);
  const parents=new Set(matches.map(p=>p.figure));
  const unmatched=images.filter(f=>!parents.has(f.id));
  if (distinct(images,'sha')!==images.length || distinct(matches,'id')!==matches.length ||
      images.length!==parents.size+unmatched.length || matches.some(p=>!p.zh || !p.en)) {
    throw Error('Check figure hashes, text fields and parent assignments');
  }
  return {images, matches, parents, unmatched};
}

export async function writeInventory(wb,sheet,{vlm=false,preview}={}) {
  const figures=await rows('bank/audit/figures.jsonl');
  const pairs=await rows('bank/audit/pairs.jsonl');
  const texts=await rows('data/v2/ct_qc_bilingual.jsonl');
  const pilot=await rows('provenance/pilot_24.jsonl');
  const all=[...texts,...pilot];
  if (distinct(all,'id')!==all.length || new Set(all.map(t=>JSON.stringify([t.zh,t.en]))).size!==all.length) {
    throw Error('Text IDs and bilingual content must be deduplicated before counting');
  }
  const local=summarize(figures,pairs,false), git=summarize(figures,pairs,true);
  const navy='#103248',ink='#1B394C',teal='#056B63',blue='#095F96',muted='#496478';
  const pale='#EDF4F7',mint='#DBF2EB',white='#FFFFFF',amber='#FFF2DC',rust='#854709';
  const R=a=>sheet.getRange(a);
  sheet.showGridLines=false;
  R('A1:H33').format.fill=white;
  R('A1:H33').format.rowHeightPx=31;
  [18,192,75,126,130,114,481,18].forEach((w,i)=>sheet.getRangeByIndexes(0,i,1,1).format.columnWidthPx=w);
  for (const [row,px] of [[1,10],[2,46],[3,32],[4,9],[5,34],[6,53],[7,53],[8,53],[9,38],[10,10],[11,33],[18,10],[19,33],[24,10],[25,33],[30,10],[31,42],[32,43]]) R('A'+row).format.rowHeightPx=px;
  const cell=(address,value,fill=white,color=ink,size=10,bold=false,align='left')=>{
    const r=R(address);
    if(address.includes(':'))r.merge();
    const v=R(address.split(':')[0]);
    if(typeof value==='string'&&value.startsWith('='))v.formulas=[[value]];
    else v.values=[[value]];
    r.format.fill=fill;
    r.format.font={name:'Microsoft YaHei',size,color,bold};
    r.format.wrapText=true;r.format.verticalAlignment='center';r.format.horizontalAlignment=align;
  };
  const jump=(tab,label)=>'=HYPERLINK("#\''+tab+'\'!A1","'+label+'")';
  const band=(i,title)=>cell('B'+i+':G'+i,'   '+title,navy,white,11,true);
  const entry=(i,label,unit,left,right,detail,marked=false)=>{
    const bg=i%2?'#F7FAFC':pale;
    cell('B'+i,label,bg,marked?navy:ink,marked?13:10,true,'center');
    cell('C'+i,unit,bg,muted,10,false,'center');
    cell('D'+i,left,marked?mint:bg,teal,marked?18:11,true,'center');
    cell('E'+i,right,marked?'#DDECF9':bg,blue,marked?18:11,true,'center');
    cell('F'+i,'=D'+i+'-E'+i,bg,muted,marked?13:10,false,'center');
    R('D'+i+':F'+i).setNumberFormat('#,##0');
    cell('G'+i,'  '+detail,bg,ink,10);
  };
  cell('B2:F2','CT 伪影库   /   数据总览',white,navy,18,true);
  cell('G2',jump(vlm?'首页':'伪影与对照',vlm?'进入图文台账与复核入口  →':'先看伪影与对照  /  13 幅整图 · 25 条描述  →'),mint,blue,11,true,'center');
  cell('B3:G3','2026-12-15     ·     GitHub 只计有实际文件的记录。纯图像只计通过题材筛选的未配文重建图。中英文合计一次，三行单位不同。',white,muted,10);
  ['数据类型','单位','全库已取得','GitHub 可用','仅本地','统计规则'].forEach((v,i)=>cell('BCDEFG'[i]+'5',v,navy,white,11,true,'center'));
  const pairTab=vlm?'双语问答':'图文样本';
  const last=pairs.length+1;
  const presence=vlm?'图文对照':'图文样本';
  const col=vlm?'Q':'W';
  entry(6,'图文对','组',"=COUNTA('"+pairTab+"'!A2:A"+last+")",
    "=COUNTIF('"+presence+"'!"+col+"2:"+col+last+',"仓库有图")',
    '按记录号计，同图可有多条描述。缺图的索引不另算纯文本。',true);
  entry(7,'纯文本 · 主库','条','=SUM(D26:D27)','=SUM(E26:E27)','按双语文本编号去重。另有 '+pilot.length+' 条试点，含试点共 '+all.length.toLocaleString('en-US')+' 条。',true);
  entry(8,'纯图像 · 未配文','幅','=D12-D13-SUM(D14:D17)','=E12-E13-SUM(E14:E17)','仅保留含重建画面的三幅图。仍有标记或混合面板，须复核。',true);
  cell('B9:G9','  已排除统计图、流程图和文档。图文总量含体模、方法与对照记录。请优先查看伪影与对照，所有候选仍待复核。',amber,rust,10,true);
  band(11,'01    整图核算     /     已取得整图减去已配文与仅归档图，得到待配文影像');
  entry(12,'已取得整图','幅',local.images.length,git.images.length,'按文件哈希核对整图。单独截取的 12 个子图不重复统计。');
  entry(13,'已配文整图','幅',local.parents.size,git.parents.size,'一个原图号只计一次。子图配文也归到对应整图。');
  const types=['图表与统计','方法与示意','混合图与标注','文档与其他'];
  const details=['曲线、量表及结果图，适合核查指标。','流程、设备及实验设计，适合核对方法。','原图与标记或结果拼排，需按面板复核。','其他有图记录，具体内容可按图号核查。'];
  const archived=stats=>stats.unmatched.filter(f=>f.collection==='归档索引');
  types.forEach((type,i)=>entry(i+14,'仅归档 · '+type,'幅',count(archived(local),'modality_scope',type),count(archived(git),'modality_scope',type),details[i]));
  band(19,'02    图文对核算     /     同一组数据按不同维度查看');
  entry(20,'贡献图文的来源','项',distinct(local.matches,'source'),distinct(git.matches,'source'),'按 R 号去重。论文的 PDF 和 XML 对应同一来源。');
  entry(21,'配对主图文件','份',distinct(local.matches,'sha256'),distinct(git.matches,'sha256'),'含独立子图。同一文件有多条描述时只计一次。');
  entry(22,'其中 CT 示例','组',count(local.matches,'modality_scope','CT 示例'),count(git.matches,'modality_scope','CT 示例'),'按图文对的资料类型统计，不能推断独立病例数。');
  entry(23,'其他图文对','组','=D6-D22','=E6-E22','包括体模、模拟、热图、装置、带标注图组及实测重建。');
  band(25,'03    纯文本核算     /     主库与早期试点分列');
  entry(26,'主库 · 逐条编写','条',count(texts,'origin','authored'),'=D26','包含观察、分级、否定和不确定描述。');
  entry(27,'主库 · 规则组合','条',count(texts,'origin','composed'),'=D27','按底稿生成分级、检索、共现及质量对照等文本。');
  entry(28,'早期试点','条',vlm?pilot.length:"=COUNTA('试点核查'!A2:A"+(pilot.length+1)+")",'=D28','独立语义对照，没有直接配图。已核对与主库的双语内容无重复。');
  entry(29,'纯文本 · 含试点','条','=D7+D28','=E7+E28','主库与早期试点合计。图注、翻译、问答改写和错配反例不重复计数。');
  cell('B31:C31',jump(vlm?'图文对照':'图文样本','查图文对'),mint,blue,11,true,'center');
  cell('D31:F31',jump(vlm?'来源贡献':'逐句流水',vlm?'查来源贡献':'查纯文本'),mint,blue,11,true,'center');
  cell('G31',jump(vlm?'书目范围':'逐图登记',vlm?'查看书目与原库存图数':'查整图与配对编号'),mint,blue,11,true,'center');
  const missing=figures.length-local.images.length;
  cell('B32:G32','  '+figures.length+' 幅登记图中有 '+missing+' 幅未取得文件，已从统计中剔除。'+
    (vlm?'此表统计整个项目。V3 资料包仅携带已配文的图像及关联原件，纯文本与未配文图见原库。':'待配文影像为 R097-F03、R100-F01、R128-F02。原论文内的统计图仅保留原文与索引。'),pale,muted,10);
  sheet.freezePanes.freezeRows(5);
  wb.recalculate();
  const get=a=>R(a).values[0][0];
  for(const [c,stats] of [['D',local],['E',git]]) {
    if(get(c+'6')!==stats.matches.length || get(c+'7')!==texts.length || get(c+'8')!==count(stats.unmatched,'collection','影像待配文') ||
       get(c+'29')!==all.length || types.reduce((sum,_,i)=>sum+get(c+(i+14)),get(c+'8'))!==stats.unmatched.length)
      throw Error('Inventory does not reconcile for '+c+' '+JSON.stringify(R('D6:F8').values));
  }
  const audit=await wb.inspect({kind:'table',range:'数据总览!B5:G8',include:'values,formulas',tableMaxRows:4,tableMaxCols:6,maxChars:750});
  console.log(audit.ndjson);
  if(preview){
    const blob=await wb.render({sheetName:sheet.name,range:'A1:H32',scale:0.92,format:'png'});
    await fs.writeFile(preview,new Uint8Array(await blob.arrayBuffer()));
  }
}
