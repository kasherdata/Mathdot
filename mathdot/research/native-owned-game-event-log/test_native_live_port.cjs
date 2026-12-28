"use strict";
const fs=require("node:fs"),path=require("node:path"),os=require("node:os"),cp=require("node:child_process"),assert=require("node:assert/strict"),crypto=require("node:crypto");
const engine=process.argv[2];if(!engine||!path.isAbsolute(engine))throw Error("absolute native engine path required");
const root=fs.mkdtempSync(path.join(os.tmpdir(),"mathdot-live-port-")),project=path.join(root,"project");
fs.cpSync(path.join(__dirname,"fixture"),project,{recursive:true,filter:p=>!p.split(path.sep).includes(".godot")});
const dir=path.join(project,".godot");fs.mkdirSync(dir);for(let x of ["config","data","cache"])fs.mkdirSync(path.join(root,x));
const env={...process.env,XDG_CONFIG_HOME:path.join(root,"config"),XDG_DATA_HOME:path.join(root,"data"),XDG_CACHE_HOME:path.join(root,"cache")};
if(process.platform==="win32"){env.APPDATA=env.XDG_CONFIG_HOME;env.LOCALAPPDATA=env.XDG_DATA_HOME;}
const out=fs.openSync(path.join(root,"game.log"),"w"),child=cp.spawn(engine,["--headless","--max-fps","60","--path",project,"--","--fixture-live-test"],{env,stdio:["ignore",out,out]});
const exited=new Promise(resolve=>child.on("exit",(code,signal)=>resolve({code,signal})));let checks=0;
const check=(x,m)=>assert.ok(x,"check "+(++checks)+": "+m),sleep=ms=>new Promise(r=>setTimeout(r,ms));
function read(){try{let s=JSON.parse(fs.readFileSync(path.join(dir,"mathdot_live_state.json"),"utf8"));if(s.schema!==1||typeof s.state_canonical!=="string"||Buffer.byteLength(s.state_canonical)>512)return null;
let v=JSON.parse(s.state_canonical),o=s.observation;if(JSON.stringify(v)!==JSON.stringify([s.tick,o.x,o.y,o.score,o.wall_contacts,o.coin_x,o.wall_x])||crypto.createHash("sha256").update(s.state_canonical).digest("hex")!==s.state_hash)return null;return s}catch{return null}}
async function waitFor(fn,ms=10000){let end=Date.now()+ms;while(Date.now()<end){let x=read();if(x&&fn(x))return x;await sleep(25);}throw Error("live state timeout")}
function send(msg){let tmp=path.join(dir,"mathdot_live_command.tmp"),dst=path.join(dir,"mathdot_live_command.json");fs.writeFileSync(tmp,JSON.stringify(msg));fs.renameSync(tmp,dst);}
async function main(){
 let start=await waitFor(s=>s.status==="ready"&&s.completed_seq===0,20000);
 check(/^[a-f0-9]{32}$/.test(start.session)&&start.tick===0&&start.observation.x===0,"fresh session");
 check(!Object.hasOwn(start,"semantic_events"),"default raw state schema unchanged");
 await sleep(600);let idle=read();check(idle.tick===0&&idle.state_hash===start.state_hash,"no uncontrolled motion while awaiting action");
 send({schema:1,session:start.session,seq:2,verb:"step",action:"right",ticks:30});let stale=await waitFor(s=>s.rejection_count===1);
 check(stale.last_rejection==="unexpected_sequence"&&stale.tick===0,"future sequence refused");
 let cmd={schema:1,session:start.session,seq:1,verb:"step",action:"right",ticks:30};send(cmd);
 let first=await waitFor(s=>s.status==="ready"&&s.completed_seq===1);check(first.tick===30&&first.observation.wall_contacts>0&&first.observation.x>31&&first.observation.x<35,"actual fixed physics segment and collision");
 send(cmd);await sleep(500);let dup=read();check(dup.tick===30&&dup.state_hash===first.state_hash,"duplicate mailbox no replay");
 send({...cmd,action:"left"});let stale2=await waitFor(s=>s.rejection_count===2);check(stale2.last_rejection==="unexpected_sequence"&&stale2.tick===30,"changed duplicate refused");
 send({schema:1,session:start.session,seq:2,verb:"step",action:"left",ticks:5});let second=await waitFor(s=>s.status==="ready"&&s.completed_seq===2);check(second.tick===35&&Math.abs(first.observation.x-second.observation.x-10)<.15,"second action advances exactly five physics ticks");
 send({schema:1,session:start.session,seq:3,verb:"step",action:"idle",ticks:4});let third=await waitFor(s=>s.status==="ready"&&s.completed_seq===3);check(third.tick===39&&Math.abs(third.observation.x-second.observation.x)<.001,"idle action physical ticks but no motion");
 send({schema:1,session:start.session,seq:4,verb:"stop"});let stopped=await waitFor(s=>s.status==="stopped"&&s.completed_seq===4);
 check(stopped.tick===39&&stopped.state_hash===third.state_hash,"stop own session, no extra physics steps");let result=await exited;check(result.code===0,"native game exits only own session");
 console.log("NATIVE_LIVE_PORT_CHECKS="+checks+" PASS; logs="+root);
}
main().catch(e=>{console.error(e.message);console.error("Fixture logs: "+root);child.kill();process.exitCode=1;}).finally(()=>fs.closeSync(out));
