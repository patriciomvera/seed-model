/* Headless visual QA of generated synchronized artifact pages. */
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require('playwright');

(async () => {
  const directory = path.resolve(process.argv[2]);
  const browser = await chromium.launch({headless:true,channel:'msedge'});
  const page = await browser.newPage({viewport:{width:1400,height:1200}});
  const errors=[];
  page.on('pageerror', error=>errors.push(error.message));
  const records=[];
  for (const name of ['synchronized','representatives']) {
    await page.goto(pathToFileURL(path.join(directory,name+'.html')).href);
    await page.waitForFunction(()=>document.querySelector('#stamp').textContent==='t=1');
    const cases=await page.locator('#case option').evaluateAll(options=>options.map(o=>o.value));
    if (cases.length !== (name==='synchronized'?8:3)) throw new Error('incorrect case view count');
    for (const id of (name==='representatives'?cases:[cases[0]])) {
      await page.locator('#case').selectOption(id);
      await page.locator('#time').evaluate(input=>{input.value='256';input.dispatchEvent(new Event('input',{bubbles:true}));});
      const panels=await page.locator('.panel').evaluateAll(nodes=>nodes.map(node=>({
        condition:node.dataset.condition, width:node.getBoundingClientRect().width,
        height:node.getBoundingClientRect().height, text:node.querySelector('pre').textContent,
        canvas:node.querySelector('canvas').getBoundingClientRect().toJSON(),
        bounds:node.getBoundingClientRect().toJSON()
      })));
      if (panels.length!==4 || panels.some(p=>!p.text.includes('authority=') || p.canvas.bottom>p.bounds.bottom)) {
        throw new Error('panel content/layout failure');
      }
      await page.screenshot({path:path.join(directory,`${name}_${id}_t256.png`),fullPage:true});
      records.push({name,case_id:id,time:256,panels:panels.map(p=>({condition:p.condition,width:p.width,height:p.height}))});
    }
  }
  await browser.close();
  if (errors.length) throw new Error(errors.join('; '));
  fs.writeFileSync(path.join(directory,'visual_qa.json'),JSON.stringify({page_errors:errors,records},null,2));
  process.stdout.write(JSON.stringify({verified_pages:2,verified_cases:records.length,page_errors:errors.length})+'\n');
})().catch(error=>{process.stderr.write(error.stack+'\n');process.exit(1)});
