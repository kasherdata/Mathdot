"use strict";
// The test harness starts only a known disposable project, never a user scene.
// The MCP adapter itself never starts a process or writes to the filesystem.
const fs=require("node:fs"),path=require("node:path"),os=require("node:os"),cp=require("node:child_process"),readline=require("node:readline"),assert=require("node:assert/strict"),crypto=require("node:crypto");
const V="2026-07-28",OLD="2025-11-25",PREFIX="io.modelcontextprotocol/";
const engine=process.argv[2];if(!engine||!path.isAbsolute(engine))throw Error("Pass an absolute local Mathdot editor executable path");
const base=fs.mkdtempSync(path.join(os.tmpdir(),"mathdot-native-mcp-")),project=path.join(base,"project");
fs.cpSync(path.join(__dirname,"fixture"),project,{recursive:true,filter:p=>!p.split(path.sep).includes(".godot")});
for(let k of ["config","data","cache"])fs.mkdirSync(path.join(base,k));
const env={...process.env,XDG_CONFIG_HOME:path.join(base,"config"),XDG_DATA_HOME:path.join(base,"data"),XDG_CACHE_HOME:path.join(base,"cache")};
if(process.platform==="win32"){env.APPDATA=env.XDG_CONFIG_HOME;env.LOCALAPPDATA=env.XDG_DATA_HOME;}
let checks=0;function check(x,label){assert.ok(x,"check "+(++checks)+": "+label);}
const fixtures=["fixture_a.tscn","fixture_b.tscn"],hash=f=>crypto.createHash("sha256").update(fs.readFileSync(path.join(project,f))).digest("hex"),initial=fixtures.map(hash);
const metadata=path.join(project,".godot","editor");
fs.mkdirSync(metadata,{recursive:true});
fs.copyFileSync(path.join(project,"fixture-metadata.cfg"),path.join(metadata,"project_metadata.cfg"));
if(process.argv.includes("--grid")){
 const p=path.join(project,"project.godot");
 fs.writeFileSync(p,fs.readFileSync(p,"utf8").replace("agent_bridge/publish_read_only_snapshot=true","agent_bridge/publish_read_only_snapshot=true\nimport_probe/use_grid=true"));
}
const out=fs.openSync(path.join(base,"editor.log"),"w");const editor=cp.spawn(engine,["--headless","--editor","--path",project],{env,stdio:["ignore",out,out]});
let editorExit=new Promise(resolve=>editor.on("exit",(code,signal)=>resolve({code,signal})));
const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));
function client(modern){
 let child=cp.spawn(process.execPath,[path.join(__dirname,"mathdot_mcp_adapter.cjs")],{cwd:project,stdio:["pipe","pipe","inherit"]}),idx=0,pending=new Map();
 readline.createInterface({input:child.stdout}).on("line",line=>{let res=JSON.parse(line),p=pending.get(res.id);if(p){pending.delete(res.id);clearTimeout(p.timer);p.resolve(res);}});
 child.on("exit",()=>{for(let p of pending.values()){clearTimeout(p.timer);p.reject(Error("adapter exited"));}pending.clear();});
 function req(method,params={}){let id=++idx;if(modern)params={_meta:{[PREFIX+"protocolVersion"]:V,[PREFIX+"clientCapabilities"]:{}},...params};
  return new Promise((resolve,reject)=>{let timer=setTimeout(()=>{pending.delete(id);reject(Error("RPC timeout"));},5000);pending.set(id,{resolve,reject,timer});child.stdin.write(JSON.stringify({jsonrpc:"2.0",id,method,params})+"\n");});}
 function note(method){child.stdin.write(JSON.stringify({jsonrpc:"2.0",method})+"\n");}
 async function tool(name,args={}){let r=await req("tools/call",{name,arguments:args});if(r.error)throw Error(JSON.stringify(r.error));return r.result.isError?null:JSON.parse(r.result.content[0].text);}
 return {child,req,note,tool};
}
const a=client(false),b=client(true);
async function waitFor(fn,timeout=40000){let t=Date.now()+timeout;while(Date.now()<t){let x=await fn();if(x)return x;await sleep(100);}throw Error("waiting for expected fixture state");}

