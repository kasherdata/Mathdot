"use strict";
// Own new synthetic directory; fixed local workers only. No caller path/command input.
const assert=require("node:assert/strict"),fs=require("node:fs"),os=require("node:os"),path=require("node:path");
const {spawn}=require("node:child_process");
const {TextDecoder}=require("node:util");
const {createRoom}=require("./room.cjs"),{dispatcher}=require("./dispatcher.cjs");
assert.equal(process.argv.length,2);
const cfg={enabled:true,project:"synthetic",session:"multi",members:["art","logic","qa"],resources:["arena"]};
const dir=fs.mkdtempSync(path.join(os.tmpdir(),"mathdot-owned-pipes-")),file=path.join(dir,"room.jsonl");
let fd=fs.openSync(file,"wx",0o600),checks=0;
function ok(x,label){assert.ok(x,label);checks++}
function write(row){let bytes=Buffer.from(JSON.stringify(row)+"\n","utf8"),i=0;while(i<bytes.length){let n=fs.writeSync(fd,bytes,i,bytes.length-i);if(n<=0)throw Error("short append");i+=n}fs.fsyncSync(fd)}
function recover(){if(fs.statSync(file).size>4*1024*1024)throw Error("oversize");let raw=new TextDecoder("utf-8",{fatal:true}).decode(fs.readFileSync(file));if(!raw.endsWith("\n"))throw Error("torn record");let rows=raw.slice(0,-1).split("\n").map(JSON.parse);assert.deepEqual(rows.shift(),cfg);return rows}
write(cfg);
function wave(room,phase){
 return new Promise((resolve,reject)=>{
  let workers=[],done=0,finished=false,records=[],barriers=new Map();
  let timer=setTimeout(()=>fail(Error("fixture worker timeout")),20000);
  function fail(e){if(finished)return;finished=true;clearTimeout(timer);for(const w of workers)if(w.proc.exitCode===null)w.proc.kill();reject(e)}
  function reply(w,response){const line=JSON.stringify(response)+"\n";if(Buffer.byteLength(line)>128*1024)throw Error("response cap");w.proc.stdin.write(line)}
  function receive(w,request){
   let response=w.dispatch(request);records.push({member:w.member,request,response});
   if(phase==="initial"&&["rpc1","rpc2"].includes(request.id)){
    let list=barriers.get(request.id)||[];if(list.some(x=>x.w===w))throw Error("fixture barrier duplicate");list.push({w,response});barriers.set(request.id,list);
    if(list.length===cfg.members.length)for(let item of list)reply(item.w,item.response);
   }else reply(w,response);
  }
  for(const member of cfg.members){
   let proc=spawn(process.execPath,[path.join(__dirname,"fixture-worker.cjs"),member,phase],{shell:false,windowsHide:true,stdio:["pipe","pipe","pipe"]});
   let w={proc,member,dispatch:dispatcher(room.connect(member)),buffer:Buffer.alloc(0),errors:""};workers.push(w);
   proc.on("error",fail);proc.stdin.on("error",fail);
   proc.stderr.on("data",chunk=>{w.errors+=chunk.toString("utf8");if(w.errors.length>1024)fail(Error("worker error cap"))});
   proc.stdout.on("data",chunk=>{if(finished)return;try{
    w.buffer=Buffer.concat([w.buffer,chunk]);if(w.buffer.length>8192)throw Error("request byte cap");
    let i;while((i=w.buffer.indexOf(10))>=0){let line=w.buffer.subarray(0,i);w.buffer=w.buffer.subarray(i+1);if(!line.length)throw Error("empty request");receive(w,JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(line)))}
   }catch(e){fail(e)}});
   proc.on("close",(code,signal)=>{if(finished)return;if(code!==0||signal||w.errors||w.buffer.length)return fail(Error("fixture child failed: "+member+" "+w.errors.slice(0,256)));if(++done===cfg.members.length){finished=true;clearTimeout(timer);resolve({records,barriers:Object.fromEntries([...barriers].map(([k,v])=>[k,v.length]))})}});
  }
 });
}
async function run(){
 let room=createRoom(cfg,[],write);let a=await wave(room,"initial");
 ok(a.barriers.rpc1===3&&a.barriers.rpc2===3,"all three actual pipes outstanding before ack");
 ok(a.records.filter(r=>r.request.op==="claim"&&r.response.result.ok).length===1,"one CAS winner");
 ok(a.records.filter(r=>r.request.op==="post"&&r.response.result.duplicate).length===3,"all retries dedup");
 ok(a.records.filter(r=>r.response.result.reason==="schema").length===3,"all spoof attempts reject");
 let rows=recover();ok(rows.length===4&&rows.every((r,i)=>r.seq===i+1),"durable monotonic rows");
 ok(new Set(rows.slice(0,3).map(r=>r.member)).size===3&&rows.slice(0,3).every(r=>r.op.kind==="status"),"independent authors before claim");
 let winner=rows[3].member;ok(room.connect("art").state().resources.arena.owner===winner,"owner bound");
 fs.closeSync(fd);fd=fs.openSync(file,"a");room=createRoom(cfg,recover(),write);
 let b=await wave(room,"restart");rows=recover();
 ok(b.records.filter(r=>r.request.op==="post"&&r.response.result.duplicate).length===3,"durable retries");
 ok(b.records.filter(r=>r.request.op==="release"&&r.response.result.ok).length===1,"one release");
 ok(rows.length===5&&rows[4].member===winner&&rows[4].op.kind==="release","durable release by owner");
 ok(b.records.filter(r=>r.request.op==="claim"&&r.response.result.reason==="stale_or_unowned").length===3,"all stale claims rejected");
 let final=room.connect("qa").state();ok(final.seq===5&&final.resources.arena.owner===null&&final.resources.arena.revision===2,"final state");
 let transcript=room.transcript();fs.writeFileSync(path.join(dir,"transcript.txt"),transcript+"\n",{flag:"wx",mode:0o600});
 ok(transcript.split("\n").length===5,"owner transcript");
 let disabled=dispatcher(createRoom({...cfg,enabled:false}).connect("qa"));
 ok(disabled({id:"read",op:"read",args:{after:0,limit:1}}).result.reason==="disabled","disabled read");
 ok(disabled({id:"post",op:"post",args:{request:"m",kind:"text",text:"x"}}).result.reason==="disabled","disabled post");
 const isolated=createRoom({...cfg,session:"other"});ok(isolated.connect("qa").read().rows.length===0,"different room starts empty");
 assert.throws(()=>createRoom({...cfg,session:"other"},rows),/wrong room or sequence/);checks++;
 fs.closeSync(fd);fd=null;
 console.log(JSON.stringify({ok:true,checks,childProcesses:6,initialBarriers:a.barriers,committed:rows.length,ownerTranscript:transcript,scope:"single owner, six trusted fixture process runs; no actual MCP endpoint"}));
}
run().catch(e=>{if(fd!==null){try{fs.closeSync(fd)}catch{}}console.error(e.message);process.exitCode=1});
