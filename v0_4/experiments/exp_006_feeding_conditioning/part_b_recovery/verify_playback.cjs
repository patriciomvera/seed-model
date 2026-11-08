/* EXP-006B — Part B of EXP-006: isolated playback source/data/canvas QA. */
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const file=path.resolve(process.argv[2]),html=fs.readFileSync(file,'utf8'),script=html.match(/<script>([\s\S]*)<\/script>/)[1];
const elements=new Map(),canvases=new Map();
function context(){return {fillStyle:'black',strokeStyle:'black',lineWidth:1,draws:[],points:[],
 clearRect(){this.draws=[]},strokeRect(){},beginPath(){this.points=[]},moveTo(x,y){this.points.push([x,y])},lineTo(x,y){this.points.push([x,y])},closePath(){},
 arc(x,y,r){this.points={circle:[x,y,r]}},fill(){this.draws.push({kind:'fill',points:this.points,color:this.fillStyle,width:this.lineWidth})},
 stroke(){this.draws.push({kind:'stroke',points:this.points,color:this.strokeStyle,width:this.lineWidth})}}}
function element(id){if(elements.has(id))return elements.get(id);const e={id,value:({case:'0',time:'0',speed:'12'})[id]||'',checked:false,textContent:'',children:[],
 append(x){this.children.push(x)},insertAdjacentHTML(){},getContext(){if(!canvases.has(id))canvases.set(id,context());return canvases.get(id)}};elements.set(id,e);return e}
const box={document:{getElementById:element,createElement:()=>({})},requestAnimationFrame(){}};vm.createContext(box);vm.runInContext(script,box,{timeout:30000});
const evaluate=s=>vm.runInContext(s,box,{timeout:30000});assert.equal(evaluate('DATA.label'),'EXP-006B — Part B of EXP-006');
assert.equal(element('case').children.length,10);assert.equal(element('trails').checked,false);
const checks=[],snapshots=[];
for(let i=0;i<10;i++){
 element('case').value=String(i);element('case').onchange();const id=evaluate('DATA.pairs[index].id'),mapping=evaluate('DATA.pairs[index].food_hue');
 const recovery=evaluate('DATA.pairs[index].panels.pivot.frames.findIndex(f=>f.authority==="recovery")+1');
 const times=[...new Set([0,1,128,1024,...(recovery?[recovery]:[])])];
 for(const t of times){element('time').value=String(t);element('time').oninput();assert.equal(element('number').textContent,t);
  for(const m of ['original','pivot']){const energy=evaluate(`tick?DATA.pairs[index].panels['${m}'].frames[tick-1].energy:.75`);
   assert.ok(element('energy'+m).textContent.includes(energy.toFixed(4)));assert.ok(canvases.get('canvas'+m).draws.length>0);
   if(t)assert.ok(element('inspect'+m).textContent.includes('verified_hits'));
  }
  checks.push({id,mapping,t,panels:2});
  if(t===128||t===recovery)snapshots.push({cid:id.replace('/','_'),mapping,t,panels:Object.fromEntries(['original','pivot'].map(m=>[m,canvases.get('canvas'+m).draws]))});
 }
 element('time').value='0';element('time').oninput();element('step').onclick();assert.equal(element('number').textContent,1);element('back').onclick();assert.equal(element('number').textContent,0);
 element('play').onclick();assert.equal(element('play').textContent,'Pause');element('play').onclick();
 element('trails').checked=true;element('trails').onchange();element('trails').checked=false;element('trails').onchange();
}
const result={label:evaluate('DATA.label'),kind:'isolated-js-dom-canvas-stub; not native browser QA',preview:evaluate('DATA.engineering_recovery_off_preview'),pairs:10,checks,snapshots};
fs.writeFileSync(path.join(path.dirname(file),'playback_qa.json'),JSON.stringify(result));
console.log(JSON.stringify({label:result.label,pairs:10,checked_states:checks.length,controls_passed:true,preview:result.preview,native_browser_qa:false}));
