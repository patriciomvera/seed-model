/* Browser checks for the all-case index, bounded panels and planned detailed views. */
const fs=require('node:fs'),path=require('node:path');
const {pathToFileURL}=require('node:url'),{chromium}=require('playwright');
(async()=>{
 const directory=path.resolve(process.argv[2]),expected=Number(process.argv[3]||44);
 const browser=await chromium.launch({headless:true,channel:'msedge'});
 const page=await browser.newPage({viewport:{width:1400,height:1200}}),errors=[],records=[];
 page.on('pageerror',e=>errors.push(e.message));
 await page.goto(pathToFileURL(path.join(directory,'synchronized.html')).href);
 const count=await page.locator('#case option').count();if(count!==expected)throw Error('wrong all-case count');
 await page.locator('#case').selectOption(String(expected-1).padStart(3,'0'));
 await page.frameLocator('#player').locator('#stamp').waitFor();
 if(!await page.frameLocator('#player').locator('#stamp').textContent())throw Error('index case player failed');
 await page.goto(pathToFileURL(path.join(directory,'representatives.html')).href);
 const cases=await page.locator('#case option').evaluateAll(os=>os.map(o=>o.value));
 if(cases.length!==3)throw Error('wrong representative count');
 for(const id of cases){await page.locator('#case').selectOption(id);
  for(const time of [1,128,256,1024]){
   await page.locator('#time').evaluate((input,t)=>{input.value=t;input.dispatchEvent(new Event('input',{bubbles:true}));},time);
   const panels=await page.locator('.panel').evaluateAll(ps=>ps.map(p=>({title:p.querySelector('h2').textContent,
    bounds:p.getBoundingClientRect().toJSON(),canvas:p.querySelector('canvas').getBoundingClientRect().toJSON(),text:p.querySelector('pre').textContent})));
   if(panels.length!==6||panels.some(p=>p.canvas.bottom>p.bounds.bottom||p.bounds.width<400)||panels.slice(0,4).some(p=>!p.text.includes('authority=')))throw Error('panel layout/content failed');
   const stamp=await page.locator('#stamp').textContent();if(stamp!=='t='+time)throw Error('time not synchronized');
   records.push({case_id:id,time,panels:panels.map(p=>({title:p.title,width:p.bounds.width,height:p.bounds.height}))});
   if(time===128)await page.screenshot({path:path.join(directory,`representative_${id}_t128.png`),fullPage:true});
  }
 }
 await browser.close();if(errors.length)throw Error(errors.join(';'));
 fs.writeFileSync(path.join(directory,'visual_qa.json'),JSON.stringify({all_case_count:count,page_errors:errors,records},null,2));
 process.stdout.write(JSON.stringify({all_case_count:count,representatives:cases,checked_timestamps:records.length,page_errors:0})+'\n');
})().catch(e=>{process.stderr.write(e.stack+'\n');process.exit(1)});
