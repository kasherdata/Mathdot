"use strict";
// Explicitly launched, separate fixture-only testing transport.
// It can run only the bundled disposable game and one typed fixture edit.
// The client cannot choose an engine, process arguments, paths, scripts or methods.
const fs=require("node:fs"),path=require("node:path"),os=require("node:os"),cp=require("node:child_process"),crypto=require("node:crypto");
const V="2026-07-28", OLD="2025-11-25", PREFIX="io.modelcontextprotocol/";
const INFO={name:"mathdot-disposable-playtest",version:"0.1.0"},CAP={tools:{}};
const regexRev=/^[a-f0-9]{64}$/,regexId=/^[a-f0-9]{32}$/;
const obj=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
const only=(o,fields)=>obj(o)&&Object.keys(o).sort().join(",")===fields.slice().sort().join(",");
const int=(x,min,max)=>Number.isSafeInteger(x)&&x>=min&&x<=max;
const finite=x=>typeof x==="number"&&Number.isFinite(x)&&Math.abs(x)<=100000;
const actionMap=Object.freeze({idle:0,left:1,right:2});
const FIELDS=["project.godot","game.tscn","game.gd","test_driver.gd","visual_runner.gd","visual_runner.tscn","mathdot_position_fixture.tscn","addons/mathdot_fixture_editor/plugin.gd","addons/mathdot_fixture_editor/plugin.cfg"];
function revision(project){let hash=crypto.createHash("sha256");for(let name of FIELDS){let data=fs.readFileSync(path.join(project,name));if(data.length>1024*1024)throw Error("fixture file too large");hash.update(name).update("\0").update(crypto.createHash("sha256").update(data).digest());}return hash.digest("hex");}
const common={revision:{type:"string",pattern:"^[a-f0-9]{64}$"}};
function schema(properties){return {type:"object",properties,required:Object.keys(properties),additionalProperties:false};}
const readHints={readOnlyHint:true,destructiveHint:false,idempotentHint:true,openWorldHint:false};
const runHints={readOnlyHint:false,destructiveHint:false,idempotentHint:false,openWorldHint:false};
const tools=[
 {name:"get_fixture_state",description:"Current revision and pickup location of this adapter's disposable local toy game; never a user game.",inputSchema:schema({}),annotations:readHints},
 {name:"run_fixture_plan",description:"Replay bounded typed game input in a fresh local headless instance of the disposable fixture. Returns numeric observations and assertion outcomes.",inputSchema:{type:"object",properties:{...common,steps:{type:"array",minItems:1,maxItems:8,items:schema({action:{type:"string",enum:["idle","left","right"]},ticks:{type:"integer",minimum:1,maximum:120}})},assert_pickup:{type:"boolean"},visual:{type:"boolean",description:"Request a real GPU offscreen test viewport, or an explicit unavailable result when launcher has no GPU visual capability."}},required:["revision","steps","assert_pickup"],additionalProperties:false},annotations:runHints},
 {name:"edit_fixture_pickup",description:"Explicitly edit one pickup x position in this disposable fixture via the native editor transaction and save that fixture only. Requires exact current revision and old x; later test plans use a new revision.",inputSchema:schema({...common,expected_x:{type:"integer",minimum:0,maximum:60},new_x:{type:"integer",minimum:0,maximum:60}}),annotations:runHints}
];
function validatePlan(a){
 if(!(only(a,["revision","steps","assert_pickup"])||only(a,["revision","steps","assert_pickup","visual"])&&typeof a.visual==="boolean")||!regexRev.test(a.revision)||!Array.isArray(a.steps)||a.steps.length<1||a.steps.length>8||typeof a.assert_pickup!=="boolean")return null;
 let sum=0,steps=[];for(let r of a.steps){if(!only(r,["action","ticks"])||!Object.hasOwn(actionMap,r.action)||!int(r.ticks,1,120))return null;sum+=r.ticks;steps.push({action:actionMap[r.action],ticks:r.ticks});}return sum<=240?steps:null;
}
function resultMarker(output,prefix){
 const lines=output.split(/\r?\n/).filter(s=>s.startsWith(prefix));if(lines.length!==1)return null;
 try{return JSON.parse(lines[0].slice(prefix.length));}catch{return null;}
}
function validateResult(raw,steps,pickup,assertPickup,exit,visual=false){
 if(!obj(raw)||!regexId.test(raw.session)||!int(raw.checks,1,100)||!Array.isArray(raw.failures)||!Array.isArray(raw.observations)||raw.observations.length!==steps.length)return null;
 const refused=visual&&["unavailable_headless","unavailable_hardware_gpu","unavailable_test_viewport"].includes(raw.capture)&&raw.gpu_ms===null&&raw.renderer_cpu_ms===null;
 if(raw.failures.length>1||raw.failures.some(x=>x!=="pickup_reachable_once")||(!assertPickup&&raw.failures.length)||exit!==(refused?2:raw.failures.length?1:0))return null;
 if(visual&&!refused&&raw.capture!=="recorded")return null;
 if(visual&&!refused&&!(raw.gpu_ms===null||typeof raw.gpu_ms==="number"&&Number.isFinite(raw.gpu_ms)&&raw.gpu_ms>0))return null;
 if(visual&&!refused&&!(raw.renderer_cpu_ms===null||typeof raw.renderer_cpu_ms==="number"&&Number.isFinite(raw.renderer_cpu_ms)&&raw.renderer_cpu_ms>0))return null;
 let cumulative=0,observations=[];
 for(let i=0;i<steps.length;i++){const o=raw.observations[i],s=steps[i];cumulative+=s.ticks;
  if(!obj(o)||o.session!==raw.session||o.tick!==cumulative||o.action!==s.action||!finite(o.x)||!finite(o.y)||!int(o.score,0,1)||!int(o.wall_contacts,0,240)||o.coin_x!==pickup||o.wall_x!==40)return null;
  observations.push({tick:o.tick,action:Object.keys(actionMap).find(k=>actionMap[k]===o.action),x:o.x,y:o.y,score:o.score,wall_contacts:o.wall_contacts,coin_x:o.coin_x,wall_x:o.wall_x});}
 return {session:raw.session,checks:raw.checks,failures:raw.failures,passed:raw.failures.length===0,observations,
 ...(visual?{capture:raw.capture,gpu_ms:raw.gpu_ms,renderer_cpu_ms:raw.renderer_cpu_ms,...(raw.capture==="recorded"?{png_sha256:raw.png_sha256}:{})}:{})};
}
function readCapturedImage(file,observation){
 try{
  let st=fs.statSync(file);if(!st.isFile()||st.size>1500000)return null;
  let x=JSON.parse(fs.readFileSync(file,"utf8"));if(!obj(x)||x.schema!==1||x.session!==observation.session||x.tick!==observation.observations.at(-1).tick||x.width!==640||x.height!==360||!int(x.published_ms,Date.now()-120000,Date.now()+1000)||x.png_sha256!==observation.png_sha256||!regexRev.test(x.png_sha256)||typeof x.png_base64!=="string"||x.png_base64.length>1400000)return null;
  let png=Buffer.from(x.png_base64,"base64");if(png.toString("base64")!==x.png_base64||png.length<45||png.length>1048576||!png.subarray(0,8).equals(Buffer.from([137,80,78,71,13,10,26,10]))||png.toString("ascii",12,16)!=="IHDR"||png.readUInt32BE(16)!==640||png.readUInt32BE(20)!==360||!png.subarray(-12).equals(Buffer.from([0,0,0,0,73,69,78,68,174,66,96,130]))||crypto.createHash("sha256").update(png).digest("hex")!==x.png_sha256)return null;
  return x.png_base64;
 }catch{return null;}
}
function createFixture(engine,allowVisual=false){
 if(typeof engine!=="string"||!path.isAbsolute(engine)||!fs.statSync(engine).isFile())throw Error("Trusted launcher must supply an absolute Mathdot editor executable");
 const base=fs.mkdtempSync(path.join(os.tmpdir(),"mathdot-playtest-tool-")),project=path.join(base,"project");
 fs.cpSync(path.join(__dirname,"fixture"),project,{recursive:true,filter:p=>!p.split(path.sep).includes(".godot")});
 const conf=path.join(project,"project.godot");
 fs.appendFileSync(conf,'\n[editor_plugins]\nenabled=PackedStringArray("res://addons/mathdot_fixture_editor/plugin.cfg")\n');
 fs.mkdirSync(path.join(project,".godot"));
 let rev=revision(project),pickupX=50,seq=0,poisoned=false;
 function isolated(label){const profile=path.join(base,"profiles",label);for(let k of ["config","data","cache"])fs.mkdirSync(path.join(profile,k),{recursive:true});
  let env={...process.env,XDG_CONFIG_HOME:path.join(profile,"config"),XDG_DATA_HOME:path.join(profile,"data"),XDG_CACHE_HOME:path.join(profile,"cache")};if(process.platform==="win32"){env.APPDATA=env.XDG_CONFIG_HOME;env.LOCALAPPDATA=env.XDG_DATA_HOME;}return env;
 }
 function execute(label,args,timeout,realVisual=false){const r=cp.spawnSync(engine,[...(realVisual?[]:["--headless"]),"--path",project,...args],{cwd:project,env:isolated(label),encoding:"utf8",timeout,maxBuffer:2*1024*1024});
  let log=(r.stdout||"")+(r.stderr||"");fs.writeFileSync(path.join(base,label+".log"),log);
  if(r.error||r.signal||r.status===null||/^\s*(?:SCRIPT ERROR:|SHADER ERROR:|ERROR:)/m.test(log))return null;
  return {log,exit:r.status};
 }
 function checkRevision(requested){return !poisoned&&requested===rev&&revision(project)===rev;}
 function state(){return {scope:"disposable_fixture",revision:rev,pickup_x:pickupX,wall_x:40,available:!poisoned&&revision(project)===rev,visual_launcher_enabled:allowVisual,run_sequence:seq};}
 function run(a){
  let steps=validatePlan(a);if(!steps)return {error:"invalid typed plan"};
  if(!checkRevision(a.revision))return {error:"stale or unavailable fixture revision"};
  if(seq>=100)return {error:"fixture run bound"};
  const number=++seq;let label="test-"+number;
  fs.writeFileSync(path.join(project,".godot","mathdot_test_plan.json"),JSON.stringify({schema:1,steps,assert_pickup:a.assert_pickup}));
  const visual=a.visual===true,capturePath=path.join(project,".godot","mathdot_test_capture.json");
  // Never return a prior run's image; invalidate before each new authorized run.
  fs.rmSync(capturePath,{force:true});
  const flags=visual?["--rendering-method","forward_plus","--scene","res://visual_runner.tscn","--fixed-fps","60","--","--fixture-plan","--fixture-visual"]:["--fixed-fps","60","--","--fixture-plan"];
  let result=execute(label,flags,30000,visual&&allowVisual);
  if(!result)return {error:"native fixture execution failed"};
  let observation=validateResult(resultMarker(result.log,"NATIVE_TOY_RESULT="),steps,pickupX,a.assert_pickup,result.exit,visual);
  if(!observation||revision(project)!==rev){poisoned=true;return {error:"fixture output or revision mismatch"};}
  if(visual&&observation.capture==="recorded"){let image=readCapturedImage(capturePath,observation);if(!image)return {error:"invalid or stale fixture image"};observation._image_base64=image;}
  else if(fs.existsSync(capturePath)){return {error:"unexpected capture publication"};}
  return {scope:"disposable_fixture",run_sequence:number,revision:rev,...observation};
 }
 function edit(a){
  if(!only(a,["revision","expected_x","new_x"])||!regexRev.test(a.revision)||!int(a.expected_x,0,60)||!int(a.new_x,0,60)||a.expected_x===a.new_x)return {error:"invalid fixture edit"};
  if(!checkRevision(a.revision)||a.expected_x!==pickupX)return {error:"stale fixture revision or expected value"};
  if(seq>=100)return {error:"fixture run bound"};
  const number=++seq,label="edit-"+number;
  const req=path.join(project,".godot","mathdot_fixture_edit.json");
  fs.writeFileSync(req,JSON.stringify({schema:1,expected_x:a.expected_x,new_x:a.new_x}));
  let result;try{result=execute(label,["--editor"],90000);}finally{fs.rmSync(req,{force:true});}
  if(!result||result.exit!==0||!result.log.includes("EDIT_FIXTURE_CHECKS=7 FAILED=0")){poisoned=true;return {error:"fixture editor rejected or failed; state may have changed; session sealed"};}
  let previous=rev;rev=revision(project);if(previous===rev){poisoned=true;return {error:"no persisted fixture revision change"};}
  pickupX=a.new_x;return {scope:"disposable_fixture",committed:true,saved:true,previous_revision:previous,revision:rev,pickup_x:pickupX,run_sequence:number};
 }
 return {state,run,edit,base};
}
function session(fixture){
 let phase=0;
 return q=>{
 let id=obj(q)&&(typeof q.id==="string"||Number.isSafeInteger(q.id))?q.id:null;
 const err=(code,message,data)=>({jsonrpc:"2.0",id,error:{code,message,...(data?{data}:{})}});
 if(!obj(q)||q.jsonrpc!=="2.0"||typeof q.method!=="string"||("id" in q&&id===null))return err(-32600,"Invalid request");
 let p=q.params===undefined?{}:q.params;
 if(!("id" in q)){if(q.method==="notifications/initialized"&&phase===1)phase=2;return null;}
 if(!obj(p))return err(-32602,"Invalid params");
 const m=p._meta,modern=obj(m)&&Object.keys(m).some(k=>k.startsWith(PREFIX));
 const success=r=>({jsonrpc:"2.0",id,result:{...(modern?{resultType:"complete",_meta:{[PREFIX+"serverInfo"]:INFO}}:{}),...r}});
 if(q.method==="initialize"&&!modern){if(phase!==0||typeof p.protocolVersion!=="string"||!obj(p.clientInfo)||!obj(p.capabilities))return err(-32602,"Malformed or duplicate initialize");phase=1;return success({protocolVersion:OLD,capabilities:CAP,serverInfo:INFO});}
 if(modern){if(typeof m[PREFIX+"protocolVersion"]!=="string"||!obj(m[PREFIX+"clientCapabilities"]))return err(-32602,"Missing metadata");const v=m[PREFIX+"protocolVersion"];if(v!==V)return err(-32022,"Unsupported protocol version",{supported:[V,OLD],requested:v});}
 else{if(q.method==="ping")return success({});if(phase!==2||q.method==="server/discover")return err(-32602,"Initialize legacy client or provide modern request metadata");}
 const keys=Object.keys(p).filter(k=>k!=="_meta");
 if(q.method==="server/discover")return keys.length===0?success({supportedVersions:[V,OLD],capabilities:CAP,ttlMs:0,cacheScope:"private"}):err(-32602,"Unexpected parameters");
 if(q.method==="tools/list")return keys.length===0?success({tools}):err(-32602,"Unexpected parameters");
 if(q.method!=="tools/call")return err(-32601,"Method not found");
 if(keys.some(k=>k!=="name"&&k!=="arguments")||!tools.some(t=>t.name===p.name))return err(-32602,"Unknown tool");
 let a=p.arguments===undefined?{}:p.arguments,result;
 if(p.name==="get_fixture_state"){if(!only(a,[]))return err(-32602,"Unknown state arguments");result=fixture.state();}
 else if(p.name==="run_fixture_plan"){if(!validatePlan(a))return err(-32602,"Invalid typed plan");result=fixture.run(a);}
 else result=fixture.edit(a);
 if(result.error)return success({content:[{type:"text",text:result.error}],isError:true});
 const img=result._image_base64;delete result._image_base64;
 return success({content:[{type:"text",text:JSON.stringify(result)},...(img?[{type:"image",data:img,mimeType:"image/png"}]:[])]});
 };
}
async function main(){
 const fixture=createFixture(process.argv[2],process.argv[3]==="--allow-gpu-visual"),handle=session(fixture),decoder=new TextDecoder("utf-8",{fatal:true});
 console.error("Disposable fixture test artifacts: "+fixture.base);
 let line=Buffer.alloc(0);
 async function emit(reply){if(reply!==null)await new Promise((resolve,reject)=>process.stdout.write(JSON.stringify(reply)+"\n",e=>e?reject(e):resolve()));}
 for await(const chunk of process.stdin){let start=0;while(start<chunk.length){let newline=chunk.indexOf(10,start),end=newline<0?chunk.length:newline;
 if(line.length+end-start>8192){process.exitCode=1;return;}line=Buffer.concat([line,chunk.subarray(start,end)]);start=end+1;if(newline>=0){let q;try{q=JSON.parse(decoder.decode(line));}catch{await emit({jsonrpc:"2.0",id:null,error:{code:-32700,message:"Parse error"}});line=Buffer.alloc(0);continue;}await emit(handle(q));line=Buffer.alloc(0);}}}
 if(line.length)await emit({jsonrpc:"2.0",id:null,error:{code:-32700,message:"Truncated frame"}});
}
if(require.main===module)main().catch(e=>{console.error("Playtest transport error: "+e.message);process.exitCode=1;});
module.exports={validatePlan,validateResult,readCapturedImage,session,createFixture};
