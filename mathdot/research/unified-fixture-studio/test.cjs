"use strict";
const cp=require("node:child_process"),path=require("node:path"),rl=require("node:readline"),assert=require("node:assert/strict");
const engine=process.argv[2];if(!engine||!path.isAbsolute(engine))throw Error("trusted engine path required");
const p=cp.spawn(process.execPath,[path.join(__dirname,"studio.cjs"),engine],{stdio:["pipe","pipe","pipe"]});
let serial=0,stderr="",count=0,maxErr=0;const pending=new Map();
p.stderr.on("data",b=>stderr+=b.toString());
rl.createInterface({input:p.stdout}).on("line",line=>{const q=JSON.parse(line),cb=pending.get(q.id);if(!cb)throw Error("unexpected response");pending.delete(q.id);cb(q)});
const ended=new Promise(resolve=>p.on("close",code=>resolve({code,stderr})));
const timeout=setTimeout(()=>{p.kill();process.exitCode=1;console.error("studio timeout");},110000);
function req(method,params){const id=++serial;return new Promise(resolve=>{pending.set(id,resolve);p.stdin.write(JSON.stringify({jsonrpc:"2.0",id,method,params})+"\n")});}
function call(name,args={}){return req("tools/call",{name,arguments:args})}
function data(q){assert(!q.error,JSON.stringify(q));return JSON.parse(q.result.content[0].text)}
function rejected(q){return !!q.error||q.result?.isError===true}
function check(a,msg){assert(a,msg);count++}
function pose(s,t,revision){
 if(!s.ok||s.revision!==revision)return false;
 const angle=Math.PI*t/2,ideal=[Math.cos(angle),t+Math.sin(angle),0],quat=[0,0,Math.sin(angle/2),Math.cos(angle/2)];
 const err=Math.max(Math.abs(s.time-t),...s.root_local_position.map((x,i)=>Math.abs(x-[0,t,0][i])),...s.tip_local_position.map((x,i)=>Math.abs(x-[1,0,0][i])),...s.tip_global.map((x,i)=>Math.abs(x-ideal[i])),Math.abs(1-Math.abs(s.root_local_rotation.reduce((sum,x,i)=>sum+x*quat[i],0))));
 maxErr=Math.max(maxErr,err);return err<2e-5;
}
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function waitImport(pred){let until=Date.now()+30000;while(Date.now()<until){const o=data(await call("read_fixture_import"));if(pred(o))return o;await sleep(5);}throw Error("import timeout")}
const readP=preview=>call("read_fixture_preview",{preview});
const seek=(preview,s,seconds)=>call("seek_fixture_preview",{preview,session:s.session,revision:s.revision,seconds});
const step=(preview,s,seconds)=>call("step_fixture_preview",{preview,session:s.session,revision:s.revision,seconds});
(async()=>{try{
 const before=await req("tools/list",{});check(before.error.code===-32002,"uninitialized denied");
 const init=await req("initialize",{protocolVersion:"2025-11-25",capabilities:{},clientInfo:{name:"studio-test",version:"1"}});check(init.result.protocolVersion==="2025-11-25","one unified MCP lifecycle");
 p.stdin.write(JSON.stringify({jsonrpc:"2.0",method:"notifications/initialized",params:{}})+"\n");
 const list=await req("tools/list",{});check(list.result.tools.length===10&&new Set(list.result.tools.map(t=>t.name)).size===10,"one typed unified tool catalog");
 const catalog=data(await call("get_studio_catalog"));check(catalog.editor==="owned_material_editor"&&catalog.previews.length===2&&catalog.previews.every(x=>x.available)&&!catalog.production,"fixed registry");
 const m=data(await call("read_fixture_material"));
 check(m.ok&&m.alias&&m.control_original&&m.energy===1&&m.fixture_bytes_unchanged,"native material initial state");
 let a=data(await readP("preview_a")),b=data(await readP("preview_b"));
 check(a.session!==b.session&&pose(a,0,0)&&pose(b,0,0),"two independent preview native sessions");
 a=data(await seek("preview_a",a,.25));check(pose(a,.25,1),"A seek through unified endpoint");
 check(pose(data(await readP("preview_b")),0,0),"B unchanged");
 check(rejected(await seek("preview_b",a,.5)),"wrong routed session rejected");
 check(rejected(await readP("other")),"unknown route rejected");
 check(rejected(await call("seek_fixture_preview",{preview:"preview_a",session:a.session,revision:a.revision,seconds:.5,path:"arbitrary"})),"path injection rejected");
 const edit={token:m.token,color:[.75,.25,.5,1],roughness:.125,metallic:.75,energy:2};
 const beforeImport=data(await call("apply_fixture_material",edit));check(!beforeImport.ok&&beforeImport.reason==="import_barrier","native editor edit requires import gate");
 check(data(await call("start_fixture_import")).ok,"fixed native import starts");
 const active=await waitImport(o=>o.phase==="importing"&&(o.scanning||o.importing));
 check(active.active_capture_ok&&active.native_blocked_actual>=1&&active.apply_attempts===0,"native import guard active");
 const observed=data(await call("read_fixture_material"));check(observed.ok&&observed.import_observation?.phase==="importing"&&(observed.import_observation.scanning||observed.import_observation.importing)&&observed.alias,"material event snapshot available during import");
 const blocked=data(await call("apply_fixture_material",edit));check(!blocked.ok&&!blocked.committed&&blocked.reason==="import_barrier"&&blocked.import_observation.phase==="importing"&&(blocked.import_observation.scanning||blocked.import_observation.importing),"typed edit refused during active publication");
 a=data(await step("preview_a",a,.25));check(pose(a,.5,2),"independent preview advances while import gate in workflow");
 const afterPreview=data(await call("read_fixture_import"));let previewObservedImport=afterPreview.phase==="importing"&&(afterPreview.scanning||afterPreview.importing);check(previewObservedImport,"preview advance bracketed by published actual native import flags");
 const ready=await waitImport(o=>o.phase==="ready");check(ready.verified&&!ready.scanning&&!ready.importing&&ready.starts===1&&ready.finishes===1&&ready.apply_attempts===0,"actual imported mesh verified before any mutation");
 check(rejected(await call("start_fixture_import")),"second import refused");
 const fresh=data(await call("read_fixture_material"));check(fresh.ok&&fresh.alias&&fresh.history_version===m.history_version,"material not mutated during import");
 edit.token=fresh.token;
 const committed=data(await call("apply_fixture_material",edit));check(committed.ok&&committed.committed&&!committed.saved&&!committed.snapshot.alias&&committed.snapshot.control_original,"native material commit");
 check(committed.snapshot.history_count===m.history_count+1&&committed.snapshot.history_version===m.history_version+1&&committed.snapshot.energy===2,"one stock action");
 const stale=data(await call("apply_fixture_material",edit));check(!stale.ok&&!stale.committed,"stale native proposal rejected");
 check(pose(data(await readP("preview_a")),.5,2)&&pose(data(await readP("preview_b")),0,0),"editor mutation leaves previews independent");
 b=data(await seek("preview_b",b,.875));check(pose(b,.875,1),"B preview seek");
 const closeA=data(await call("close_fixture_preview",{preview:"preview_a"}));check(closeA.ok&&closeA.closed&&closeA.source_unchanged,"A independent closure");
 check(rejected(await readP("preview_a"))&&pose(data(await readP("preview_b")),.875,1),"A closed B alive");
 check(data(await call("read_fixture_material")).token===committed.snapshot.token,"owned editor alive after A closure");
 const undo=data(await call("undo_fixture_material",{token:committed.snapshot.token}));check(undo.ok&&undo.snapshot.alias&&undo.snapshot.energy===m.energy&&undo.snapshot.roughness===m.roughness,"native undo restores original material and light");
 const closeB=data(await call("close_fixture_preview",{preview:"preview_b"}));check(closeB.ok&&closeB.source_unchanged,"B closes independently");
 const final=data(await call("read_fixture_material"));check(final.ok&&final.fixture_bytes_unchanged&&final.alias,"editor still alive after both preview closures");
 p.stdin.end();const done=await ended;check(done.code===0&&done.stderr.includes("UNIFIED_FIXTURE_STUDIO_CLOSE_OK"),"all native processes closed, source bytes unchanged");
 console.log("UNIFIED_FIXTURE_STUDIO_CHECKS="+count+" PASS MAX_POSE_ERROR="+maxErr+" preview_advance_bracketed_import="+previewObservedImport);
 }catch(e){console.error(e,stderr);p.stdin.end();p.kill();process.exitCode=1;}finally{clearTimeout(timeout);}
})();
