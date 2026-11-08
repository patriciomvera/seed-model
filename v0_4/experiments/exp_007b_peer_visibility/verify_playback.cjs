const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const file=path.resolve(process.argv[2]),script=fs.readFileSync(file,'utf8').match(/<script>([\s\S]*)<\/script>/)[1],elements=new Map(),canvases=new Map();
function context(){return {fillStyle:'black',strokeStyle:'black',lineWidth:1,points:[],draws:[],clearRect(){this.draws=[]},strokeRect(){},beginPath(){this.points=[]},moveTo(x,y){this.points.push([x,y])},lineTo(x,y){this.points.push([x,y])},closePath(){},arc(x,y,r){this.points={circle:[x,y,r]}},fill(){this.draws.push({kind:'fill',points:this.points,color:this.fillStyle,width:this.lineWidth})},stroke(){this.draws.push({kind:'stroke',points:this.points,color:this.strokeStyle,width:this.lineWidth})}}}
function el(id){if(elements.has(id))return elements.get(id);let e={id,value:({case:'0',arm:'L',view:'encounter',event:'0',phase:'0',time:'0',speed:'12'})[id]||'',checked:false,textContent:'',children:[],append(x){this.children.push(x)},replaceChildren(){this.children=[]},getContext(){if(!canvases.has(id))canvases.set(id,context());return canvases.get(id)}};elements.set(id,e);return e}
let box={document:{getElementById:el,createElement:()=>({})},requestAnimationFrame(){}};vm.createContext(box);vm.runInContext(script,box,{timeout:30000});let ev=s=>vm.runInContext(s,box,{timeout:30000});
assert.equal(el('trails').checked,false);assert.equal(el('view').value,'encounter');assert.equal(ev('DATA.cases[index].id'),ev('DATA.default_case'));
const n=ev('DATA.cases.length'),horizon=ev('DATA.horizon'),checks=[],snapshots=[];
function inspect(cid,mapping,mode,t,save){for(const side of ['V','H']){assert.ok(el('energy'+side).textContent.includes('Role 1:'));assert.ok(el('energy'+side).textContent.includes('Role 2:'));assert.ok(canvases.get('canvas'+side).draws.length>0)}checks.push({cid,mapping,mode,t});if(save)snapshots.push({cid,mapping,mode,t,clock:ev("el('view').value==='life'?tick:(events()[eventIndex]?events()[eventIndex].step-(phase?0:1):0)"),panels:Object.fromEntries(['V','H'].map(s=>[s,canvases.get('canvas'+s).draws]))})}
for(let i=0;i<n;i++){
 el('case').value=String(i);el('case').onchange();let cid=ev('DATA.cases[index].id'),mapping=ev('DATA.cases[index].food_hue');assert.equal(ev('DATA.cases[index].geometry.objects.length'),0);
 for(const arm of ['L','D']){el('view').value='encounter';el('arm').value=arm;el('arm').onchange();let count=ev('events().length');assert.equal(el('event').children.length,count);
  if(!count){assert.ok(el('status').textContent.includes('NO QUALIFYING ENCOUNTERS'));inspect(cid,mapping,arm+'_none',0,true)}
  for(let j=0;j<count;j++){
   el('event').value=String(j);el('event').onchange();
   for(const zero of arm==='L'?[false,true]:[false]){el('zero').checked=zero;el('zero').onchange();
    for(const phase of [0,1]){el('phase').value=String(phase);el('phase').oninput();assert.equal(+el('number').textContent,phase);inspect(cid,mapping,arm+'_'+j+(zero?'_zero':''),phase,j===0&&!zero)}
   }
   el('zero').checked=false;el('zero').onchange();el('back').onclick();assert.equal(+el('number').textContent,0);el('step').onclick();assert.equal(+el('number').textContent,1);el('step').onclick();assert.equal(+el('number').textContent,1);el('play').onclick();ev('frame(last+1000)');assert.equal(+el('number').textContent,1);assert.equal(el('play').textContent,'Play');
  }
 }
 el('view').value='life';el('view').onchange();for(const t of [...new Set([0,1,Math.min(128,horizon),horizon])]){el('time').value=String(t);el('time').oninput();assert.equal(+el('number').textContent,t);inspect(cid,mapping,'life',t,t===Math.min(128,horizon))}
 el('time').value='0';el('time').oninput();el('step').onclick();assert.equal(+el('number').textContent,1);el('back').onclick();assert.equal(+el('number').textContent,0);el('trails').checked=true;el('trails').onchange();el('trails').checked=false;el('trails').onchange();
}
ev("index=0;DATA.cases[0].arms.L.saved_encounters=DATA.cases[0].arms.L.encounters;DATA.cases[0].arms.L.encounters=[]");el('view').value='encounter';el('arm').value='L';el('arm').onchange();assert.ok(el('status').textContent.includes('NO QUALIFYING ENCOUNTERS'));el('step').onclick();assert.equal(+el('number').textContent,0);ev('DATA.cases[0].arms.L.encounters=DATA.cases[0].arms.L.saved_encounters;delete DATA.cases[0].arms.L.saved_encounters');
let result={label:ev('DATA.label'),kind:'isolated-js-dom-canvas-stub; not native-browser QA',cases:n,engineering_preview:ev('DATA.engineering_preview'),default_case:ev('DATA.default_case'),controls_passed:true,synthetic_empty_fixture_passed:true,checks,snapshots};
fs.writeFileSync(path.join(path.dirname(file),'playback_qa.json'),JSON.stringify(result));console.log(JSON.stringify({label:result.label,cases:n,checked_states:checks.length,snapshots:snapshots.length,controls_passed:true,default_case:result.default_case,native_browser_qa:false}));
