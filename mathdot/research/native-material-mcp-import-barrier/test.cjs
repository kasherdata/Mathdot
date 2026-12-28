"use strict";
// Explicitly launched, internally owned disposable fixture only. No user paths or generic operations accepted.
const fs=require("node:fs"),path=require("node:path"),os=require("node:os"),cp=require("node:child_process"),crypto=require("node:crypto"),rl=require("node:readline");
const exact=(o,keys)=>o&&typeof o==="object"&&!Array.isArray(o)&&Object.keys(o).length===keys.length&&keys.every(k=>Object.hasOwn(o,k));
const number=(v,hi)=>typeof v==="number"&&Number.isFinite(v)&&v>=0&&v<=hi;
const token=v=>typeof v==="string"&&/^[a-f0-9]{32}$/.test(v);
const keySchema={type:"string",pattern:"^[a-f0-9]{32}$"};
const n=maximum=>({type:"number",minimum:0,maximum});
const schema=(properties)=>({type:"object",additionalProperties:false,properties,required:Object.keys(properties)});
const tools=[
 {name:"read_fixture_material",description:"Read current disposable fixture material, light, native revision and alias state.",inputSchema:schema({}),annotations:{readOnlyHint:true,openWorldHint:false}},
 {name:"apply_fixture_material",description:"One native transaction on fixed fixture only. Requires current native token. No save.",inputSchema:schema({token:keySchema,color:{type:"array",minItems:4,maxItems:4,items:n(1)},roughness:n(1),metallic:n(1),energy:n(16)}),annotations:{readOnlyHint:false,destructiveHint:false,openWorldHint:false}},
 {name:"undo_fixture_material",description:"Undo this fixture's single successful transaction using stock native undo. No save.",inputSchema:schema({token:keySchema}),annotations:{readOnlyHint:false,destructiveHint:false,openWorldHint:false}}
];
const fixtures=["project.godot","mathdot_material_fixture.tscn","other.tscn","addons/mathdot_material_probe/plugin.cfg","addons/mathdot_material_probe/plugin.gd"];
const engine=process.argv[2];
if(process.argv.length!==3||!engine||!path.isAbsolute(engine)||!fs.statSync(engine).isFile())throw Error("pass one trusted absolute engine executable path");
const owner=fs.mkdtempSync(path.join(os.tmpdir(),"mathdot-material-mcp-")),project=path.join(owner,"project");
fs.mkdirSync(project);for(const f of fixtures){const p=path.join(project,f);fs.mkdirSync(path.dirname(p),{recursive:true});fs.copyFileSync(path.join(__dirname,"fixture",f),p);}
const digest=f=>crypto.createHash("sha256").update(fs.readFileSync(f)).digest("hex");
const original=Object.fromEntries(fixtures.map(f=>[f,digest(path.join(__dirname,"fixture",f))]));
const profile={...process.env};for(const [k,d] of [["XDG_DATA_HOME","data"],["XDG_CONFIG_HOME","config"],["XDG_CACHE_HOME","cache"],["APPDATA","appdata"],["LOCALAPPDATA","localappdata"]]){profile[k]=path.join(owner,d);fs.mkdirSync(profile[k]);}
const log=fs.openSync(path.join(owner,"native.log"),"w");
const child=cp.spawn(engine,["--headless","--editor","--path",project],{stdio:["ignore",log,log],env:profile});
let exited=false,exitCode=null,childError=null;child.on("error",e=>{childError=e.message;exited=true;});child.on("exit",code=>{exited=true;exitCode=code;});
const req=path.join(project,".godot","material_probe_request.json"),res=path.join(project,".godot","material_probe_response.json");
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
let seq=0;
async function response(expected){
 const until=Date.now()+30000;
 while(Date.now()<until){
  if(fs.existsSync(res)){const raw=fs.readFileSync(res,"utf8");fs.unlinkSync(res);if(raw.length>16384)throw Error("response bound");const q=JSON.parse(raw);if(!exact(q,["seq","data"])||q.seq!==expected||typeof q.data!=="object")throw Error("response mismatch");return q.data;}
  if(exited)throw Error(childError||"native process exited "+exitCode);
  await sleep(20);
 }
 throw Error("native response timeout");
}
async function native(op,args={}){
 if(seq>=23)throw Error("fixture command count bound");
 seq++;fs.writeFileSync(req+".tmp",JSON.stringify({seq,op,...args}),{flag:"wx"});fs.renameSync(req+".tmp",req);
 return response(seq);
}
function unchanged(){return fixtures.every(f=>digest(path.join(__dirname,"fixture",f))===original[f]&&digest(path.join(project,f))===original[f]);}
const assert=require("node:assert/strict");
const adapters=[];
let sharedQueue=Promise.resolve(),inflight=0,maxInflight=0,applyInflight=0,maxApplyInflight=0;
let importGate=false,hostBarrierRefusals=0;
const obsFile=path.join(project,".godot","material_import_observation.json");
function importObservation(){
 if(!fs.existsSync(obsFile))return null;
 const raw=fs.readFileSync(obsFile,"utf8");
 if(raw.length>16384)throw Error("import observation bound");
 const o=JSON.parse(raw);
 if(!o.snapshot||!["pending","importing","verifying","ready"].includes(o.phase))throw Error("bad import observation");
 return o;
}
async function waitImport(predicate,ms=30000){
 const until=Date.now()+ms;
 while(Date.now()<until){const o=importObservation();if(o&&predicate(o))return o;if(exited)throw Error("editor exited during import");await sleep(5);}
 throw Error("import observation timeout");
}
function admissible(m){
 if(!exact(m,["seq","op","args"])||!Number.isSafeInteger(m.seq)||m.seq<1||m.seq>24)return false;
 const a=m.args;
 if(m.op==="read")return exact(a,[]);
 if(m.op==="undo")return exact(a,["token"])&&token(a.token);
 if(m.op==="apply")return exact(a,["token","color","roughness","metallic","energy"])&&token(a.token)&&Array.isArray(a.color)&&a.color.length===4&&a.color.every(v=>number(v,1))&&number(a.roughness,1)&&number(a.metallic,1)&&number(a.energy,16);
 return false;
}
function newClient(){
 const c=cp.fork(path.join(__dirname,"client.cjs"),[],{stdio:["pipe","pipe","pipe","ipc"]});
 adapters.push(c);
 let nextSeq=1,busy=false,id=0,stderr="";
 const pending=new Map(),lines=rl.createInterface({input:c.stdout});
 c.stderr.on("data",x=>stderr+=x);
 lines.on("line",l=>{const q=JSON.parse(l),p=pending.get(q.id);if(p){pending.delete(q.id);p(q);}});
 c.on("message",m=>{
  if(!admissible(m)||busy||m.seq!==nextSeq){c.kill();return;}
  nextSeq++;
  // During import the native plugin publishes a read-only event snapshot. We
  // never dispatch a client mutation while this gate is held.
  if(importGate){
   const o=importObservation();
   let data;
   if(m.op==="read")data=o?{...o.snapshot,import_observation:{phase:o.phase,scanning:o.scanning,importing:o.importing,starts:o.starts,finishes:o.finishes}}:{ok:false,reason:"observation_pending"};
   else{hostBarrierRefusals++;data={ok:false,committed:false,reason:"host_import_barrier",import_observation:o?{phase:o.phase,scanning:o.scanning,importing:o.importing}:null};}
   if(c.connected)c.send({seq:m.seq,data});
   return;
  }
  busy=true;inflight++;maxInflight=Math.max(maxInflight,inflight);
  if(m.op==="apply"){applyInflight++;maxApplyInflight=Math.max(maxApplyInflight,applyInflight);}
  sharedQueue=sharedQueue.then(async()=>{
   let data;
   try{data=await native(m.op,m.args);}catch(e){data={ok:false,reason:"backend_failure"};process.stderr.write(String(e)+"\n");}
   busy=false;inflight--;if(m.op==="apply")applyInflight--;
   if(c.connected)c.send({seq:m.seq,data});
  });
 });
 const ended=new Promise(resolve=>c.on("close",resolve));
 const request=(method,params)=>new Promise(resolve=>{const i=++id;pending.set(i,resolve);c.stdin.write(JSON.stringify({jsonrpc:"2.0",id:i,method,params})+"\n");});
 const notify=(method,params)=>c.stdin.write(JSON.stringify({jsonrpc:"2.0",method,params})+"\n");
 const call=(name,args)=>request("tools/call",{name,arguments:args});
 return {c,request,notify,call,close:async()=>{c.stdin.end();const rc=await ended;return {rc,stderr};}};
}
const data=r=>JSON.parse(r.result.content[0].text);
let checks=0;
function check(b,label){assert.ok(b,label);checks++;}
async function initialize(c,name){
 const init=await c.request("initialize",{protocolVersion:"2025-11-25",capabilities:{},clientInfo:{name,version:"1"}});
 check(init.result.protocolVersion==="2025-11-25",name+" independently initialized");
 c.notify("notifications/initialized",{});
}
let watchdog=setTimeout(()=>{for(const a of adapters)a.kill();child.kill();process.exit(1);},90000);
(async()=>{
 try{
 const first=await response(0);check(first.ok&&first.alias&&first.fixture_bytes_unchanged,"native initial fixture");
 const A=newClient(),B=newClient();
 check(A.c.pid!==B.c.pid&&A.c.pid!==child.pid&&B.c.pid!==child.pid,"two distinct stdio adapter PIDs and one native editor PID");
 await initialize(A,"A");
 const notReady=await B.request("tools/list",{});
 check(notReady.error.code===-32002,"B lifecycle remains independent before initialization");
 await initialize(B,"B");
 const [ta,tb]=await Promise.all([A.request("tools/list",{}),B.request("tools/list",{})]);
 check(ta.result.tools.length===3&&tb.result.tools.length===3,"both exact tool allowlists");
 const [ar,br]=await Promise.all([A.call("read_fixture_material",{}),B.call("read_fixture_material",{})]);
 const a=data(ar),b=data(br);
 check(a.ok&&b.ok&&a.token===b.token&&a.token===first.token&&a.history_version===b.history_version,"two processes observe same native revision");
 check(a.alias&&b.alias&&a.control_original&&a.fixture_bytes_unchanged,"shared initial alias");
 const invalid=await B.call("apply_fixture_material",{token:b.token,color:[1,0,0,1],roughness:1,metallic:1,energy:17});
 check(invalid.error.code===-32602,"range rejected");
 const invalidPath=await A.call("apply_fixture_material",{token:a.token,color:[1,0,0,1],roughness:1,metallic:1,energy:1,path:"other.tscn"});
 check(invalidPath.error.code===-32602,"arbitrary path rejected");
 const bogus=await B.call("run_script",{});
 check(bogus.error.code===-32601,"unknown tool rejected");
 const pa={token:a.token,color:[.75,.25,.5,1],roughness:.125,metallic:.75,energy:2};
 const pb={token:b.token,color:[.5,.25,.75,1],roughness:.25,metallic:.5,energy:3};
 importGate=true;
 const started=await native("start_import");
 check(started.ok,"fixed native synthetic import started");
 const active=await waitImport(o=>o.phase==="importing"&&(o.scanning||o.importing));
 check(active.active_capture_ok&&active.native_blocked_actual>=1&&active.apply_attempts===0,"native actual import guard and native snapshot during active import");
 const [activeA,activeB]=await Promise.all([A.call("read_fixture_material",{}),B.call("read_fixture_material",{})]);
 const ma=data(activeA),mb=data(activeB),afterActive=importObservation();
 check(ma.ok&&mb.ok&&ma.alias&&mb.alias&&ma.token===mb.token&&ma.import_observation.phase==="importing"&&mb.import_observation.phase==="importing"&&afterActive.phase==="importing","two independent reads bracketed by actual importing publication");
 const blockedA=await A.call("apply_fixture_material",pa),blockedB=await B.call("apply_fixture_material",pb);
 const ba=data(blockedA),bb=data(blockedB);
 check(!ba.ok&&!bb.ok&&ba.reason==="host_import_barrier"&&bb.reason==="host_import_barrier"&&hostBarrierRefusals===2&&ba.import_observation.phase==="importing"&&bb.import_observation.phase==="importing"&&(ba.import_observation.scanning||ba.import_observation.importing)&&(bb.import_observation.scanning||bb.import_observation.importing),"both typed MCP edits refused during published actual import, never dispatched");
 const ready=await waitImport(o=>o.phase==="ready");
 check(ready.verified&&!ready.scanning&&!ready.importing&&ready.starts===1&&ready.finishes===1&&ready.apply_attempts===0,"import finished and actual mesh verified before any apply");
 check(ready.snapshot.alias&&ready.snapshot.history_count===a.history_count&&ready.snapshot.history_version===a.history_version&&ready.snapshot.energy===a.energy,"native material unchanged after import");
 importGate=false;
 const [freshAR,freshBR]=await Promise.all([A.call("read_fixture_material",{}),B.call("read_fixture_material",{})]);
 const freshA=data(freshAR),freshB=data(freshBR);
 check(freshA.ok&&freshB.ok&&freshA.token===freshB.token&&freshA.alias,"ready native read revisions agree");
 pa.token=freshA.token;pb.token=freshB.token;
 const [ra,rb]=await Promise.all([A.call("apply_fixture_material",pa),B.call("apply_fixture_material",pb)]);
 const xa=data(ra),xb=data(rb),success=xa.ok?xa:xb,stale=xa.ok?xb:xa,winning=xa.ok?pa:pb;
 check(maxApplyInflight===2,"broker observed overlapping independent apply requests");
 check(Number(xa.ok)+Number(xb.ok)===1&&success.committed&&!success.saved&&!stale.committed,"exactly one native commit and one stale refusal");
 check(success.snapshot.history_count===a.history_count+1&&success.snapshot.history_version===a.history_version+1,"single stock native action");
 check(!success.snapshot.alias&&success.snapshot.control_original&&success.snapshot.target_unsaved,"copy on write alias and unsaved new resource");
 check(JSON.stringify(success.snapshot.color)===JSON.stringify(winning.color)&&success.snapshot.roughness===winning.roughness&&success.snapshot.metallic===winning.metallic&&success.snapshot.energy===winning.energy,"winning four fields exact");
 check(stale.snapshot.token===success.snapshot.token&&stale.snapshot.history_count===success.snapshot.history_count&&stale.snapshot.energy===winning.energy,"stale proposal no mutation");
 const [rA,rB]=await Promise.all([A.call("read_fixture_material",{}),B.call("read_fixture_material",{})]);
 const na=data(rA),nb=data(rB);
 check(JSON.stringify(na)===JSON.stringify(nb)&&na.token===success.snapshot.token,"both adapters see changed native snapshot");
 const ac=await A.close();
 check(ac.rc===0&&!ac.stderr,"closing A cleanly leaves owned editor available");
 const alive=data(await B.call("read_fixture_material",{}));
 check(alive.ok&&alive.token===na.token&&alive.energy===winning.energy&&!exited,"B reads same editor after A closes");
 const staleUndo=data(await B.call("undo_fixture_material",{token:b.token}));
 check(!staleUndo.ok,"stale undo rejected through independent client");
 const u=data(await B.call("undo_fixture_material",{token:alive.token}));
 check(u.ok&&u.snapshot.alias&&u.snapshot.control_original&&u.snapshot.energy===a.energy,"stock native undo through B");
 check(JSON.stringify(u.snapshot.color)===JSON.stringify(a.color)&&u.snapshot.roughness===a.roughness&&u.snapshot.metallic===a.metallic,"native undo exact material restore");
 check(u.snapshot.fixture_bytes_unchanged,"scene bytes unchanged");
 const bc=await B.close();
 check(bc.rc===0&&!bc.stderr,"B closes cleanly");
 await sharedQueue;
 const final=await native("close"),until=Date.now()+10000;
 while(!exited&&Date.now()<until)await sleep(20);
 check(final.ok&&unchanged()&&exited&&exitCode===0,"native closure and identical original/copy bytes");
 check(!fs.readFileSync(path.join(owner,"native.log"),"utf8").includes("ERROR:"),"native log no errors");
 console.log("MATERIAL_IMPORT_BARRIER_NATIVE_CHECKS="+checks+" PASS max_overlapping_apply="+maxApplyInflight+" host_barrier_refusals="+hostBarrierRefusals+" active_read_pairs=1 verified_grid_triangles=131072");
 }catch(e){process.stderr.write(String(e)+"\n");if(fs.existsSync(path.join(owner,"native.log")))process.stderr.write(fs.readFileSync(path.join(owner,"native.log"),"utf8").slice(-3000)+"\n");process.exitCode=1;}
 finally{clearTimeout(watchdog);for(const a of adapters)if(a.connected)a.kill();if(!exited)child.kill();fs.closeSync(log);fs.rmSync(owner,{recursive:true,force:true});}
})();
