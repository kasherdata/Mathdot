"use strict";
// Explicitly launched, internally owned disposable fixture only. No user paths or generic operations accepted.
const fs=require("node:fs"),path=require("node:path"),os=require("node:os"),cp=require("node:child_process"),crypto=require("node:crypto"),rl=require("node:readline");
const exact=(o,keys)=>o&&typeof o==="object"&&!Array.isArray(o)&&Object.keys(o).length===keys.length&&keys.every(k=>Object.hasOwn(o,k));
const finite=v=>typeof v==="number"&&Number.isFinite(v)&&Math.abs(v)<=4;
const cell=c=>exact(c,["x","z","expected","height"])&&Number.isInteger(c.x)&&c.x>=0&&c.x<4&&Number.isInteger(c.z)&&c.z>=0&&c.z<3&&finite(c.expected)&&finite(c.height);
const token=v=>Number.isSafeInteger(v)&&v>0;
const keySchema={type:"integer",minimum:1};

const schema=(properties)=>({type:"object",additionalProperties:false,properties,required:Object.keys(properties)});
const cellSchema=schema({x:{type:"integer",minimum:0,maximum:3},z:{type:"integer",minimum:0,maximum:2},expected:{type:"number",minimum:-4,maximum:4},height:{type:"number",minimum:-4,maximum:4}});
const tools=[
 {name:"read_fixture_terrain",description:"Read disposable 4×3 native height grid.",inputSchema:schema({}),annotations:{readOnlyHint:true,openWorldHint:false}},
 {name:"preflight_fixture_terrain",description:"Read-only typed cell diagnostics on the same fixed 4×3 fixture. Current token required; no commit or save.",inputSchema:schema({token:keySchema,cells:{type:"array",minItems:1,maxItems:4,items:cellSchema}}),annotations:{readOnlyHint:true,openWorldHint:false}},
 {name:"apply_fixture_terrain",description:"One native transaction on fixed fixture only. Current token required. No save.",inputSchema:schema({token:keySchema,cells:{type:"array",minItems:1,maxItems:4,items:cellSchema}}),annotations:{readOnlyHint:false,destructiveHint:false,openWorldHint:false}},
 {name:"undo_fixture_terrain",description:"Undo the fixture's single native transaction. No save.",inputSchema:schema({token:keySchema}),annotations:{readOnlyHint:false,destructiveHint:false,openWorldHint:false}}
];
const fixtures=["project.godot","terrain_fixture.tscn","other.tscn","addons/terrain_probe/plugin.cfg","addons/terrain_probe/plugin.gd"];
const engine=process.argv[2];
if(process.argv.length!==3||!engine||!path.isAbsolute(engine)||!fs.statSync(engine).isFile())throw Error("pass one trusted absolute engine executable path");
const owner=fs.mkdtempSync(path.join(os.tmpdir(),"mathdot-terrain-mcp-")),project=path.join(owner,"project");
fs.mkdirSync(project);for(const f of fixtures){const p=path.join(project,f);fs.mkdirSync(path.dirname(p),{recursive:true});fs.copyFileSync(path.join(__dirname,"fixture",f),p);}
const digest=f=>crypto.createHash("sha256").update(fs.readFileSync(f)).digest("hex");
const original=Object.fromEntries(fixtures.map(f=>[f,digest(path.join(__dirname,"fixture",f))]));
const profile={...process.env};for(const [k,d] of [["XDG_DATA_HOME","data"],["XDG_CONFIG_HOME","config"],["XDG_CACHE_HOME","cache"],["APPDATA","appdata"],["LOCALAPPDATA","localappdata"]]){profile[k]=path.join(owner,d);fs.mkdirSync(profile[k]);}
const log=fs.openSync(path.join(owner,"native.log"),"w");
const child=cp.spawn(engine,["--headless","--editor","--path",project],{stdio:["ignore",log,log],env:profile});
let exited=false,exitCode=null,childError=null;child.on("error",e=>{childError=e.message;exited=true;});child.on("exit",code=>{exited=true;exitCode=code;});
const req=path.join(project,".godot","terrain_probe_request.json"),res=path.join(project,".godot","terrain_probe_response.json");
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
function write(x){process.stdout.write(JSON.stringify(x)+"\n");}
const error=(id,code,message)=>({jsonrpc:"2.0",id,error:{code,message}});
function result(id,r){return {jsonrpc:"2.0",id,result:r};}
function content(id,r){return result(id,{content:[{type:"text",text:JSON.stringify(r)}],...(r.ok===false?{isError:true}:{})});}
let initialized=false,ready=false;
async function dispatch(q){
 const id=q?.id??null;
 if(q?.jsonrpc!=="2.0"||typeof q.method!=="string")return error(id,-32600,"invalid request");
 if(q.method==="initialize"&&Object.hasOwn(q,"id")&&!initialized&&q.params?.protocolVersion==="2025-11-25"){initialized=true;return result(id,{protocolVersion:"2025-11-25",capabilities:{tools:{}},serverInfo:{name:"mathdot-terrain-fixture",version:"0.2.0"}});}
 if(q.method==="notifications/initialized"&&!Object.hasOwn(q,"id")&&initialized){ready=true;return null;}
 if(!Object.hasOwn(q,"id"))return null;
 if(!ready)return error(id,-32002,"initialize first");
 if(q.method==="tools/list")return result(id,{tools});
 if(q.method!=="tools/call")return error(id,-32601,"unknown method");
 const p=q.params;
 if(!exact(p,["name","arguments"]))return error(id,-32602,"invalid params");
 const a=p.arguments;
 switch(p.name){
  case "read_fixture_terrain": if(!exact(a,[]))break;return content(id,await native("read"));
  case "preflight_fixture_terrain":
  case "apply_fixture_terrain":
   if(!exact(a,["token","cells"])||!token(a.token)||!Array.isArray(a.cells)||a.cells.length<1||a.cells.length>4||!a.cells.every(cell))break;
   return content(id,await native(p.name==="preflight_fixture_terrain"?"preflight":"apply",a));
  case "undo_fixture_terrain":if(!exact(a,["token"])||!token(a.token))break;return content(id,await native("undo",a));
  default:return error(id,-32601,"unknown fixture tool");
 }
 return error(id,-32602,"invalid fixture arguments");
}
(async()=>{
 try{
  const first=await response(0);if(!first.ok||!first.alias||!first.fixture_bytes_unchanged)throw Error("fixture initial snapshot refusal");
  const input=rl.createInterface({input:process.stdin,crlfDelay:Infinity});
  for await(const line of input){if(line.length>8192)throw Error("line bound");let q;try{q=JSON.parse(line);}catch{write(error(null,-32700,"parse error"));continue;}let r=await dispatch(q);if(r)write(r);}
  const final=await native("close");const until=Date.now()+10000;
  while(!exited&&Date.now()<until)await sleep(20);
  if(!final.ok||!unchanged()||!exited||exitCode!==0)throw Error("native closure or source bytes failed");
  const nativeLog=fs.readFileSync(path.join(owner,"native.log"),"utf8");if(nativeLog.includes("ERROR:"))throw Error("native errors: "+nativeLog.slice(-3000));
  process.stderr.write("TERRAIN_MCP_NATIVE_CLOSE_OK source_and_copy_bytes_unchanged=true\n");
 }catch(e){process.stderr.write(String(e)+"\n");if(fs.existsSync(path.join(owner,"native.log")))process.stderr.write(fs.readFileSync(path.join(owner,"native.log"),"utf8").slice(-3000)+"\n");process.exitCode=1;}
 finally{if(!exited)child.kill();fs.closeSync(log);fs.rmSync(owner,{recursive:true,force:true});}
})();
