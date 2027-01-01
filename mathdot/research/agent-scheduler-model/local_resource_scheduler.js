// Model only: logical revisions/leases, no real asset import or filesystem.
const CATALOG=Object.freeze({mesh:{kind:"asset",deps:[]},mat:{kind:"asset",deps:[]},hud:{kind:"asset",deps:[]},level:{kind:"scene",deps:["mesh","mat"]},dungeon:{kind:"scene",deps:["hud"]}});
const KINDS=new Set(["IMPORT","EDIT_ASSET","EDIT_SCENE","INSPECT","PLAY"]),OWNERS=new Set(["agentA","agentB","agentC"]),MAX_JOBS=48,MAX_DURATION=16,MAX_TIME=MAX_JOBS*(MAX_DURATION+1)+1;
const clone=x=>JSON.parse(JSON.stringify(x)),canon=x=>JSON.stringify(Object.fromEntries(Object.entries(x).sort(([a],[b])=>a<b?-1:a>b?1:0))),check=(b,m)=>{if(!b)throw Error(m)};
function validateGraph(cat){check(cat&&typeof cat==="object"&&!Array.isArray(cat),"GRAPH_SCHEMA");for(let [id,r]of Object.entries(cat)){check(/^[a-zA-Z0-9_-]{1,24}$/.test(id)&&r&&["asset","scene"].includes(r.kind)&&Array.isArray(r.deps)&&r.deps.every(x=>typeof x==="string"),"GRAPH_SCHEMA")}let visiting=new Set(),done=new Set();function dfs(k){check(Object.hasOwn(cat,k),"UNKNOWN_DEP");check(!visiting.has(k),"DEPENDENCY_CYCLE");if(done.has(k))return;visiting.add(k);for(let d of cat[k].deps)dfs(d);visiting.delete(k);done.add(k)}for(let k of Object.keys(cat))dfs(k)}
function closure(cat,k){let out=new Set();function dfs(i){if(out.has(i))return;out.add(i);for(let d of cat[i].deps)dfs(d)}dfs(k);return [...out].sort()}
const intersects=(a,b)=>a.some(x=>b.includes(x));
function conflicts(a,b){return intersects(a.w,b.w)||intersects(a.w,b.r)||intersects(a.r,b.w)}
function shape(cat,s){check(s&&typeof s==="object"&&Object.keys(s).sort().join(",")==="after,duration,expected,id,kind,owner,target","JOB_SCHEMA");check(typeof s.id==="string"&&/^[a-zA-Z0-9_-]{1,24}$/.test(s.id)&&OWNERS.has(s.owner),"JOB_ID");check(KINDS.has(s.kind)&&Object.hasOwn(cat,s.target),"JOB_KIND_TARGET");let type=cat[s.target].kind;
check(s.kind!=="IMPORT"&&s.kind!=="EDIT_ASSET"||type==="asset","ASSET_REQUIRED");check(s.kind!=="PLAY"&&s.kind!=="EDIT_SCENE"||type==="scene","SCENE_REQUIRED");
check(Number.isInteger(s.duration)&&s.duration>=1&&s.duration<=MAX_DURATION,"DURATION");
check(Array.isArray(s.after)&&s.after.length<=MAX_JOBS&&new Set(s.after).size===s.after.length&&s.after.every(x=>typeof x==="string"),"PREDECESSORS");
let all=closure(cat,s.target),write=["IMPORT","EDIT_ASSET","EDIT_SCENE"].includes(s.kind);check(s.expected&&typeof s.expected==="object"&&!Array.isArray(s.expected)&&Object.keys(s.expected).sort().join(",")===all.join(",")&&Object.values(s.expected).every(x=>Number.isInteger(x)&&x>=0&&x<=MAX_JOBS),"REVISION_MAP");return {r:write?all.filter(x=>x!==s.target):all,w:write?[s.target]:[],all}}
class Scheduler {
 constructor(cat=CATALOG){validateGraph(cat);this.cat=clone(cat);this.rev=Object.fromEntries(Object.keys(cat).map(x=>[x,0]));this.jobs=new Map();this.clock=0;this.events=[]}
 log(j,x){this.events.push({tick:this.clock,id:j.id,event:x})}
 submit(s){let lease=shape(this.cat,s);check(this.jobs.size<MAX_JOBS&&!this.jobs.has(s.id),"JOB_LIMIT_OR_DUP");check(s.after.every(x=>this.jobs.has(x)&&x!==s.id),"PREDECESSOR_UNKNOWN_OR_FORWARD");let j={...clone(s),...lease,seq:this.jobs.size,status:"queued",start:null,end:null,snapshot:null};this.jobs.set(j.id,j);this.log(j,"queued");return j}
 vector(j){return Object.fromEntries(j.all.map(k=>[k,this.rev[k]]))}
 finish(j,status){j.status=status;j.end=this.clock;this.log(j,status)}
 cancel(id,owner){let j=this.jobs.get(id);check(j&&j.owner===owner,"JOB_OWNER");check(j.status==="queued"||j.status==="running","NOT_CANCELLABLE");this.finish(j,"cancelled");return true}
 advance(){
 check(this.clock<MAX_TIME,"TIME_BOUND");
 for(let j of this.jobs.values())if(j.status==="running"&&this.clock>=j.until){if(j.w.length){if(canon(this.vector(j))!==canon(j.expected)){this.finish(j,"stale");continue}this.rev[j.target]++}this.finish(j,"done")}
 for(let j of this.jobs.values())if(j.status==="queued"){
 let predecessors=j.after.map(x=>this.jobs.get(x));
 if(predecessors.some(x=>["cancelled","stale","dependency_failed"].includes(x.status))){this.finish(j,"dependency_failed");continue}
 if(predecessors.some(x=>x.status!=="done"))continue;
 let earlier=[...this.jobs.values()].filter(x=>x.seq<j.seq&&x.status==="queued");
 if(earlier.some(x=>conflicts(x,j)))continue;
 let active=[...this.jobs.values()].filter(x=>x.status==="running"&&x.kind!=="PLAY");
 if(active.some(x=>conflicts(x,j)))continue;
 if(canon(this.vector(j))!==canon(j.expected)){this.finish(j,"stale");continue}
 j.status="running";j.start=this.clock;j.until=this.clock+j.duration;
 if(j.kind==="PLAY")j.snapshot=Object.freeze(clone(this.vector(j)));
 this.log(j,"running");
 }
 this.clock++;
 }
 run(){while([...this.jobs.values()].some(j=>j.status==="queued"||j.status==="running"))this.advance();return this.events}
}
const job=(id,kind,target,expected,duration=1,after=[],owner="agentA")=>({id,kind,target,expected,duration,after,owner});
const assertions=[];function test(name,fn){try{fn();assertions.push({name,pass:true})}catch(e){assertions.push({name,pass:false,error:e.message})}}
function rejects(fn,code){let ok=false;try{fn()}catch(e){ok=e.message===code}check(ok,"EXPECTED_"+code)}
let main;
test("independent import, edit, inspect and immutable play overlap; dependency barrier",()=>{let s=new Scheduler();main=s;
 let p=s.submit(job("old_play","PLAY","level",{level:0,mat:0,mesh:0},10,[],"agentB"));
 let i=s.submit(job("import_mesh","IMPORT","mesh",{mesh:0},4,[],"agentA"));
 let u=s.submit(job("edit_hud","EDIT_ASSET","hud",{hud:0},3,[],"agentC"));
 let m=s.submit(job("inspect_mat","INSPECT","mat",{mat:0},2,[],"agentB"));
 let e=s.submit(job("edit_level","EDIT_SCENE","level",{level:0,mat:0,mesh:1},2,["import_mesh"],"agentC"));
 let n=s.submit(job("new_play","PLAY","level",{level:1,mat:0,mesh:1},2,["edit_level"],"agentB"));
 let stale=s.submit(job("stale_play","PLAY","level",{level:0,mat:0,mesh:0},1,[],"agentA"));
 s.run();check(p.start===0&&i.start===0&&u.start===0&&m.start===0,"OVERLAP");check(i.end===4&&e.start===4&&e.end===6&&n.start===6,"BARRIER");check(stale.status==="stale","STALE");check(p.end===10&&p.snapshot.mesh===0&&p.snapshot.level===0&&n.snapshot.mesh===1&&n.snapshot.level===1,"SNAPSHOT");check(s.rev.mesh===1&&s.rev.hud===1&&s.rev.level===1,"PUBLISH")});
