/* Headless verification of navigation, factorial selectors, synchronized time and bounds. */
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url');
const {chromium}=require('playwright');
(async()=>{
const directory=path.resolve(process.argv[2]),expected=Number(process.argv[3]||64);
const browser=await chromium.launch({headless:true,channel:'msedge'}),page=await browser.newPage({viewport:{width:1400,height:1300}}),errors=[],records=[];
page.on('pageerror',e=>errors.push(e.message));
await page.goto(pathToFileURL(path.join(directory,'synchronized.html')).href);
if(await page.locator('#case option').count()!==expected)throw Error('case count mismatch');
await page.locator('#case').selectOption(String(expected-1).padStart(3,'0'));
await page.frameLocator('#player').locator('#stamp').waitFor();
const frame=page.frameLocator('#player');
const fullHorizon=Number(await frame.locator('#time').getAttribute('max'));
if(fullHorizon>128){
 await frame.locator('#time').evaluate(input=>{input.value='129';input.dispatchEvent(new Event('input',{bubbles:true}));});
 const labels=await frame.locator('.panel pre').allTextContents();
 if(labels.some(text=>!text.includes('Visit status unavailable beyond')))throw Error('early visits carried beyond diagnostic coverage');
}
const detailed=fs.readdirSync(directory).filter(n=>/^detailed_\d+\.html$/.test(n));
const names=detailed.length?detailed:['case_000.html'];
for(const name of names){await page.goto(pathToFileURL(path.join(directory,name)).href);const horizon=Number(await page.locator('#time').getAttribute('max'));
for(const food of ['U','H0','H1'])for(const obstacles of ['O0','O2']){
await page.locator('#food').selectOption(food);await page.locator('#obstacles').selectOption(obstacles);
for(const t of [...new Set([1,Math.min(128,horizon),horizon])]){
await page.locator('#time').evaluate((input,t)=>{input.value=t;input.dispatchEvent(new Event('input',{bubbles:true}));},t);
if(await page.locator('#stamp').textContent()!=='t='+t)throw Error('unsynchronized timestamp');
const panels=await page.locator('.panel').evaluateAll(ps=>ps.map(p=>({bounds:p.getBoundingClientRect().toJSON(),canvas:p.querySelector('canvas').getBoundingClientRect().toJSON(),text:p.querySelector('pre').textContent,title:p.querySelector('h2').textContent})));
if(panels.length!==2||panels.some(p=>p.canvas.bottom>p.bounds.bottom||!p.text.includes('authority=')||!p.title.includes(food)))throw Error('panel/authority/layout failure');
records.push({name,food,obstacles,t,panel_heights:panels.map(p=>p.bounds.height)});
if(t===Math.min(128,horizon)&&food==='H0'&&obstacles==='O2')await page.screenshot({path:path.join(directory,name.replace('.html','_t128.png')),fullPage:true});
}}
for(const v of ['B','C','Both']){await page.locator('#visibility').selectOption(v);const visible=await page.locator('.panel:visible').count();if(visible!==(v==='Both'?2:1))throw Error('visibility selector failed')}
await page.locator('#time').evaluate(input=>{input.value='1';input.dispatchEvent(new Event('input',{bubbles:true}));});await page.locator('#play').click();await page.waitForFunction(()=>Number(document.querySelector('#time').value)>1);await page.locator('#play').click();
}
await browser.close();if(errors.length)throw Error(errors.join(';'));fs.writeFileSync(path.join(directory,'visual_qa.json'),JSON.stringify({all_case_count:expected,page_errors:errors,records},null,2));
process.stdout.write(JSON.stringify({cases:expected,pages:names.length,checked_states:records.length,page_errors:0})+'\n');
})().catch(e=>{process.stderr.write(e.stack+'\n');process.exit(1)});
