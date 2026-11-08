/* EXP-007: isolated playback JS/data/control/canvas checks, not native UI QA. */
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const file=path.resolve(process.argv[2]),html=fs.readFileSync(file,'utf8'),script=html.match(/<script>([\s\S]*)<\/script>/)[1];
const elements=new Map(),canvases=new Map();
function context(){return {fillStyle:'black',strokeStyle:'black',lineWidth:1,points:[],draws:[],clearRect(){this.draws=[]},strokeRect(){},beginPath(){this.points=[]},moveTo(x,y){this.points.push([x,y])},lineTo(x,y){this.points.push([x,y])},closePath(){},arc(x,y,r){this.points={circle:[x,y,r]}},fill(){this.draws.push({kind:'fill',points:this.points,color:this.fillStyle,width:this.lineWidth})},stroke(){this.draws.push({kind:'stroke',points:this.points,color:this.strokeStyle,width:this.lineWidth})}}}
function element(id){if(elements.has(id))return elements.get(id);const e={id,value:({case:'0',view:'C',time:'0',speed:'12'})[id]||'',checked:false,textContent:'',children:[],append(x){this.children.push(x)},insertAdjacentHTML(){},getContext(){if(!canvases.has(id))canvases.set(id,context());return canvases.get(id)}};elements.set(id,e);return e}
const box={document:{getElementById:element,createElement:()=>({})},requestAnimationFrame(){}};vm.createContext(box);vm.runInContext(script,box,{timeout:30000});const evaluate=s=>vm.runInContext(s,box,{timeout:30000});
const count=evaluate('DATA.cases.length'),max=evaluate('DATA.horizon');assert.equal(element('case').children.length,count);assert.equal(element('view').value,'C');assert.equal(element('trails').checked,false);
const first={};for(let i=0;i<count;i++){let hue=evaluate(`DATA.cases[${i}].food_hue`);if(first[hue]===undefined)first[hue]=i}
const selected=new Set([0,Math.min(7,count-1),count-1,...Object.values(first)]),checks=[],snapshots=[];
for(let i=0;i<count;i++){
 element('case').value=String(i);element('case').onchange();const cid=evaluate('DATA.cases[index].id'),mapping=evaluate('DATA.cases[index].food_hue');
 for(const mode of ['C','P','B','S1','S2']){element('view').value=mode;element('view').onchange();
  for(const t of [...new Set([0,1,Math.min(128,max),max])]){element('time').value=String(t);element('time').oninput();assert.equal(element('number').textContent,t);
   for(const arm of ['L','D']){let roles=evaluate(`DATA.cases[index].arms['${arm}']['${mode}'].roles`);assert.equal(roles.length,mode.startsWith('S')?1:2);
    for(let k=0;k<roles.length;k++){let energy=evaluate(`tick?DATA.cases[index].arms['${arm}']['${mode}'].frames[tick-1].b[${k}][3]:.75`);assert.ok(element('energy'+arm).textContent.includes('Role '+roles[k]+':'));assert.ok(element('energy'+arm).textContent.includes(energy.toFixed(4)))}
    assert.ok(canvases.get('canvas'+arm).draws.length>0);assert.ok(element('inspect'+arm).textContent.includes('verified_hits'));
   }
   checks.push({cid,mapping,mode,t,roles:mode.startsWith('S')?1:2});
   if(t===Math.min(128,max)&&(mode==='C'||selected.has(i)))snapshots.push({cid,mapping,mode,t,panels:Object.fromEntries(['L','D'].map(a=>[a,canvases.get('canvas'+a).draws]))});
  }
  element('time').value='0';element('time').oninput();element('step').onclick();assert.equal(element('number').textContent,1);element('back').onclick();assert.equal(element('number').textContent,0);element('play').onclick();assert.equal(element('play').textContent,'Pause');element('play').onclick();element('trails').checked=true;element('trails').onchange();element('trails').checked=false;element('trails').onchange();
 }
}
const result={label:evaluate('DATA.label'),kind:'isolated-js-dom-canvas-stub; not native browser QA',engineering_preview:evaluate('DATA.engineering_preview'),cases:count,checks,snapshots};
fs.writeFileSync(path.join(path.dirname(file),'playback_qa.json'),JSON.stringify(result));console.log(JSON.stringify({label:result.label,cases:count,checked_states:checks.length,controls_passed:true,engineering_preview:result.engineering_preview,native_browser_qa:false}));
