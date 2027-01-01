"use strict";
// Trusted operator launches only fixed synthetic workers and the explicitly selected matching editor.
// No request-supplied path or executable; no user project or real conversation.
const fs=require("node:fs"),os=require("node:os"),path=require("node:path"),assert=require("node:assert/strict");
const crypto=require("node:crypto"),{spawn,spawnSync}=require("node:child_process"),{TextDecoder}=require("node:util");
const {createRoom}=require("../room.cjs"),{createMcp}=require("./mcp.cjs");
assert.equal(process.argv.length,3,"pass absolute trusted editor console executable");
const editor=process.argv[2];assert.ok(path.isAbsolute(editor)&&fs.statSync(editor).isFile());
const cfg={enabled:true,project:"synthetic",session:"native-view",members:["art","logic"],resources:[]};
const root=fs.mkdtempSync(path.join(os.tmpdir(),"mathdot-chat-editor-")),file=path.join(root,"room.jsonl");
let fd=fs.openSync(file,"wx",0o600),checks=0;
function ok(value,label){assert.ok(value,label);checks++}
function write(row){let bytes=Buffer.from(JSON.stringify(row)+"\n"),i=0;while(i<bytes.length){let n=fs.writeSync(fd,bytes,i,bytes.length-i);if(n<=0)throw Error("short append");i+=n}fs.fsyncSync(fd)}
function recover(){if(fs.statSync(file).size>65536)throw Error("fixture log cap");let raw=new TextDecoder("utf-8",{fatal:true}).decode(fs.readFileSync(file));if(!raw.endsWith("\n"))throw Error("torn log");let rows=raw.slice(0,-1).split("\n").map(JSON.parse);assert.deepEqual(rows.shift(),cfg);return rows}
function clients(room){
 return new Promise((resolve,reject)=>{
  let workers=[],records=[],barrier=[],closed=0,done=false;
  let timer=setTimeout(()=>fail(Error("MCP fixture timeout")),20000);
  function fail(e){if(done)return;done=true;clearTimeout(timer);for(const w of workers)if(w.p.exitCode===null)w.p.kill();reject(e)}
  function reply(w,result){if(result===null)return;let line=JSON.stringify(result)+"\n";if(Buffer.byteLength(line)>128*1024)throw Error("reply cap");w.p.stdin.write(line)}
  function receive(w,message){
   let result=w.handle(message);records.push({member:w.member,message,result});
   // Both first posts durably enter the serialized owner before either sees its ack.
   if(message.id==="rpc3"){if(barrier.some(x=>x.w===w))throw Error("duplicate fixture barrier");barrier.push({w,result});if(barrier.length===2)for(const b of barrier)reply(b.w,b.result)}
   else reply(w,result);
  }
  for(const member of cfg.members){
   let p=spawn(process.execPath,[path.join(__dirname,"mcp-worker.cjs"),member],{shell:false,windowsHide:true,stdio:["pipe","pipe","pipe"]});
   const w={p,member,handle:createMcp(room.connect(member),true),buffer:Buffer.alloc(0),err:""};workers.push(w);
   p.on("error",fail);p.stdin.on("error",fail);
   p.stderr.on("data",data=>{w.err+=data.toString("utf8");if(w.err.length>1024)fail(Error("worker error cap"))});
   p.stdout.on("data",data=>{if(done)return;try{w.buffer=Buffer.concat([w.buffer,data]);if(w.buffer.length>8192)throw Error("request cap");let i;while((i=w.buffer.indexOf(10))>=0){let b=w.buffer.subarray(0,i);w.buffer=w.buffer.subarray(i+1);if(!b.length)throw Error("empty frame");receive(w,JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(b)))}}catch(e){fail(e)}});
   p.on("close",(code,signal)=>{if(done)return;if(code!==0||signal||w.err||w.buffer.length)return fail(Error("MCP child failed: "+member+" "+w.err.slice(0,256)));if(++closed===2){done=true;clearTimeout(timer);resolve({records,barrier:barrier.length})}});
  }
 });
}
function hash(s){return crypto.createHash("sha256").update(s,"utf8").digest("hex")}
function editorView(mode,value){
 const dir=path.join(root,mode),addon=path.join(dir,"addons","owned_chat_view");fs.mkdirSync(addon,{recursive:true});
 for(const name of ["plugin.cfg","plugin.gd"])fs.copyFileSync(path.join(__dirname,"fixture",name),path.join(addon,name));
 fs.writeFileSync(path.join(dir,"main.tscn"),'[gd_scene format=3]\n[node name="ChatFixture" type="Node"]\n');
 const expected=hash(value),enabled=mode!=="disabled";
 const content=mode==="tamper"?value+"changed\n":value;
 if(enabled)fs.writeFileSync(path.join(dir,"owner_transcript.txt"),content,{flag:"wx",mode:0o600});
 let project='config_version=5\n[application]\nconfig/name="Mathdot Owned Chat Synthetic"\nrun/main_scene="res://main.tscn"\n[editor_plugins]\nenabled=PackedStringArray("res://addons/owned_chat_view/plugin.cfg")\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n[mathdot]\nchat_fixture/test=true\n';
 if(enabled)project+='chat_fixture/enabled=true\nchat_fixture/transcript_sha256="'+expected+'"\n';
 fs.writeFileSync(path.join(dir,"project.godot"),project);
 let env={...process.env};for(let key of ["APPDATA","LOCALAPPDATA","XDG_CONFIG_HOME","XDG_DATA_HOME","XDG_CACHE_HOME"]){let p=path.join(dir,"profile",key);fs.mkdirSync(p,{recursive:true});env[key]=p}
 let proc=spawnSync(editor,["--headless","--editor","--path",dir,"--audio-driver","Dummy"],{shell:false,windowsHide:true,env,encoding:"utf8",timeout:45000,maxBuffer:4*1024*1024});
 let log=(proc.stdout||"")+"\n"+(proc.stderr||"");fs.writeFileSync(path.join(dir,"native.log"),log,{flag:"wx",mode:0o600});
 if(proc.error)throw proc.error;
 assert.equal(proc.status,mode==="tamper"?1:0,"native "+mode+" exit; retained own log in "+dir);
 assert.ok(!/^(?:SCRIPT )?ERROR:/m.test(log),"native diagnostics in "+dir);
 let markers=log.split(/\r?\n/).filter(x=>x.startsWith("OWNED_CHAT_EDITOR_VIEW="));assert.equal(markers.length,1,"one native marker");
 let result=JSON.parse(markers[0].slice("OWNED_CHAT_EDITOR_VIEW=".length));
 ok(result.enabled===enabled,"correct flag");ok(result.panel===(mode==="owner"),"panel existence by mode");
 if(mode==="owner"){ok(result.failures.length===0&&result.text===value&&result.sha256===expected,"actual native control exact snapshot");ok(fs.readFileSync(path.join(dir,"owner_transcript.txt"),"utf8")===value,"view does not edit file")}
 else if(mode==="disabled")ok(result.failures.length===0&&result.text===""&&result.sha256==="","default disabled no read");
 else ok(result.failures.includes("verified exact owner snapshot")&&result.text==="","tampered file refused");
 return {mode,checks:result.checks,panel:result.panel,failures:result.failures};
}
async function run(){
 write(cfg);let room=createRoom(cfg,[],write),result=await clients(room);
 ok(result.barrier===2,"two real MCP pipes outstanding before ack");
 ok(result.records.filter(x=>x.message.method==="initialize"&&x.result?.result?.protocolVersion==="2025-06-18").length===2,"both MCP initialization");
 ok(result.records.filter(x=>x.message.method==="tools/list"&&x.result?.result?.tools?.length===3).length===2,"both catalogs");
 let calls=result.records.filter(x=>x.message.method==="tools/call").map(x=>({name:x.message.params.name,result:JSON.parse(x.result.result.content[0].text)}));
 ok(calls.filter(x=>x.name==="owned_chat_post"&&x.result.duplicate).length===2,"duplicate refusal without second append");
 ok(calls.filter(x=>x.name==="owned_chat_post"&&!x.result.ok).length===2,"identity spoof rejected");
 fs.closeSync(fd);fd=null;let rows=recover();
 ok(rows.length===2&&rows[0].seq===1&&rows[1].seq===2&&new Set(rows.map(r=>r.member)).size===2,"durable messages from separate clients");
 let replay=createRoom(cfg,rows),value=replay.transcript();
 ok(value===room.transcript(),"reconstructed owner transcript exact");
 const native=["owner","disabled","tamper"].map(m=>editorView(m,value));
 console.log(JSON.stringify({ok:true,checks,native,committed:rows.length,clientProcesses:2,ownerTranscript:value,scope:"local synthetic MCP pipes plus native read-only editor snapshot"}));
}
run().catch(e=>{if(fd!==null){try{fs.closeSync(fd)}catch{}}console.error(e.message);process.exitCode=1});
