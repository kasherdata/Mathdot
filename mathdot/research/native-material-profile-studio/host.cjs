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
const fixtures=["project.godot","other.tscn","addons/mathdot_material_probe/plugin.cfg","addons/mathdot_material_probe/plugin.gd"];
const supported=new Map([
 ["box_blue",{source:"box_blue.tscn",hash:"5ab5bee685aae932bd5f5bd592c10d779892378c226ca0242de2f44442ae91f1"}],
 ["sphere_amber",{source:"sphere_amber.tscn",hash:"5178c6b098a971862f412ecee9d1a6014569b1e08e8355428d4a1de9b8da4702"}]
]);
const engine=process.argv[2],profileId=process.argv[3],selected=supported.get(profileId);
if(process.argv.length!==4||!engine||!path.isAbsolute(engine)||!fs.statSync(engine).isFile())throw Error("pass one trusted absolute engine executable path and one fixed profile ID");
if(!selected)throw Error("unsupported fixture profile");
const digest=f=>crypto.createHash("sha256").update(fs.readFileSync(f)).digest("hex");
const source=path.join(__dirname,"profiles",selected.source);
for(const r of supported.values())if(digest(path.join(__dirname,"profiles",r.source))!==r.hash)throw Error("profile source hash mismatch");
const owner=fs.mkdtempSync(path.join(os.tmpdir(),"mathdot-material-profile-")),project=path.join(owner,"project");
fs.mkdirSync(project);for(const f of fixtures){const p=path.join(project,f);fs.mkdirSync(path.dirname(p),{recursive:true});fs.copyFileSync(path.join(__dirname,"fixture",f),p);}
fs.copyFileSync(source,path.join(project,"mathdot_material_fixture.tscn"));
fs.writeFileSync(path.join(project,"fixture-profile.txt"),profileId,{flag:"wx"});
const original=Object.fromEntries(fixtures.map(f=>[f,digest(path.join(__dirname,"fixture",f))]));
const stagedProfileHash=digest(path.join(project,"fixture-profile.txt"));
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
function unchanged(){return fixtures.every(f=>digest(path.join(__dirname,"fixture",f))===original[f]&&digest(path.join(project,f))===original[f])&&[...supported.values()].every(r=>digest(path.join(__dirname,"profiles",r.source))===r.hash)&&digest(path.join(project,"mathdot_material_fixture.tscn"))===selected.hash&&digest(path.join(project,"fixture-profile.txt"))===stagedProfileHash;}
function write(x){process.stdout.write(JSON.stringify(x)+"\n");}
const error=(id,code,message)=>({jsonrpc:"2.0",id,error:{code,message}});
function result(id,r){return {jsonrpc:"2.0",id,result:r};}
function content(id,r){return result(id,{content:[{type:"text",text:JSON.stringify(r)}],...(r.ok===false?{isError:true}:{})});}
let initialized=false,ready=false;
async function dispatch(q){
 const id=q?.id??null;
 if(q?.jsonrpc!=="2.0"||typeof q.method!=="string")return error(id,-32600,"invalid request");
 if(q.method==="initialize"&&Object.hasOwn(q,"id")&&!initialized&&q.params?.protocolVersion==="2025-11-25"){initialized=true;return result(id,{protocolVersion:"2025-11-25",capabilities:{tools:{}},serverInfo:{name:"mathdot-material-profile-fixture",version:"0.1.0"}});}
 if(q.method==="notifications/initialized"&&!Object.hasOwn(q,"id")&&initialized){ready=true;return null;}
 if(!Object.hasOwn(q,"id"))return null;
 if(!ready)return error(id,-32002,"initialize first");
 if(q.method==="tools/list")return result(id,{tools});
 if(q.method!=="tools/call")return error(id,-32601,"unknown method");
 const p=q.params;
 if(!exact(p,["name","arguments"]))return error(id,-32602,"invalid params");
 const a=p.arguments;
 switch(p.name){
  case "read_fixture_material": if(!exact(a,[]))break;return content(id,await native("read"));
  case "apply_fixture_material":
   if(!exact(a,["token","color","roughness","metallic","energy"])||!token(a.token)||!Array.isArray(a.color)||a.color.length!==4||!a.color.every(x=>number(x,1))||!number(a.roughness,1)||!number(a.metallic,1)||!number(a.energy,16))break;
   return content(id,await native("apply",a));
  case "undo_fixture_material":if(!exact(a,["token"])||!token(a.token))break;return content(id,await native("undo",a));
  default:return error(id,-32601,"unknown fixture tool");
 }
 return error(id,-32602,"invalid fixture arguments");
}
(async()=>{
 try{
  const first=await response(0);if(!first.ok||!first.alias||!first.fixture_bytes_unchanged||first.profile!==profileId||first.scene_sha256!==selected.hash)throw Error("fixture initial snapshot refusal");
  const input=rl.createInterface({input:process.stdin,crlfDelay:Infinity});
  for await(const line of input){if(line.length>8192)throw Error("line bound");let q;try{q=JSON.parse(line);}catch{write(error(null,-32700,"parse error"));continue;}let r=await dispatch(q);if(r)write(r);}
  const final=await native("close");const until=Date.now()+10000;
  while(!exited&&Date.now()<until)await sleep(20);
  if(!final.ok||!unchanged()||!exited||exitCode!==0)throw Error("native closure or source bytes failed");
  const nativeLog=fs.readFileSync(path.join(owner,"native.log"),"utf8");if(nativeLog.includes("ERROR:"))throw Error("native errors: "+nativeLog.slice(-3000));
  process.stderr.write("MATERIAL_PROFILE_MCP_CLOSE_OK source_and_copy_bytes_unchanged=true\n");
 }catch(e){process.stderr.write(String(e)+"\n");if(fs.existsSync(path.join(owner,"native.log")))process.stderr.write(fs.readFileSync(path.join(owner,"native.log"),"utf8").slice(-3000)+"\n");process.exitCode=1;}
 finally{if(!exited)child.kill();fs.closeSync(log);fs.rmSync(owner,{recursive:true,force:true});}
})();
