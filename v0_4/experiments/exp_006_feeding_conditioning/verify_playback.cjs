/* Isolated source/data/drawing QA, not browser automation or native DOM QA. */
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const input=path.resolve(process.argv[2]);
const html=fs.readFileSync(input,'utf8'),script=html.match(/<script>([\s\S]*)<\/script>/)[1];
const elements=new Map(),canvases=new Map();
function element(id){
 if(elements.has(id))return elements.get(id);
 const value=({case:'0',time:'0',speed:'12',sign:'favorable',phase:'pre',trial:'0'})[id]||'';
 const e={id,value,checked:false,textContent:'',children:[],append(x){this.children.push(x)},insertAdjacentHTML(){},
  getContext(){if(!canvases.has(id))canvases.set(id,context());return canvases.get(id)}};
 elements.set(id,e);return e;
}
function context(){return {fillStyle:'black',strokeStyle:'black',lineWidth:1,draws:[],points:[],
 clearRect(){this.draws=[]},strokeRect(){},beginPath(){this.points=[]},
 moveTo(x,y){this.points.push([x,y])},lineTo(x,y){this.points.push([x,y])},closePath(){},
 arc(x,y,r){this.points={circle:[x,y,r]}},
 fill(){this.draws.push({kind:'fill',points:this.points,color:this.fillStyle,width:this.lineWidth})},
 stroke(){this.draws.push({kind:'stroke',points:this.points,color:this.strokeStyle,width:this.lineWidth})}}}
const sandbox={document:{getElementById:element,createElement:()=>({})},requestAnimationFrame(){}};
vm.createContext(sandbox);vm.runInContext(script,sandbox,{timeout:30000});
const evaluate=code=>vm.runInContext(code,sandbox,{timeout:30000});
const count=evaluate('DATA.cases.length');assert.equal(element('case').children.length,count);
assert.equal(element('trails').checked,false);
const representatives=evaluate('DATA.representatives');
const checks=[],snapshots=[];
for(let i=0;i<count;i++){
 element('case').value=String(i);element('case').onchange();
 const cid=evaluate('DATA.cases[index].id'),mapping=evaluate('DATA.cases[index].mapping');
 const max=evaluate('DATA.cases[index].arms.R.frames.length');
 for(const t of [...new Set([0,1,Math.min(128,max),max])]){
  element('time').value=String(t);element('time').oninput();
  assert.equal(element('number').textContent,t);
  for(const arm of ['R','L','D']){
   const energy=evaluate(`tick?DATA.cases[index].arms['${arm}'].frames[tick-1].energy:.75`);
   assert.ok(element('energy'+arm).textContent.includes(energy.toFixed(4)));
   assert.ok(canvases.get('canvas'+arm).draws.length>0);
  }
  checks.push({cid,mapping,t,panels:3});
  if(t===Math.min(128,max)&&(representatives.includes(cid)||i===0||i===count-1))
   snapshots.push({cid,mapping,t,panels:Object.fromEntries(['R','L','D'].map(a=>[a,canvases.get('canvas'+a).draws]))});
 }
 element('time').value='0';element('time').oninput();element('step').onclick();assert.equal(element('number').textContent,1);
 element('back').onclick();assert.equal(element('number').textContent,0);
 element('play').onclick();assert.equal(element('play').textContent,'Pause');element('play').onclick();
 element('trails').checked=true;element('trails').onchange();element('trails').checked=false;element('trails').onchange();
 for(const sign of ['favorable','unfavorable'])for(const phase of ['pre','acquisition','post']){
  element('sign').value=sign;element('phase').value=phase;element('trial').value='15';element('trial').onchange();
  assert.ok(element('probeL').textContent.includes('ledger'));
 }
}
const output={kind:'isolated-js-dom-canvas-stub-NOT-live-browser',cases:count,checks,snapshots};
fs.writeFileSync(path.join(path.dirname(input),'playback_code_qa.json'),JSON.stringify(output));
process.stdout.write(JSON.stringify({cases:count,checked_states:checks.length,control_checks:'passed',live_browser_qa:false})+'\n');
