"use strict";
// Explicitly launched, internally owned disposable fixture only. No user paths or generic operations accepted.
const fs=require("node:fs"),path=require("node:path"),os=require("node:os"),cp=require("node:child_process"),crypto=require("node:crypto"),rl=require("node:readline");
const exact=(o,keys)=>o&&typeof o==="object"&&!Array.isArray(o)&&Object.keys(o).length===keys.length&&keys.every(k=>Object.hasOwn(o,k));
const number=(v,hi)=>typeof v==="number"&&Number.isFinite(v)&&v>=0&&v<=hi;
const token=v=>typeof v==="string"&&/^[a-f0-9]{32}$/.test(v);
const keySchema={type:"string",pattern:"^[a-f0-9]{32}$"};
const n=maximum=>({type:"number",minimum:0,maximum});
const schema=(properties)=>({type:"object",additionalProperties:false,properties,required:Object.keys(properties)});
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
const PREVIEWS=["preview_a","preview_b"];
const previewId={type:"string",enum:PREVIEWS};
const previewArgs=maximum=>schema({preview:previewId,session:keySchema,revision:{type:"integer",minimum:0,maximum:32},seconds:n(maximum)});
const tool=(name,description,inputSchema,readOnlyHint=false)=>({name,description,inputSchema,annotations:{readOnlyHint,destructiveHint:false,openWorldHint:false}});
const tools=[
 tool("get_studio_catalog","Fixed local fixture studio registry and availability.",schema({}),true),
 tool("read_fixture_material","Read fixed editor material projection; during import last native event observation is returned.",schema({}),true),
 tool("start_fixture_import","Start one fixed synthetic embedded grid import in the owned editor.",schema({})),
 tool("read_fixture_import","Read actual native import observation and verified readiness.",schema({}),true),
 tool("apply_fixture_material","One fixture-only four-field native material/light transaction, exact optimistic token.",schema({token:keySchema,color:{type:"array",minItems:4,maxItems:4,items:n(1)},roughness:n(1),metallic:n(1),energy:n(16)})),
 tool("undo_fixture_material","Undo only the fixture's single native edit.",schema({token:keySchema})),
 tool("read_fixture_preview","Read selected owned fixed animation preview worker.",schema({preview:previewId}),true),
 tool("seek_fixture_preview","Seek fixed Preview clip with exact preview/session/revision.",previewArgs(1)),
 tool("step_fixture_preview","Step fixed Preview clip with exact preview/session/revision.",previewArgs(.25)),
 tool("close_fixture_preview","Close only selected owned preview worker. Cannot reopen.",schema({preview:previewId}))
];
const registry=new Map();
const obsFile=path.join(project,".godot","material_import_observation.json");
let importStarted=false;
function importObservation(){
 if(!fs.existsSync(obsFile))return null;
 const raw=fs.readFileSync(obsFile,"utf8");if(raw.length>16384)throw Error("import observation bound");
 const o=JSON.parse(raw);if(!o.snapshot||!["pending","importing","verifying","ready"].includes(o.phase))throw Error("bad import observation");
 return o;
}
function importGate(o){return importStarted&&!(o?.phase==="ready"&&o.verified&&!o.scanning&&!o.importing);}
function observation(o){return o?{phase:o.phase,scanning:o.scanning,importing:o.importing,starts:o.starts,finishes:o.finishes,verified:o.verified,native_blocked_actual:o.native_blocked_actual,active_capture_ok:o.active_capture_ok,apply_attempts:o.apply_attempts}:{phase:importStarted?"pending":"idle",verified:false};}
function createPreview(id){
 const p=cp.spawn(process.execPath,[path.join(__dirname,"animation","host.cjs"),engine],{stdio:["pipe","pipe","pipe"]});
 let stderr="",closed=false,serial=0,waiting=new Map();
 p.stderr.on("data",x=>stderr+=x);
 const l=rl.createInterface({input:p.stdout});
 l.on("line",line=>{try{const q=JSON.parse(line),w=waiting.get(q.id);if(w){waiting.delete(q.id);w.resolve(q);}}catch(e){for(const w of waiting.values())w.reject(e);waiting.clear();}});
 const ended=new Promise(resolve=>p.on("close",rc=>{closed=true;for(const w of waiting.values())w.reject(Error("preview exited"));waiting.clear();resolve(rc);}));
 function request(method,params){if(closed)throw Error("preview closed");return new Promise((resolve,reject)=>{const i=++serial;waiting.set(i,{resolve,reject});p.stdin.write(JSON.stringify({jsonrpc:"2.0",id:i,method,params})+"\n");});}
 async function initialize(){const r=await request("initialize",{protocolVersion:"2025-11-25",capabilities:{},clientInfo:{name:"fixture-studio",version:"1"}});if(r.result?.protocolVersion!=="2025-11-25")throw Error("preview initialization");p.stdin.write(JSON.stringify({jsonrpc:"2.0",method:"notifications/initialized",params:{}})+"\n");}
 async function call(name,args){const r=await request("tools/call",{name,arguments:args});return r?.result?.content?.[0]?.type==="text"?JSON.parse(r.result.content[0].text):{ok:false,reason:"preview_adapter_refused"};}
 async function close(){if(closed)return {ok:false,reason:"preview_closed"};p.stdin.end();const rc=await ended;return {ok:rc===0&&stderr.includes("ANIMATION_MCP_NATIVE_CLOSE_OK"),preview:id,closed:true,source_unchanged:stderr.includes("source_and_copy_bytes_unchanged=true")};}
 return {id,p,initialize,call,close,get closed(){return closed}};
}
const error=(id,code,message)=>({jsonrpc:"2.0",id,error:{code,message}}),result=(id,r)=>({jsonrpc:"2.0",id,result:r});
const content=(id,r)=>result(id,{content:[{type:"text",text:JSON.stringify(r)}],...(r.ok===false?{isError:true}:{})});
let initialized=false,ready=false;
function previewArgsValid(a,step){
 return exact(a,["preview","session","revision","seconds"])&&PREVIEWS.includes(a.preview)&&token(a.session)&&Number.isInteger(a.revision)&&a.revision>=0&&a.revision<=32&&number(a.seconds,step?.25:1)&&(!step||a.seconds>0);
}
async function dispatch(q){
 const id=q?.id??null;
 if(q?.jsonrpc!=="2.0"||typeof q.method!=="string")return error(id,-32600,"invalid request");
 if(q.method==="initialize"&&Object.hasOwn(q,"id")&&!initialized&&q.params?.protocolVersion==="2025-11-25"){initialized=true;return result(id,{protocolVersion:"2025-11-25",capabilities:{tools:{}},serverInfo:{name:"mathdot-unified-fixture-studio",version:"0.1.0"}});}
 if(q.method==="notifications/initialized"&&!Object.hasOwn(q,"id")&&initialized){ready=true;return null;}
 if(!Object.hasOwn(q,"id"))return null;
 if(!ready)return error(id,-32002,"initialize first");
 if(q.method==="tools/list")return result(id,{tools});
 if(q.method!=="tools/call")return error(id,-32601,"unknown method");
 if(!exact(q.params,["name","arguments"]))return error(id,-32602,"invalid params");
 const a=q.params.arguments;
 const o=importObservation();
 switch(q.params.name){
 case "get_studio_catalog":
  if(!exact(a,[]))break;
  return content(id,{ok:true,scope:"fixed_synthetic_fixture",editor:"owned_material_editor",import:observation(o),previews:PREVIEWS.map(p=>({id:p,available:!registry.get(p).closed})),nativeMaterialApply:true,production:false});
 case "read_fixture_material":
  if(!exact(a,[]))break;
  if(importGate(o))return content(id,o?{...o.snapshot,import_observation:observation(o)}:{ok:false,reason:"observation_pending"});
  return content(id,await native("read"));
 case "start_fixture_import":
  if(!exact(a,[]))break;
  if(importStarted)return content(id,{ok:false,reason:"single_import_limit"});
  importStarted=true;return content(id,await native("start_import"));
 case "read_fixture_import":
  if(!exact(a,[]))break;return content(id,{ok:true,...observation(o)});
 case "apply_fixture_material":
  if(!exact(a,["token","color","roughness","metallic","energy"])||!token(a.token)||!Array.isArray(a.color)||a.color.length!==4||!a.color.every(x=>number(x,1))||!number(a.roughness,1)||!number(a.metallic,1)||!number(a.energy,16))break;
  if(!importStarted||importGate(o))return content(id,{ok:false,committed:false,reason:"import_barrier",import_observation:observation(o)});
  return content(id,await native("apply",a));
 case "undo_fixture_material":
  if(!exact(a,["token"])||!token(a.token))break;
  if(!importStarted||importGate(o))return content(id,{ok:false,reason:"import_barrier"});
  return content(id,await native("undo",a));
 case "read_fixture_preview":
 case "close_fixture_preview":
  if(!exact(a,["preview"])||!PREVIEWS.includes(a.preview))break;
  {const p=registry.get(a.preview);if(p.closed)return content(id,{ok:false,reason:"preview_closed"});
   const value=q.params.name==="close_fixture_preview"?await p.close():await p.call("read_fixture_animation",{});
   return content(id,{...value,preview:a.preview});}
 case "seek_fixture_preview":
 case "step_fixture_preview":
  {const step=q.params.name==="step_fixture_preview";if(!previewArgsValid(a,step))break;
   const p=registry.get(a.preview);if(p.closed)return content(id,{ok:false,reason:"preview_closed"});
   const v=await p.call(step?"step_fixture_animation":"seek_fixture_animation",{session:a.session,revision:a.revision,seconds:a.seconds});
   return content(id,{...v,preview:a.preview});}
 default:return error(id,-32601,"unknown fixture tool");
 }
 return error(id,-32602,"invalid fixture arguments");
}
const watchdog=setTimeout(()=>{for(const p of registry.values())if(!p.closed)p.p.kill();child.kill();process.exit(1);},120000);
(async()=>{
 try{
  for(const id of PREVIEWS)registry.set(id,createPreview(id));
  const first=await response(0);if(!first.ok||!first.alias||!first.fixture_bytes_unchanged)throw Error("fixture initial snapshot refusal");
  await Promise.all([...registry.values()].map(p=>p.initialize()));
  const input=rl.createInterface({input:process.stdin,crlfDelay:Infinity});
  for await(const line of input){if(line.length>8192)throw Error("line bound");let q;try{q=JSON.parse(line)}catch{process.stdout.write(JSON.stringify(error(null,-32700,"parse error"))+"\n");continue;}const r=await dispatch(q);if(r)process.stdout.write(JSON.stringify(r)+"\n");}
  for(const p of registry.values())if(!p.closed){const r=await p.close();if(!r.ok)throw Error("preview closure failed");}
  if(importGate(importObservation()))throw Error("import not complete");
  const final=await native("close"),until=Date.now()+10000;
  while(!exited&&Date.now()<until)await sleep(20);
  if(!final.ok||!unchanged()||!exited||exitCode!==0)throw Error("native closure or source bytes failed");
  if(fs.readFileSync(path.join(owner,"native.log"),"utf8").includes("ERROR:"))throw Error("native log error");
  process.stderr.write("UNIFIED_FIXTURE_STUDIO_CLOSE_OK source_and_copy_bytes_unchanged=true\n");
 }catch(e){process.stderr.write(String(e)+"\n");if(fs.existsSync(path.join(owner,"native.log")))process.stderr.write(fs.readFileSync(path.join(owner,"native.log"),"utf8").slice(-3000)+"\n");process.exitCode=1;}
 finally{clearTimeout(watchdog);for(const p of registry.values())if(!p.closed)p.p.kill();if(!exited)child.kill();fs.closeSync(log);fs.rmSync(owner,{recursive:true,force:true});}
})();
