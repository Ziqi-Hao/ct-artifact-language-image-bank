// Run from repository root with an installed Playwright and Chromium.
import {chromium} from "playwright";
import {pathToFileURL}from "node:url";
const browser=await chromium.launch({headless:true,...(process.env.CHROME_PATH?{executablePath:process.env.CHROME_PATH}:{})});
try{
 for(const name of process.argv.slice(2).length?process.argv.slice(2):["bank"]){
  const pub=name==="bank",page=await browser.newPage({viewport:{width:1366,height:920}}),err=[];
  const file=pathToFileURL(name+"/gallery.html").href;
  page.on("pageerror",e=>err.push(e.message));
  page.on("requestfailed",r=>{if(!r.failure().errorText.includes('ABORTED'))err.push(r.url())});
  page.setDefaultTimeout(6000);await page.goto(file);
  async function verify(n){const actual=await page.locator('#cards article').count();if(actual!==n)throw Error('count '+actual+' expected '+n)}
  await verify(pub?13:124);
  if(pub){
   const active=await page.locator('#cards .picture').evaluateAll(list=>list.map(b=>b.dataset.id));
   if(active.includes('R008-F03')||active.includes('R072-F02')||!active.includes('R020-F01'))throw Error('wrong focus');
  }
  await page.locator('[data-id="R008-F04"]').first().click();
  await page.locator('.sub [data-panel="V003"]').click();
  if(await page.locator('.pair.selected').getAttribute('data-key')!=='V003')throw Error('wrong selected pair');
  await page.locator('#close').click();
  for(let [i,n]of [[1,pub?86:382],[2,421],[3,39],[4,3],[5,124],...(pub?[[6,296],[7,28],[8,3],[9,42]]:[])]){
   await page.locator('[data-nav="'+i+'"]').click();await verify(n)
  }
  await page.locator('#search').fill('R008');if(!pub)await verify(4);
  await page.locator('#clear').click();
  if(pub){await verify(13);await page.locator('[data-nav="1"]').click()}
  await page.locator('#search').fill('V140');await verify(1);
  await page.locator('#cards .picture').first().click();
  if(!(await page.locator('.info').innerText()).includes('DLIR')&&!(await page.locator('.info').innerText()).includes('深度学习重建'))throw Error('wrong caption');
  await page.locator('#close').click();await page.setViewportSize({width:390,height:844});
  if(await page.evaluate(()=>document.documentElement.scrollWidth)>390)throw Error('overflow');
  const bad=await page.evaluate(async()=>{let miss=[];for(let i=0;i<rs.length;i+=15)await Promise.all(rs.slice(i,i+15).map(async x=>{if(!x.path)return;let photo=new Image();photo.src=x.path;await photo.decode();if(photo.naturalWidth!==x.w||photo.naturalHeight!==x.h)miss.push(x.id)}));return miss});
  if(err.length||bad.length)throw Error(JSON.stringify([err.slice(0,5),bad.slice(0,5)]));console.log(name,'passed');
  await page.close();
 }
}finally{await browser.close()}