test("same-resource read/write serialized; later readers cannot starve earlier writer",()=>{let s=new Scheduler();let r=s.submit(job("read0","INSPECT","mat",{mat:0},6));let w=s.submit(job("writer","EDIT_ASSET","mat",{mat:0},2,[],"agentB"));s.advance();for(let k=0;k<5;k++){s.submit(job("read"+(k+1),"INSPECT","mat",{mat:1},1,[],"agentC"));s.advance()}let independent=s.submit(job("hud","EDIT_ASSET","hud",{hud:0},2));s.run();check(r.start===0&&r.end===6&&w.start===6&&w.end===8,"WRITER_FAIR");for(let k=1;k<=5;k++)check(s.jobs.get("read"+k).start===8,"LATE_READER");check(independent.start===6,"DISJOINT")});
test("cancelled staged import never commits; dependencies fail; leases release",()=>{let s=new Scheduler();let i=s.submit(job("import","IMPORT","mesh",{mesh:0},5));let dependent=s.submit(job("dependent","PLAY","level",{level:0,mat:0,mesh:1},2,["import"],"agentB"));let independent=s.submit(job("hud","EDIT_ASSET","hud",{hud:0},2,[],"agentC"));s.advance();rejects(()=>s.cancel("import","agentB"),"JOB_OWNER");s.cancel("import","agentA");let retry=s.submit(job("retry","IMPORT","mesh",{mesh:0},2,[],"agentC"));s.run();check(i.status==="cancelled"&&dependent.status==="dependency_failed","CANCEL");check(independent.status==="done"&&retry.start===1&&s.rev.mesh===1&&s.rev.hud===1,"RELEASE");rejects(()=>s.cancel("retry","agentC"),"NOT_CANCELLABLE")});
test("schema, dependency cycles and unknown/forward dependencies refuse",()=>{rejects(()=>new Scheduler({a:{kind:"scene",deps:["b"]},b:{kind:"asset",deps:["a"]}}),"DEPENDENCY_CYCLE");rejects(()=>new Scheduler({a:{kind:"asset",deps:["b"]}}),"UNKNOWN_DEP");let s=new Scheduler();rejects(()=>s.submit(job("bad","PLAY","level",{level:0,mat:0,mesh:0},1,["later"])),"PREDECESSOR_UNKNOWN_OR_FORWARD");rejects(()=>s.submit(job("bad","PLAY","level",{level:0,mesh:0},1)),"REVISION_MAP");rejects(()=>s.submit(job("bad","IMPORT","level",{level:0,mat:0,mesh:0})),"ASSET_REQUIRED");rejects(()=>s.submit({...job("bad","INSPECT","hud",{hud:0}),command:"x"}),"JOB_SCHEMA")});
test("stale conflicting edits refuse rather than overwrite",()=>{let s=new Scheduler(),a=s.submit(job("a","EDIT_ASSET","mesh",{mesh:0},3)),b=s.submit(job("b","EDIT_ASSET","mesh",{mesh:0},1,[],"agentB"));s.run();check(a.status==="done"&&b.status==="stale"&&b.start===null&&s.rev.mesh===1,"STALE_WRITE")});
test("deterministic schedule replay and bounded stress",()=>{for(let k=0;k<100;k++){function one(){let s=new Scheduler();let d=1+(k%5),i=s.submit(job("import","IMPORT","mesh",{mesh:0},d)),h=s.submit(job("hud","EDIT_ASSET","hud",{hud:0},1+(k%3),[],"agentB")),r=s.submit(job("run","PLAY","level",{level:0,mat:0,mesh:1},1,["import"],"agentC"));s.run();check(r.start===i.end&&h.start===0,"STRESS_BARRIER");return JSON.stringify(s.events)}check(one()===one(),"DETERMINISM")}});
test("bounded worst-case serialization finishes every admissible job",()=>{let s=new Scheduler();for(let i=0;i<MAX_JOBS;i++)s.submit(job("w"+i,"EDIT_ASSET","mesh",{mesh:i},MAX_DURATION,i?["w"+(i-1)]:[],i%2?"agentA":"agentB"));rejects(()=>s.submit(job("overflow","INSPECT","hud",{hud:0})),"JOB_LIMIT_OR_DUP");s.run();check(s.rev.mesh===MAX_JOBS&&[...s.jobs.values()].every(x=>x.status==="done"),"BOUND");check(s.clock===MAX_JOBS*MAX_DURATION+1,"CLOCK")});
const summary={modelOnly:true,passed:assertions.filter(x=>x.pass).length,total:assertions.length,assertions,example:main?.events};console.log(JSON.stringify(summary,null,2));if(summary.passed!==summary.total)process.exitCode=1;