const marker=()=>{try{return JSON.parse(fs.readFileSync(path.join(project,".godot","mathdot_import_probe_phase.json"),"utf8"));}catch{return null}};
async function main(){
 check((await a.req("initialize",{protocolVersion:OLD,capabilities:{},clientInfo:{name:"fixture",version:"0"}})).result.protocolVersion===OLD,"legacy");
 a.note("notifications/initialized");
 check((await b.req("server/discover")).result.supportedVersions.includes(V),"modern");
 check((await b.req("tools/list")).result.tools.length===3,"three bounded read tools");
 await waitFor(()=>marker()?.phase==="pending_fixture_barrier",60000);
 const p=await a.tool("get_editor_scene"),q=await b.tool("get_editor_scene");
 check(p&&q&&p.nodes.length===26&&p.nodes[0].name==="FixtureA"&&p.epoch===q.epoch&&p.revision===q.revision&&JSON.stringify(p.nodes)===JSON.stringify(q.nodes),"both clients see same stable selected scene during pending barrier");
 const r=await waitFor(async()=>{let x=await b.tool("get_editor_runs");return x?.instances?.length===1&&x.instances[0].debugger_status==="reported_pid_match"?x:null},10000);
 const before=await waitFor(async()=>{let x=await a.tool("get_editor_import_status");return x&&!x.scanning&&!x.importing?x:null},5000);
 check(!before.scanning&&!before.importing,"pending barrier distinct from actual scanner activity");
 check(!fs.existsSync(path.join(project,"generated_triangle.gltf")),"model source absent before release");
 fs.writeFileSync(path.join(project,".godot","mathdot_import_probe_release"),"release",{flag:"wx"});
 let activeMcp=false,activeSamples=0,bracketedReadPairs=0;
 await waitFor(async()=>{const x=await b.tool("get_editor_import_status");if(x?.scanning||x?.importing){
  activeMcp=true;activeSamples++;
  const [liveScene,liveRuns]=await Promise.all([a.tool("get_editor_scene",{epoch:p.epoch,revision:p.revision}),b.tool("get_editor_runs")]);
  const afterRead=await a.tool("get_editor_import_status");
  if((afterRead?.scanning||afterRead?.importing)&&liveScene?.mode==="unchanged"&&liveRuns?.instances?.[0]?.id===r.instances[0].id)bracketedReadPairs++;
 }const m=marker();return ["ready","failed"].includes(m?.phase)?m:null;},30000);
 const final=marker();
 if(final.phase!=="ready"){fs.writeFileSync(path.join(project,".godot","mathdot_import_probe_done"),"done",{flag:"wx"});await editorExit;}
 check(final.phase==="ready"&&final.active_seen&&(final.active_capture_ok||final.signal_capture_ok),"actual native import and active main-thread native capture");
 if(process.argv.includes("--grid")){
  check(bracketedReadPairs>0,"two independent client reads bracketed by actual active import reports");
  check(final.import_finish_tick>final.import_start_tick,"actual running game advanced physics ticks during import");
 }
 const after=await waitFor(async()=>{let x=await a.tool("get_editor_import_status");return x&&!x.scanning&&!x.importing&&x.revision>before.revision&&x.import_started_events>before.import_started_events&&x.import_finished_events>before.import_finished_events?x:null},10000);
 const other=await b.tool("get_editor_import_status");
 check(other.epoch===after.epoch&&other.revision===after.revision,"both clients see ready resource-event revision");
 check(after.last_reported_count>=1,"native import reported count");
 const unchanged=await a.tool("get_editor_scene",{epoch:p.epoch,revision:p.revision});
 check(unchanged.mode==="unchanged","scene revision unchanged by uninserted model import");
 const endRuns=await b.tool("get_editor_runs");
 check(endRuns.instances[0].id===r.instances[0].id&&endRuns.instances[0].debugger_status==="reported_pid_match","same actual game still debugger-connected");
 check(fixtures.every((f,i)=>hash(f)===initial[i]),"scene source bytes unchanged");
 fs.writeFileSync(path.join(project,".godot","mathdot_import_probe_done"),"done",{flag:"wx"});
 const status=await editorExit;check(status.code===0&&!status.signal,"native fixture exit");check(!fs.existsSync(path.join(project,".godot","mathdot_mcp_import_status.json")),"import publication removed on exit");
 console.log("MCP_IMPORT_CHECKS="+checks+" PASS; observed_active_mcp="+activeMcp+" active_samples="+activeSamples+" bracketed_read_pairs="+bracketedReadPairs+" final="+JSON.stringify(final)+" logs="+base);
}
main().catch(e=>{console.error(e.message);console.error("Fixture logs: "+base);process.exitCode=1;editor.kill();}).finally(()=>{a.child.stdin.end();b.child.stdin.end();fs.closeSync(out);});
