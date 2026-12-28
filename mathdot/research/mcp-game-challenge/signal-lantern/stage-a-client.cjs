"use strict";
const cp=require("node:child_process"),fs=require("node:fs"),path=require("node:path"),rl=require("node:readline");
const engine=process.argv[2];
const host=process.argv[3];
if(process.argv.length!==4 || !path.isAbsolute(engine) || !path.isAbsolute(host)) throw Error("Supply only the trusted exact fixture engine and studio.cjs paths");
const p=cp.spawn(process.execPath,[host,engine],{stdio:["pipe","pipe","pipe"],windowsHide:true});
const log=[]; let serial=0,stderr="",closed=false;
const pending=new Map();
const scrub=s=>JSON.parse(JSON.stringify(s,(k,v)=>["token","session"].includes(k)&&typeof v==="string"?"[OWNED_ID]":v));
const record=(name,data)=>{log.push({utc:new Date().toISOString(),name,data:scrub(data)});console.log(name,JSON.stringify(scrub(data)));};
p.stderr.on("data",b=>stderr+=b.toString());
rl.createInterface({input:p.stdout}).on("line",line=>{try{const q=JSON.parse(line),cb=pending.get(q.id);if(cb){pending.delete(q.id);cb.resolve(q);}}catch(e){record("parse_error",String(e));}});
const ended=new Promise(resolve=>p.on("close",code=>{closed=true;for(const cb of pending.values())cb.reject(Error("host closed"));pending.clear();resolve(code)}));
function req(method,params){if(closed)return Promise.reject(Error("closed"));const id=++serial;return new Promise((resolve,reject)=>{pending.set(id,{resolve,reject});p.stdin.write(JSON.stringify({jsonrpc:"2.0",id,method,params})+"\n");});}
function unwrap(q){if(q.error)throw Error(JSON.stringify(q.error));return JSON.parse(q.result.content[0].text);}
async function call(name,args={}){const q=await req("tools/call",{name,arguments:args});const v=unwrap(q);record(name,{arguments:args,result:v});return v;}
function check(ok,msg){if(!ok)throw Error(msg);}
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function pose(s,t){const expected=[Math.cos(Math.PI*t/2),t+Math.sin(Math.PI*t/2),0];return Math.max(Math.abs(s.time-t),...s.root_local_position.map((x,i)=>Math.abs(x-[0,t,0][i])),...s.tip_global.map((x,i)=>Math.abs(x-expected[i])));}
(async()=>{let status="BLOCKED",fixtureStatus="UNVERIFIED";try{
 const init=await req("initialize",{protocolVersion:"2025-11-25",capabilities:{},clientInfo:{name:"signal-lantern-component-attempt",version:"1"}});
 record("initialize",init);check(init.result?.protocolVersion==="2025-11-25","init failed");
 p.stdin.write(JSON.stringify({jsonrpc:"2.0",method:"notifications/initialized",params:{}})+"\n");
 const list=await req("tools/list",{});record("advertised_catalog",list.result);check(list.result?.tools?.length===10,"catalog mismatch");
 record("FIRST_BLOCKER",{reason:"CAPABILITY_ABSENT/FIXTURE_SCOPE",needed:"Create/select authorized fresh Signal Lantern project and author game root/menu/lanterns",actual:"Only fixed synthetic editor material/import and 2 fixed animation preview sessions. No project/scene/node/input/event/game-run write tools. No unsupported call attempted."});
 const cat=await call("get_studio_catalog");check(cat.scope==="fixed_synthetic_fixture"&&!cat.production,"unexpected registry");
 const m=await call("read_fixture_material"),a0=await call("read_fixture_preview",{preview:"preview_a"}),b0=await call("read_fixture_preview",{preview:"preview_b"});
 check(m.ok&&m.alias&&a0.ok&&b0.ok&&a0.session!==b0.session,"initial fixture state");
 let a=await call("seek_fixture_preview",{preview:"preview_a",session:a0.session,revision:a0.revision,seconds:.25});
 check(a.ok&&pose(a,.25)<1e-6,"preview seek pose");
 check((await call("start_fixture_import")).ok,"import start");
 let active=null,ready=null;const end=Date.now()+30000;
 while(Date.now()<end){const x=await call("read_fixture_import");if(x.phase==="ready"){ready=x;break;}if(x.phase==="importing"&&(x.scanning||x.importing)){active=x;break;}await sleep(100);}
 let bracket=false;
 if(active){a=await call("step_fixture_preview",{preview:"preview_a",session:a.session,revision:a.revision,seconds:.25});check(a.ok&&pose(a,.5)<1e-6,"preview step pose");const x=await call("read_fixture_import");bracket=x.phase==="importing"&&(x.scanning||x.importing);if(x.phase==="ready")ready=x;}
 while(!ready&&Date.now()<end){const x=await call("read_fixture_import");if(x.phase==="ready")ready=x;else await sleep(150);}
 check(ready?.verified&&!ready.scanning&&!ready.importing,"native import not verified");
 const fresh=await call("read_fixture_material");const edit=await call("apply_fixture_material",{token:fresh.token,color:[.10,.80,.90,1],roughness:.35,metallic:.10,energy:3});
 check(edit.ok&&edit.committed&&!edit.saved&&!edit.snapshot.alias&&edit.snapshot.control_original&&Math.abs(edit.snapshot.energy-3)<1e-6,"fixture commit");
 const undo=await call("undo_fixture_material",{token:edit.snapshot.token});check(undo.ok&&undo.snapshot.alias&&Math.abs(undo.snapshot.energy-m.energy)<1e-6,"fixture undo");
 const b=await call("read_fixture_preview",{preview:"preview_b"});check(b.ok&&pose(b,0)<1e-6&&b.revision===b0.revision,"independent preview unchanged");
 for(const preview of ["preview_a","preview_b"]){const r=await call("close_fixture_preview",{preview});check(r.ok&&r.closed&&r.source_unchanged,"preview closure");}
 fixtureStatus="MCP_FIXTURE_PROOF";record("component_summary",{fixtureStatus,pose_error:pose(a,active?.phase==="importing"?.5:.25),preview_bracketed_active_flags:bracket,original_game_authored:false});
 }catch(e){record("fixture_failure",String(e));}finally{
 p.stdin.end();const rc=await ended;record("host_close",{exit:rc,stderr:stderr.replace(/[A-Za-z]:\\[^\n\r]*/g,"[LOCAL_PATH]")});
 if(rc!==0||!stderr.includes("UNIFIED_FIXTURE_STUDIO_CLOSE_OK"))fixtureStatus="UNVERIFIED/PARTIAL";
 record("stage_A",{status,fixtureStatus,original_game_authored:false});
 fs.writeFileSync(path.join(__dirname,"evidence","stage-a.json"),JSON.stringify(log,null,2)+"\n");
 process.exitCode=fixtureStatus==="MCP_FIXTURE_PROOF"?0:2;
 }})();
