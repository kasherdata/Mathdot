"use strict";
const cp=require("node:child_process"),path=require("node:path"),rl=require("node:readline"),assert=require("node:assert/strict");
const engine=process.argv[2];if(!engine||!path.isAbsolute(engine))throw Error("trusted absolute engine path required");
function launch(){
 const p=cp.spawn(process.execPath,[path.join(__dirname,"host.cjs"),engine],{stdio:["pipe","pipe","pipe"]});
 let serial=0,stderr="",pending=new Map();p.stderr.on("data",b=>stderr+=b.toString());
 rl.createInterface({input:p.stdout}).on("line",line=>{let q=JSON.parse(line),cb=pending.get(q.id);if(!cb)throw Error("unexpected response");pending.delete(q.id);cb(q)});
 const ended=new Promise(resolve=>p.on("exit",code=>resolve({code,stderr})));
 function send(method,params){const id=++serial;return new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(Error("timeout: "+method)),30000);pending.set(id,q=>{clearTimeout(timer);resolve(q)});p.stdin.write(JSON.stringify({jsonrpc:"2.0",id,method,params})+"\n")})}
 function notify(method){p.stdin.write(JSON.stringify({jsonrpc:"2.0",method})+"\n")}
 function call(name,args={}){return send("tools/call",{name,arguments:args})}
 return {p,send,notify,call,ended,close:()=>p.stdin.end()};
}
function data(q){assert(!q.error,JSON.stringify(q));return JSON.parse(q.result.content[0].text)}
function rejected(q){return !!q.error||q.result?.isError===true}
let count=0,maxErr=0;
function check(a,msg){count++;assert(a,msg)}
function pose(s,t,revision){
 if(!s.ok||s.revision!==revision)return false;
 const angle=Math.PI*t/2,ideal=[Math.cos(angle),t+Math.sin(angle),0],quat=[0,0,Math.sin(angle/2),Math.cos(angle/2)];
 const err=Math.max(Math.abs(s.time-t),...s.root_local_position.map((x,i)=>Math.abs(x-[0,t,0][i])),...s.tip_local_position.map((x,i)=>Math.abs(x-[1,0,0][i])),...s.tip_global.map((x,i)=>Math.abs(x-ideal[i])),Math.abs(1-Math.abs(s.root_local_rotation.reduce((sum,x,i)=>sum+x*quat[i],0))));
 maxErr=Math.max(maxErr,err);return err<2e-5;
}
const A=launch(),B=launch();
(async()=>{try{
 for(let c of [A,B]){const q=await c.send("initialize",{protocolVersion:"2025-11-25",capabilities:{},clientInfo:{name:"fixture-test",version:"1"}});check(q.result?.protocolVersion==="2025-11-25","initialize");c.notify("notifications/initialized");const list=await c.send("tools/list",{});check(list.result.tools.length===3,"fixed tool list")}
 let a=data(await A.call("read_fixture_animation")),b=data(await B.call("read_fixture_animation"));
 let ta=a.session,tb=b.session;check(ta!==tb,"independent native tokens");check(pose(a,0,0)&&pose(b,0,0),"initial poses");
 const seek=(c,session,revision,seconds)=>c.call("seek_fixture_animation",{session,revision,seconds});
 const step=(c,session,revision,seconds)=>c.call("step_fixture_animation",{session,revision,seconds});
 a=data(await seek(A,ta,0,.25));check(pose(a,.25,1),"seek A");
 check(pose(data(await B.call("read_fixture_animation")),0,0),"B unchanged");
 check(rejected(await seek(A,tb,1,.5)),"wrong session");
 check(rejected(await seek(A,ta,0,.5)),"stale revision");
 check(rejected(await step(A,ta,1,.5)),"step limit");
 check(rejected(await seek(A,ta,1,-1)),"negative seek");
 check(rejected(await A.call("seek_fixture_animation",{session:ta,revision:1,seconds:.5,path:"invalid"})),"extra fields");
 check(rejected(await A.call("unknown",{})),"unknown tool");
 check(pose(data(await A.call("read_fixture_animation")),.25,1),"invalid requests preserved");
 a=data(await step(A,ta,1,.25));check(pose(a,.5,2),"actual manual advance");
 b=data(await seek(B,tb,0,.875));check(pose(b,.875,1),"seek B");
 check(pose(data(await A.call("read_fixture_animation")),.5,2),"A retained");
 check(rejected(await step(B,tb,1,.25)),"overflow refused in native");
 check(pose(data(await B.call("read_fixture_animation")),.875,1),"overflow leaves B");
 a=data(await seek(A,ta,2,1));check(pose(a,1,3),"endpoint seek");
 a=data(await seek(A,ta,3,.125));check(pose(a,.125,4),"backwards seek");
 for(let i=4;i<32;i++){a=data(await seek(A,ta,i,.125));check(pose(a,.125,i+1),"bounded seek")}
 check(rejected(await seek(A,ta,32,.125)),"native action cap");
 check(pose(data(await A.call("read_fixture_animation")),.125,32),"read after action cap");
 A.close();const ea=await A.ended;check(ea.code===0&&ea.stderr.includes("ANIMATION_MCP_NATIVE_CLOSE_OK"),"A clean shutdown");
 check(pose(data(await B.call("read_fixture_animation")),.875,1),"B survives A closure");
 B.close();const eb=await B.ended;check(eb.code===0&&eb.stderr.includes("ANIMATION_MCP_NATIVE_CLOSE_OK"),"B clean shutdown");
 console.log("ANIMATION_MCP_CHECKS="+count+" PASS MAX_POSE_ERROR="+maxErr);
}catch(e){console.error(e);A.p.kill();B.p.kill();process.exitCode=1;}})();
