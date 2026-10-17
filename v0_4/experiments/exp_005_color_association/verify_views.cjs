/* Headless playback QA; observer artifacts only. */
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url');
const {chromium}=require('playwright');
(async()=>{
const expected=Number(process.argv[3]||32);const directory=path.resolve(process.argv[2]),analysis=JSON.parse(fs.readFileSync(path.join(directory,'../analysis.json')));
const browser=await chromium.launch({headless:true,channel:'msedge'}),page=await browser.newPage({viewport:{width:1800,height:1400}}),errors=[],records=[];
page.on('pageerror',e=>errors.push(e.message));
await page.goto(pathToFileURL(path.join(directory,'synchronized.html')).href);
if(await page.locator('#case option').count()!==expected)throw Error('case count mismatch');
for(const cid of ['000',String(expected-1).padStart(3,'0')]){
 await page.locator('#case').selectOption(cid);const frame=page.frameLocator('#player');await frame.locator('h1').filter({hasText:'case '+cid}).waitFor();
 if(!(await frame.locator('h1').textContent()).includes(cid))throw Error('navigation mismatch');
}
for(const [label,cid] of Object.entries(analysis.representatives)){
 await page.goto(pathToFileURL(path.join(directory,'case_'+cid+'.html')).href);
 for(const t of [...new Set([1,128,Number(await page.locator('#time').getAttribute('max'))])]){
  await page.locator('#time').evaluate((input,t)=>{input.value=t;input.dispatchEvent(new Event('input',{bubbles:true}));},t);
  if(await page.locator('#stamp').textContent()!=='t='+t)throw Error('time mismatch');
  const panels=await page.locator('.panel').evaluateAll(ps=>ps.map(p=>({bounds:p.getBoundingClientRect().toJSON(),canvas:p.querySelector('canvas').getBoundingClientRect().toJSON(),text:p.querySelector('pre').textContent})));
  if(panels.length!==3||panels.some(p=>p.canvas.bottom>p.bounds.bottom||!p.text.includes('authority=')||!p.text.includes('contact requested/applied=')))throw Error('layout/event failure');
  if(!(await page.locator('header').textContent()).includes('color input masked'))throw Error('ablation label missing');
  const colors=await page.evaluate(()=>({food:DATA['G+'].geometry.prey[0].rgb,obstacle:DATA['G+'].geometry.objects[0].rgb,body:DATA['C+'].geometry.body_rgb}));if(colors.food[0]===colors.obstacle[0]||colors.body.some(x=>Math.abs(x-1/3)>1e-12))throw Error('mapping or neutral body mismatch');
  records.push({label,cid,t,colors,panel_heights:panels.map(p=>p.bounds.height)});
  if(t===128)await page.screenshot({path:path.join(directory,'case_'+cid+'_t128.png'),fullPage:true});
 }
 for(const speed of ['1','4','16'])await page.locator('#speed').selectOption(speed);
 await page.locator('#time').evaluate(input=>{input.value=1;input.dispatchEvent(new Event('input',{bubbles:true}));});
 await page.locator('#play').click();await page.waitForFunction(()=>Number(document.querySelector('#time').value)>1);await page.locator('#play').click();
}
await browser.close();if(errors.length)throw Error(errors.join(';'));
fs.writeFileSync(path.join(directory,'visual_qa.json'),JSON.stringify({cases:expected,page_errors:errors,records},null,2));
process.stdout.write(JSON.stringify({cases:expected,checked_states:records.length,page_errors:0})+'\n');
})().catch(e=>{process.stderr.write(e.stack+'\n');process.exit(1)});
