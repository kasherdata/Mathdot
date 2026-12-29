"use strict";
// Fixed synthetic launcher, no request-supplied process/path, no remote service.
const fs=require("node:fs"),os=require("node:os"),path=require("node:path"),assert=require("node:assert/strict");
const crypto=require("node:crypto"),{spawn}=require("node:child_process"),{TextDecoder}=require("node:util"),readline=require("node:readline");
const {createRoom}=require("../room.cjs"),{createMcp}=require("../native-view/mcp.cjs");
assert.equal(process.argv.length,3,"pass absolute trusted editor console executable");
const editor=process.argv[2];assert.ok(path.isAbsolute(editor)&&fs.statSync(editor).isFile());
const root=fs.mkdtempSync(path.join(os.tmpdir(),"mathdot-chat-live-")),cfg={enabled:true,project:"synthetic",session:"native-live",members:["art","logic"],resources:[]};
const hash=s=>crypto.createHash("sha256").update(s,"utf8").digest("hex");
let checks=0;function ok(x,s){assert.ok(x,s);checks++}
function setup(mode){
 const dir=path.join(root,mode),addon=path.join(dir,"addons","owned_chat_live");fs.mkdirSync(addon,{recursive:true});
 fs.copyFileSync(path.join(__dirname,"plugin.gd"),path.join(addon,"plugin.gd"));
 fs.writeFileSync(path.join(addon,"plugin.cfg"),'[plugin]\nname="Owned Chat Live Fixture"\ndescription="Synthetic read-only owner view"\nauthor="Mathdot"\nversion="0.1"\nscript="plugin.gd"\n');
 fs.writeFileSync(path.join(dir,"main.tscn"),'[gd_scene format=3]\n[node name="Fixture" type="Node"]\n');
 fs.writeFileSync(path.join(dir,"project.godot"),'config_version=5\n[application]\nconfig/name="Mathdot Owned Chat Live Synthetic"\nrun/main_scene="res://main.tscn"\n[editor_plugins]\nenabled=PackedStringArray("res://addons/owned_chat_live/plugin.cfg")\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n[mathdot]\n'+(mode==="disabled"?"":"chat_live_fixture/enabled=true\n"));
 let env={...process.env};for(const k of ["APPDATA","LOCALAPPDATA","XDG_CONFIG_HOME","XDG_DATA_HOME","XDG_CACHE_HOME"]){env[k]=path.join(dir,"profile",k);fs.mkdirSync(env[k],{recursive:true})}
 return {dir,env};
}
function native(mode){
 const {dir,env}=setup(mode),p=spawn(editor,["--headless","--editor","--path",dir,"--audio-driver","Dummy"],{shell:false,windowsHide:true,env,stdio:["ignore","pipe","pipe"]});
 let log="",queue=[],waiter=null,exited=false,exitStatus;
 function consume(line){if(!line.startsWith("OWNED_CHAT_LIVE="))return;let data=JSON.parse(line.slice("OWNED_CHAT_LIVE=".length));if(waiter){let w=waiter;waiter=null;clearTimeout(w.timer);w.resolve(data)}else queue.push(data)}
 const out=readline.createInterface({input:p.stdout,crlfDelay:Infinity});out.on("line",consume);
 for(const s of [p.stdout,p.stderr])s.on("data",b=>{log+=b.toString("utf8");if(log.length>4*1024*1024)p.kill()});
 const closed=new Promise((resolve,reject)=>{p.on("error",reject);p.on("close",(code,signal)=>{exited=true;exitStatus={code,signal};fs.writeFileSync(path.join(dir,"native.log"),log);if(waiter){clearTimeout(waiter.timer);waiter.reject(Error("editor exited before marker: "+dir));waiter=null}resolve(exitStatus)})});closed.catch(()=>{});
 function next(){if(queue.length)return Promise.resolve(queue.shift());if(exited)return Promise.reject(Error("editor exited: "+dir));assert.equal(waiter,null);return new Promise((resolve,reject)=>{waiter={resolve,reject,timer:setTimeout(()=>{waiter=null;reject(Error("editor marker timeout: "+dir))},40000)}})}
 function publish(rev,text,overrides={}){
  assert.ok(Number.isInteger(rev)&&rev>=1&&rev<=4);const data=JSON.stringify({revision:rev,text,sha256:hash(text),...overrides});assert.ok(Buffer.byteLength(data)<=65536);
  const final=path.join(dir,"owner_snapshot_"+rev+".json"),temp=final+".tmp";assert.ok(!fs.existsSync(final));fs.writeFileSync(temp,data,{flag:"wx",mode:0o600});fs.renameSync(temp,final);
 }
 async function finish(expected){const result=await closed;ok(result.code===expected&&!result.signal,"native exit "+mode);ok(!/^(?:SCRIPT )?ERROR:/m.test(log),"native diagnostics "+mode);return result}
 return {dir,next,publish,finish,kill:()=>{if(!exited)p.kill()}};
}
function durable(file){const fd=fs.openSync(file,"wx",0o600);function write(row){let b=Buffer.from(JSON.stringify(row)+"\n"),off=0;while(off<b.length){let n=fs.writeSync(fd,b,off,b.length-off);if(n<=0)throw Error("short append");off+=n}fs.fsyncSync(fd)}write(cfg);return {write,close:()=>fs.closeSync(fd)}}
function worker(member,room,onMessage,onFailure){
 const p=spawn(process.execPath,[path.join(__dirname,"worker.cjs"),member],{shell:false,windowsHide:true,stdio:["pipe","pipe","pipe"]});
 let buffer=Buffer.alloc(0),err="",closed=false;const handle=createMcp(room.connect(member),true);
 function reply(result){if(result===null)return;const line=JSON.stringify(result)+"\n";assert.ok(Buffer.byteLength(line)<=128*1024);p.stdin.write(line)}
 p.on("error",onFailure);p.stdin.on("error",onFailure);
 p.stderr.on("data",b=>{err+=b.toString("utf8");if(err.length>1024)onFailure(Error("worker error cap"))});
 p.stdout.on("data",b=>{try{buffer=Buffer.concat([buffer,b]);if(buffer.length>8192)throw Error("request cap");let i;while((i=buffer.indexOf(10))>=0){let raw=buffer.subarray(0,i);buffer=buffer.subarray(i+1);if(!raw.length)throw Error("empty request");onMessage({member,handle,reply},JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(raw)))}}catch(e){onFailure(e)}});
 const done=new Promise((resolve,reject)=>{p.on("close",(code,signal)=>{closed=true;if(code!==0||signal||err||buffer.length)reject(Error("child failed "+member+" "+err.slice(0,256)));else resolve()})});done.catch(onFailure);
 return {done,kill:()=>{if(!closed)p.kill()}};
}
async function live(){
 const view=native("live"),file=path.join(root,"room.jsonl"),d=durable(file),room=createRoom(cfg,[],d.write);let children=[],snapshots=[],halt=false;
 try{
  const ready=await view.next();ok(ready.state==="ready"&&ready.panel&&!ready.editable&&ready.revision===0&&ready.text==="","same native panel ready before posts");
  await new Promise((resolve,reject)=>{
   let first=[],logicAck=null,tail=Promise.resolve(),posts=0;
   const timer=setTimeout(()=>fail(Error("live fixture timeout")),60000);
   function fail(e){if(halt)return;halt=true;clearTimeout(timer);for(const w of children)w.kill();reject(e)}
   function enqueue(fn){tail=tail.then(fn).catch(fail)}
   async function apply(w,m){
    const result=w.handle(m),value=JSON.parse(result.result.content[0].text);ok(value.ok&&!value.duplicate,"new post accepted");posts++;ok(value.seq===posts,"monotonic durable sequence");
    const text=room.transcript();view.publish(posts,text);
    const mark=await view.next();ok(mark.state==="applied"&&mark.panel&&!mark.editable&&mark.revision===posts&&mark.text===text&&mark.sha256===hash(text),"same native control exact revision "+posts);
    snapshots.push({revision:posts,sha256:mark.sha256});return result;
   }
   function receive(w,m){
    if(m.method==="tools/call"&&m.params.name==="owned_chat_post"&&m.params.arguments.request==="m1"){
     if(first.some(x=>x.w.member===w.member))return fail(Error("duplicate first barrier"));first.push({w,m});
     if(first.length===2){enqueue(async()=>{const a=first.find(x=>x.w.member==="art"),l=first.find(x=>x.w.member==="logic");const ar=await apply(a.w,a.m),lr=await apply(l.w,l.m);logicAck=()=>l.w.reply(lr);a.w.reply(ar)});}
     return;
    }
    if(m.method==="tools/call"&&m.params.name==="owned_chat_post"&&m.params.arguments.request==="m2"){
     enqueue(async()=>{let r;if(!snapshots.some(x=>x.member===w.member&&x.second)){r=await apply(w,m);snapshots[snapshots.length-1].member=w.member;snapshots[snapshots.length-1].second=true;if(w.member==="art"){ok(typeof logicAck==="function","second phase strictly ordered");logicAck();logicAck=null}}else{r=w.handle(m);ok(JSON.parse(r.result.content[0].text).duplicate,"retry no revision")}w.reply(r)});return;
    }
    enqueue(()=>w.reply(w.handle(m)));
   }
   for(const member of cfg.members)children.push(worker(member,room,receive,fail));
   Promise.all(children.map(w=>w.done)).then(()=>tail).then(()=>{if(!halt){clearTimeout(timer);ok(first.length===2&&posts===4,"two concurrent first requests and two ordered followups");resolve()}},fail);
  });
  await view.finish(0);
  d.close();const rows=new TextDecoder("utf-8",{fatal:true}).decode(fs.readFileSync(file)).trimEnd().split("\n").map(JSON.parse);
  ok(JSON.stringify(rows.shift())===JSON.stringify(cfg),"scope replay");ok(rows.length===4&&rows.map(r=>r.member).join(",")==="art,logic,art,logic","four exact retained rows");
  ok(createRoom(cfg,rows).transcript()===room.transcript(),"durable replay equals native final transcript");ok(fs.readdirSync(view.dir).filter(n=>/^owner_snapshot_\d+\.json$/.test(n)).length===4,"fixed retention cap, no unbounded refresh");
  return snapshots;
 }finally{try{d.close()}catch{}for(const w of children)w.kill();view.kill()}
}
async function rejection(mode){
 const v=native(mode);try{const m=await v.next();if(mode==="disabled"){ok(m.state==="disabled"&&!m.panel&&m.revision===0,"no disabled view");await v.finish(0);return}
  ok(m.state==="ready","tamper fixture ready");v.publish(1,"1 [art/status] synthetic");let first=await v.next();ok(first.state==="applied"&&first.revision===1,"valid initial revision");
  v.publish(2,"1 [art/status] synthetic\n2 [logic/status] altered",{sha256:"0".repeat(64)});
  let bad=await v.next();ok(bad.state==="refused"&&bad.revision===1&&bad.text===""&&bad.reason==="revision_or_digest","bad next digest clears view without advancing");await v.finish(1);
 }finally{v.kill()}
}
(async()=>{const snapshots=await live();await rejection("disabled");await rejection("tamper");console.log(JSON.stringify({ok:true,checks,snapshots,clientProcesses:2,scope:"fixed local synthetic live native owner view; no network"}))})().catch(e=>{console.error(e.message);process.exitCode=1});
