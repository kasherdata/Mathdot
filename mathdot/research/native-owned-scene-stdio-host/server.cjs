"use strict";
// Trusted fixture launcher. MCP clients cannot choose an executable, profile, path, or method.
const fs=require("node:fs"),path=require("node:path"),os=require("node:os"),crypto=require("node:crypto"),cp=require("node:child_process");
const {setTimeout:delay}=require("node:timers/promises");
const {makeProtocol,entriesValid}=require("./protocol.cjs");
const MAX=65536, MAX_LOG=4*1024*1024;
const args=process.argv.slice(2);
const enabled=args.length===2&&args[0]==="--trusted-fixture";
if(args.length&&!enabled){console.error("Use no arguments (disabled) or --trusted-fixture <trusted matching absolute editor executable>.");process.exit(2)}
if(enabled&&(!path.isAbsolute(args[1])||!fs.existsSync(args[1])||!fs.statSync(args[1]).isFile())){console.error("Trusted editor executable required.");process.exit(2)}
const engine=enabled?args[1]:null;
function hex(){return crypto.randomBytes(16).toString("hex")}
function sha(bytes){return crypto.createHash("sha256").update(bytes).digest("hex")}
function ownKeys(v,w){return v!==null&&typeof v==="object"&&!Array.isArray(v)&&Object.keys(v).length===w.length&&w.every(k=>Object.hasOwn(v,k))}
function utf8(bytes){return new TextDecoder("utf-8",{fatal:true}).decode(bytes)}
function validResult(r,project){
 if(!r||typeof r!=="object"||Array.isArray(r)||typeof r.ok!=="boolean")return false;
 if(r.ok){
  const fields=["ok","project_id","revision","native_revision","phase","live_verified","entries","disk_sha256","saved","discarded","terminal","readback_nodes"];
  const phases=["new","blank","applied","undone","saved","sealed"];
  return ownKeys(r,fields)&&r.project_id===project&&Number.isSafeInteger(r.revision)&&r.revision>=0&&r.revision<=8&&Number.isSafeInteger(r.native_revision)&&r.native_revision>=0&&r.native_revision<=8&&phases.includes(r.phase)&&["live_verified","saved","discarded","terminal"].every(k=>typeof r[k]==="boolean")&&Array.isArray(r.entries)&&(r.entries.length===0||entriesValid(r.entries))&&typeof r.disk_sha256==="string"&&(/^[a-f0-9]{64}$/.test(r.disk_sha256)||r.phase==="new"&&r.disk_sha256==="")&&Number.isSafeInteger(r.readback_nodes)&&r.readback_nodes>=0&&r.readback_nodes<=65;
 }
 const allowed=["ok","reason","phase","revision","commit_attempted","rolled_back","disk_write_attempted"];
 return Object.keys(r).every(k=>allowed.includes(k))&&typeof r.reason==="string"&&/^[a-z_]{1,64}$/.test(r.reason)&&(!Object.hasOwn(r,"phase")||["new","blank","applied","undone","saved","sealed"].includes(r.phase))&&(!Object.hasOwn(r,"revision")||Number.isSafeInteger(r.revision)&&r.revision>=0&&r.revision<=8)&&["commit_attempted","rolled_back","disk_write_attempted"].every(k=>!Object.hasOwn(r,k)||typeof r[k]==="boolean");
}
class Fixture {
 constructor(){
  this.owned=fs.mkdtempSync(path.join(os.tmpdir(),"mathdot-owned-stdio-"));
  this.project=path.join(this.owned,"project");this.profile=path.join(this.owned,"profile");this.tmp=path.join(this.owned,"tmp");
  for(const p of [this.project,this.profile,this.tmp])fs.mkdirSync(p,{mode:0o700});
  this.box=path.join(this.project,".mathdot_owned_mailbox");fs.mkdirSync(this.box,{mode:0o700});
  const add=path.join(this.project,"addons","mathdot_owned_stdio");fs.mkdirSync(add,{recursive:true,mode:0o700});
  const fixture=path.join(__dirname,"fixture","addons","mathdot_owned_stdio");
  const adapter=path.join(__dirname,"..","native-owned-scene-local-host","fixture","addons","mathdot_owned_host","adapter.gd");
  this.copies=[["plugin.cfg",path.join(fixture,"plugin.cfg")],["plugin.gd",path.join(fixture,"plugin.gd")],["adapter.gd",adapter]].map(([name,src])=>{
   const dest=path.join(add,name),digest=sha(fs.readFileSync(src));fs.copyFileSync(src,dest,fs.constants.COPYFILE_EXCL);return{src,dest,digest};
  });
  this.owner=hex();this.projectId=hex();this.session=hex();this.sequence=0;this.poisoned=false;this.uncertain=false;this.savedSha=null;
  this.blank=Buffer.from('[gd_scene format=3]\n\n[node name="MathdotOwnedScene" type="Node"]\n',"utf8");this.initialSha=sha(this.blank);
  this.cfg='config_version=5\n[application]\nconfig/name="Mathdot Owned Stdio '+this.projectId+'"\nrun/main_scene="res://mathdot_owned_scene.tscn"\n[editor_plugins]\nenabled=PackedStringArray("res://addons/mathdot_owned_stdio/plugin.cfg")\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n[mathdot]\nowned_authoring/enabled=true\nowned_authoring/host_enabled=true\nowned_authoring/stdio_enabled=true\nowned_authoring/host_owner_id="'+this.owner+'"\nowned_authoring/project_id="'+this.projectId+'"\nowned_authoring/stdio_session_id="'+this.session+'"\nowned_authoring/initial_scene_sha256="'+this.initialSha+'"\n';
  fs.writeFileSync(path.join(this.project,"project.godot"),this.cfg,{flag:"wx"});
  fs.writeFileSync(path.join(this.project,"mathdot_owned_scene.tscn"),this.blank,{flag:"wx"});
  this.env={...process.env,TEMP:this.tmp,TMP:this.tmp,TMPDIR:this.tmp,APPDATA:path.join(this.profile,"appdata"),LOCALAPPDATA:path.join(this.profile,"localappdata"),XDG_CONFIG_HOME:path.join(this.profile,"config"),XDG_DATA_HOME:path.join(this.profile,"data"),XDG_CACHE_HOME:path.join(this.profile,"cache")};
  for(const k of ["APPDATA","LOCALAPPDATA","XDG_CONFIG_HOME","XDG_DATA_HOME","XDG_CACHE_HOME"])fs.mkdirSync(this.env[k],{recursive:true,mode:0o700});
  this.log=path.join(this.owned,"native.log");this.exited=false;this.exitCode=null;this.childError=false;this.child=null;
 }
 slot(name){return path.join(this.box,name)} // all names below are constants, not call fields
 exists(name){return fs.existsSync(this.slot(name))}
 read(name){
  const file=this.slot(name),st=fs.lstatSync(file);if(!st.isFile()||st.isSymbolicLink()||st.size<1||st.size>MAX)throw Error("invalid fixed slot");
  const bytes=fs.readFileSync(file);if(bytes.length<1||bytes.length>MAX)throw Error("invalid fixed slot bytes");return JSON.parse(utf8(bytes));
 }
 publish(temp,name,value){
  if(this.exists(temp)||this.exists(name))throw Error("occupied fixed slot");
  const data=Buffer.from(JSON.stringify(value),"utf8");if(data.length>MAX)throw Error("slot limit");
  fs.writeFileSync(this.slot(temp),data,{flag:"wx",mode:0o600});fs.renameSync(this.slot(temp),this.slot(name));
 }
 async wait(name,ms){
  const end=Date.now()+ms;while(Date.now()<end){if(this.exited||this.childError)throw Error("fixture editor exited");if(fs.existsSync(this.log)&&fs.statSync(this.log).size>MAX_LOG)throw Error("fixture log limit");if(this.exists(name))return this.read(name);await delay(25)}throw Error("fixed slot timeout");
 }
 async start(){
  const fd=fs.openSync(this.log,"wx",0o600);
  try{this.child=cp.spawn(engine,["--headless","--editor","--path",this.project,"--audio-driver","Dummy"],{env:this.env,stdio:["ignore",fd,fd],windowsHide:true,shell:false})}finally{fs.closeSync(fd)}
  this.child.on("error",()=>{this.childError=true;this.exited=true});
  this.child.on("exit",code=>{this.exited=true;this.exitCode=code});
  const r=await this.wait("ready.json",60000);
  if(!ownKeys(r,["session","ready"])||r.session!==this.session||r.ready!==true)throw Error("invalid fixture readiness");
  fs.unlinkSync(this.slot("ready.json"));
 }
 async invoke(request){
  if(this.poisoned)return{ok:false,reason:"fixture_transport_poisoned",transport_uncertain:this.uncertain};
  let published=false;
  try{
   if(this.exited||this.sequence>=64||this.exists("response.json")||this.exists("response.tmp")||this.exists("request.json")||this.exists("request.tmp"))throw Error("fixture not ready");
   const sequence=++this.sequence;
   this.publish("request.tmp","request.json",{session:this.session,sequence,request:{...request,owner_id:this.owner,project_id:this.projectId}});published=true;
   const r=await this.wait("response.json",15000);
   if(!ownKeys(r,["session","sequence","result"])||r.session!==this.session||r.sequence!==sequence||!validResult(r.result,this.projectId))throw Error("invalid fixed response");
   if(this.exists("request.json"))throw Error("request slot not consumed");
   fs.unlinkSync(this.slot("response.json"));
   if(r.result.ok&&r.result.saved===true&&request.operation==="save"){
    if(typeof r.result.disk_sha256!=="string"||!/^[a-f0-9]{64}$/.test(r.result.disk_sha256))throw Error("invalid save digest");
    this.savedSha=r.result.disk_sha256;
   }
   if(r.result.disk_write_attempted===true&&!r.result.ok)this.uncertain=true;
   if(r.result.commit_attempted===true&&!r.result.ok&&r.result.rolled_back!==true)this.uncertain=true;
   return r.result;
  }catch(e){this.poisoned=true;this.uncertain=this.uncertain||published;return{ok:false,reason:"fixture_transport_poisoned",transport_uncertain:this.uncertain}}
 }
 async stop(){
  if(this.child&&!this.exited){
   try{fs.writeFileSync(this.slot("stop"),"stop\n",{flag:"wx",mode:0o600})}catch{}
   const end=Date.now()+10000;while(!this.exited&&Date.now()<end)await delay(50);
   if(!this.exited){this.poisoned=true;this.child.kill();const limit=Date.now()+2000;while(!this.exited&&Date.now()<limit)await delay(50)}
  }
  const disk=sha(fs.readFileSync(path.join(this.project,"mathdot_owned_scene.tscn")));
  const configUnchanged=sha(fs.readFileSync(path.join(this.project,"project.godot")))===sha(Buffer.from(this.cfg));
  const copiesUnchanged=this.copies.every(({src,dest,digest})=>sha(fs.readFileSync(src))===digest&&sha(fs.readFileSync(dest))===digest);
  const logBounded=fs.existsSync(this.log)&&fs.statSync(this.log).size<=MAX_LOG;
  const log=logBounded?fs.readFileSync(this.log,"utf8"):"";
  const clean=logBounded&&!/(^|\n)\s*(?:ERROR|SCRIPT ERROR|WARNING):/m.test(log);
  const diskMatches=this.savedSha?disk===this.savedSha:disk===this.initialSha;
  const ok=this.exitCode===0&&!this.childError&&!this.poisoned&&!this.uncertain&&configUnchanged&&copiesUnchanged&&clean&&diskMatches;
  console.error("OWNED_STDIO_FIXTURE_RESULT="+JSON.stringify({ok,exit:this.exitCode,clean,configUnchanged,copiesUnchanged,diskMatches,changedScene:disk!==this.initialSha,uncertain:this.uncertain,requests:this.sequence}));
  return ok;
 }
}
function send(v){if(v!==null)process.stdout.write(JSON.stringify(v)+"\n")}
async function main(){
 let fixture=null,ok=true;
 const deadline=setTimeout(()=>{process.stdin.destroy()},600000);deadline.unref();
 const stopInput=()=>process.stdin.destroy();
 process.once("SIGINT",stopInput);process.once("SIGTERM",stopInput);
 try{
  if(enabled){fixture=new Fixture;await fixture.start()}
  const handle=makeProtocol(enabled,req=>fixture.invoke(req));
  let pending=Buffer.alloc(0);
  for await(const chunk of process.stdin){
   pending=Buffer.concat([pending,Buffer.from(chunk)]);
   while(true){
    const nl=pending.indexOf(10);if(nl<0)break;
    let line=pending.subarray(0,nl);pending=pending.subarray(nl+1);
    if(line.length>MAX){send({jsonrpc:"2.0",id:null,error:{code:-32600,message:"Fixture message limit"}});throw Error("message limit")}
    if(line.length&&line.at(-1)===13)line=line.subarray(0,line.length-1);
    let msg;try{msg=JSON.parse(utf8(line))}catch{send({jsonrpc:"2.0",id:null,error:{code:-32700,message:"Parse error"}});continue}
    send(await handle(msg));
   }
   if(pending.length>MAX){send({jsonrpc:"2.0",id:null,error:{code:-32600,message:"Fixture message limit"}});throw Error("message limit")}
  }
  if(pending.length){send({jsonrpc:"2.0",id:null,error:{code:-32700,message:"Incomplete message"}});ok=false}
 }catch(e){ok=false;console.error("Owned fixture stopped:",String(e.message||e))}
 finally{clearTimeout(deadline);if(fixture){try{ok=(await fixture.stop())&&ok}catch{ok=false;console.error("Owned fixture shutdown verification failed")}}}
 process.exitCode=ok?0:1;
}
main();
