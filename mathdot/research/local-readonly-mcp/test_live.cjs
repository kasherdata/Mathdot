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
async function main(){
 check((await a.req("initialize",{protocolVersion:OLD,capabilities:{},clientInfo:{name:"fixture",version:"0"}})).result.protocolVersion===OLD,"legacy");
 a.note("notifications/initialized");
 check((await b.req("server/discover")).result.supportedVersions.includes(V),"modern discover");
 check((await a.req("tools/list")).result.tools.length===2,"read-only tools");
 let first=await waitFor(async()=>{let x=await a.tool("get_editor_scene");return x?.nodes?.some(n=>n.name==="Leaf1")?x:null;});
 let other=await b.tool("get_editor_scene");check(other.epoch===first.epoch&&other.revision===first.revision&&JSON.stringify(other.nodes)===JSON.stringify(first.nodes),"both clients same initial snapshot");
 check(first.nodes.length===26,"actual editor structure");
 check((await a.tool("get_editor_scene",{epoch:first.epoch,revision:first.revision})).mode==="unchanged","same revision no payload");
 let runs=await b.tool("get_editor_runs");check(runs.tracked_launch_count===0&&!runs.editor_playing,"actual idle native run observer");
 let delta=await waitFor(async()=>{let r=await a.tool("get_editor_scene",{epoch:first.epoch,revision:first.revision});return r?.mode==="delta"&&r.upserts?.some(n=>n.name==="FixtureRenamed")?r:null;},12000);
 check(delta.base===first.revision&&delta.upserts.length===1,"actual rename delta");
 let renamed=await b.tool("get_editor_scene");check(renamed.nodes.some(n=>n.name==="FixtureRenamed")&&renamed.revision===delta.revision,"other client reads full revised state");
 let second=await waitFor(async()=>{let r=await a.tool("get_editor_scene",{epoch:delta.epoch,revision:delta.revision});return r?.mode==="full"&&r.epoch!==delta.epoch?r:null;},12000);
 check(second.nodes.length===2&&second.nodes.some(n=>n.name==="FixtureB"),"actual editor scene switch full resync");
 await waitFor(async()=>await a.tool("get_editor_scene")===null,12000);
 check(await b.tool("get_editor_runs")===null,"explicit disable removes both read capabilities");
 check(!fs.existsSync(path.join(project,".godot","mathdot_mcp_snapshot.json"))&&!fs.existsSync(path.join(project,".godot","mathdot_mcp_snapshot.lock")),"publication and own lock removed");
 const status=await editorExit;check(status.code===0&&!status.signal,"editor completed");
 check(fixtures.every((f,i)=>hash(f)===initial[i]),"fixture scene bytes unchanged");
 console.log("MCP_LIVE_CHECKS="+checks+" PASS; logs="+base);
}
main().catch(e=>{console.error(e.message);console.error("Fixture logs: "+base);process.exitCode=1;editor.kill();}).finally(()=>{a.child.stdin.end();b.child.stdin.end();fs.closeSync(out);});
