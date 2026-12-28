"use strict";
// Local internally owned synthetic copy. No caller filesystem or generic operation.
const fs=require("node:fs"),path=require("node:path"),os=require("node:os"),cp=require("node:child_process"),crypto=require("node:crypto"),rl=require("node:readline");
const exact=(o,keys)=>o&&typeof o==="object"&&!Array.isArray(o)&&Object.keys(o).length===keys.length&&keys.every(k=>Object.hasOwn(o,k));
const schema=properties=>({type:"object",additionalProperties:false,properties,required:Object.keys(properties)});
const args=maximum=>schema({session:{type:"string",pattern:"^[a-f0-9]{32}$"},revision:{type:"integer",minimum:0,maximum:32},seconds:{type:"number",minimum:0,maximum}});
const tools=[
 {name:"read_fixture_animation",description:"Read native pose and revision in this owned fixed animation fixture.",inputSchema:schema({}),annotations:{readOnlyHint:true,openWorldHint:false}},
 {name:"seek_fixture_animation",description:"Seek only the fixed Preview clip in this owned fixture; exact session and revision required.",inputSchema:args(1),annotations:{readOnlyHint:false,destructiveHint:false,openWorldHint:false}},
 {name:"step_fixture_animation",description:"Advance fixed Preview clip <=0.25 seconds; exact session and revision required.",inputSchema:args(0.25),annotations:{readOnlyHint:false,destructiveHint:false,openWorldHint:false}}
];
const fixtures=["project.godot","mathdot_preview_fixture.tscn","worker.gd"];
const engine=process.argv[2];
if(process.argv.length!==3||!engine||!path.isAbsolute(engine)||!fs.statSync(engine).isFile())throw Error("trusted absolute engine executable required");
const owner=fs.mkdtempSync(path.join(os.tmpdir(),"mathdot-animation-mcp-")),project=path.join(owner,"project");
fs.mkdirSync(project);for(const f of fixtures)fs.copyFileSync(path.join(__dirname,"fixture",f),path.join(project,f));
const box=path.join(project,".mailbox");fs.mkdirSync(box);
const digest=f=>crypto.createHash("sha256").update(fs.readFileSync(f)).digest("hex");
const original=Object.fromEntries(fixtures.map(f=>[f,digest(path.join(__dirname,"fixture",f))]));
const profile={...process.env};for(const [k,d] of [["XDG_DATA_HOME","data"],["XDG_CONFIG_HOME","config"],["XDG_CACHE_HOME","cache"],["APPDATA","appdata"],["LOCALAPPDATA","localappdata"]]){profile[k]=path.join(owner,d);fs.mkdirSync(profile[k]);}
const log=fs.openSync(path.join(owner,"native.log"),"w");
const child=cp.spawn(engine,["--headless","--path",project,"--script","worker.gd"],{stdio:["ignore",log,log],env:profile});
let exited=false,exitCode=null,childError=null;
child.on("error",e=>{childError=e.message;exited=true});child.on("exit",code=>{exited=true;exitCode=code});
const req=path.join(box,"request.json"),res=path.join(box,"response.json");
const sleep=ms=>new Promise(r=>setTimeout(r,ms));let seq=0;
async function response(expected){
 const until=Date.now()+16000;
 while(Date.now()<until){
  if(fs.existsSync(res)){const raw=fs.readFileSync(res,"utf8");fs.unlinkSync(res);if(raw.length>8192)throw Error("response bound");const q=JSON.parse(raw);if(!exact(q,["seq","data"])||q.seq!==expected||!q.data||typeof q.data!=="object")throw Error("response mismatch");return q.data;}
  if(exited)throw Error(childError||"native process exited "+exitCode);await sleep(20);
 }
 throw Error("native response timeout");
}
async function native(op,args={}){
 if(seq>=90&&op!=="close")throw Error("fixture request count bound");
 seq++;fs.writeFileSync(req+".tmp",JSON.stringify({seq,op,args}),{flag:"wx"});fs.renameSync(req+".tmp",req);return response(seq);
}
function unchanged(){return fixtures.every(f=>digest(path.join(__dirname,"fixture",f))===original[f]&&digest(path.join(project,f))===original[f]);}
function write(x){process.stdout.write(JSON.stringify(x)+"\n")}
const error=(id,code,message)=>({jsonrpc:"2.0",id,error:{code,message}}),result=(id,r)=>({jsonrpc:"2.0",id,result:r});
function content(id,r){return result(id,{content:[{type:"text",text:JSON.stringify(r)}],...(r.ok===false?{isError:true}:{})});}
let initialized=false,ready=false;
async function dispatch(q){
 const id=q?.id??null;
 if(q?.jsonrpc!=="2.0"||typeof q.method!=="string")return error(id,-32600,"invalid request");
 if(q.method==="initialize"&&Object.hasOwn(q,"id")&&!initialized&&q.params?.protocolVersion==="2025-11-25"){initialized=true;return result(id,{protocolVersion:"2025-11-25",capabilities:{tools:{}},serverInfo:{name:"mathdot-animation-fixture",version:"0.1.0"}})}
 if(q.method==="notifications/initialized"&&!Object.hasOwn(q,"id")&&initialized){ready=true;return null}
 if(!Object.hasOwn(q,"id"))return null;
 if(!ready)return error(id,-32002,"initialize first");
 if(q.method==="tools/list")return result(id,{tools});
 if(q.method!=="tools/call")return error(id,-32601,"unknown method");
 if(!exact(q.params,["name","arguments"]))return error(id,-32602,"invalid params");
 const a=q.params.arguments,kind=q.params.name;
 if(kind==="read_fixture_animation"&&exact(a,[]))return content(id,await native("read"));
 if(kind==="seek_fixture_animation"||kind==="step_fixture_animation"){
  const step=kind==="step_fixture_animation";
  if(exact(a,["session","revision","seconds"])&&typeof a.session==="string"&&/^[a-f0-9]{32}$/.test(a.session)&&Number.isInteger(a.revision)&&a.revision>=0&&a.revision<=32&&typeof a.seconds==="number"&&Number.isFinite(a.seconds)&&a.seconds>=0&&a.seconds<=(step?.25:1)&&(!step||a.seconds>0))return content(id,await native(step?"step":"seek",a));
  return error(id,-32602,"invalid fixture arguments");
 }
 return error(id,-32601,"unknown fixture tool or arguments");
}
(async()=>{try{
 const first=await response(0);if(!first.ok||first.revision!==0||first.time!==0)throw Error("initial native snapshot failed");
 const input=rl.createInterface({input:process.stdin,crlfDelay:Infinity});
 for await(const line of input){if(line.length>8192)throw Error("line bound");let q;try{q=JSON.parse(line)}catch{write(error(null,-32700,"parse error"));continue}const r=await dispatch(q);if(r)write(r)}
 const final=await native("close"),until=Date.now()+8000;
 while(!exited&&Date.now()<until)await sleep(20);
 if(!final.ok||!unchanged()||!exited||exitCode!==0)throw Error("closure/source failed");
 if(fs.readFileSync(path.join(owner,"native.log"),"utf8").includes("ERROR:"))throw Error("native error");
 process.stderr.write("ANIMATION_MCP_NATIVE_CLOSE_OK source_and_copy_bytes_unchanged=true\n");
}catch(e){process.stderr.write(String(e)+"\n"+fs.readFileSync(path.join(owner,"native.log"),"utf8").slice(-3000)+"\n");process.exitCode=1}
finally{if(!exited)child.kill();fs.closeSync(log);fs.rmSync(owner,{recursive:true,force:true})}})();
