"use strict";
const cp=require("node:child_process"),path=require("node:path"),readline=require("node:readline"),assert=require("node:assert/strict");
const engine=process.argv[2];if(!engine||!path.isAbsolute(engine))throw Error("Pass the absolute native Mathdot editor path");
const PREFIX="io.modelcontextprotocol/",V="2026-07-28",OLD="2025-11-25";
let checks=0;function check(x,label){assert.ok(x,"check "+(++checks)+": "+label);}
function client(modern){
 const child=cp.spawn(process.execPath,[path.join(__dirname,"mathdot_playtest_adapter.cjs"),engine],{stdio:["pipe","pipe","inherit"]});let id=0,pending=new Map();
 readline.createInterface({input:child.stdout}).on("line",line=>{let r=JSON.parse(line),p=pending.get(r.id);if(p){pending.delete(r.id);clearTimeout(p.timer);p.resolve(r);}});
 child.on("exit",()=>{for(let p of pending.values()){clearTimeout(p.timer);p.reject(Error("adapter exited"));}pending.clear();});
 function req(method,params={}){let n=++id;if(modern)params={_meta:{[PREFIX+"protocolVersion"]:V,[PREFIX+"clientCapabilities"]:{}},...params};return new Promise((resolve,reject)=>{let timer=setTimeout(()=>{pending.delete(n);reject(Error("RPC timeout"));},120000);pending.set(n,{resolve,reject,timer});child.stdin.write(JSON.stringify({jsonrpc:"2.0",id:n,method,params})+"\n");});}
 function note(method){child.stdin.write(JSON.stringify({jsonrpc:"2.0",method})+"\n");}
 async function call(name,args={}){let r=await req("tools/call",{name,arguments:args});if(r.error||r.result.isError)return {rejected:true};return JSON.parse(r.result.content[0].text);}
 return {child,req,note,call};
}
const a=client(false),b=client(true),steps=[{action:"right",ticks:30},{action:"left",ticks:5},{action:"idle",ticks:4}];
async function main(){
 check((await a.req("initialize",{protocolVersion:OLD,capabilities:{},clientInfo:{name:"test",version:"0"}})).result.protocolVersion===OLD,"legacy initialized");a.note("notifications/initialized");
 check((await b.req("server/discover")).result.supportedVersions.includes(V),"modern discovery");
 check((await a.req("tools/list")).result.tools.length===8,"only eight fixture-specific tools");
 check((await a.req("tools/call",{name:"shell",arguments:{command:"anything"}})).error.code===-32602,"generic tool refused");
 let s=await a.call("get_fixture_state"),other=await b.call("get_fixture_state");
 check(s.available&&s.pickup_x===50&&s.revision===other.revision,"separate equal initial fixture revisions");
 let red=await a.call("run_fixture_plan",{revision:s.revision,steps,assert_pickup:true});
 check(!red.passed&&red.failures[0]==="pickup_reachable_once"&&red.observations.length===3,"actual baseline fails intended objective only");
 check(red.observations[0].x>31&&red.observations[0].x<35&&red.observations[0].wall_contacts>0,"native collision");
 let bad=await a.call("run_fixture_plan",{revision:s.revision,steps:[{action:"execute",ticks:1}],assert_pickup:false});
 check(bad.rejected,"unknown action rejected");
 check((await a.call("edit_fixture_pickup",{revision:"0".repeat(64),expected_x:50,new_x:20})).rejected,"stale edit refused");
 let edited=await a.call("edit_fixture_pickup",{revision:s.revision,expected_x:50,new_x:20});
 check(edited.committed&&edited.saved&&edited.previous_revision===s.revision&&edited.revision!==s.revision&&edited.pickup_x===20,"native explicit disposable fixture edit saved");
 check((await a.call("run_fixture_plan",{revision:s.revision,steps,assert_pickup:true})).rejected,"stale replay refused");
 let green=await a.call("run_fixture_plan",{revision:edited.revision,steps,assert_pickup:true});
 check(green.passed&&green.failures.length===0&&green.session!==red.session&&green.observations.every(o=>o.score===1&&o.coin_x===20),"actual edited objective passes fresh run");
 check(green.observations.every((o,i)=>o.x===red.observations[i].x&&o.y===red.observations[i].y&&o.tick===red.observations[i].tick&&o.wall_contacts===red.observations[i].wall_contacts),"exact same physical replay otherwise");
 let visualReply=await a.req("tools/call",{name:"run_fixture_plan",arguments:{revision:edited.revision,steps,assert_pickup:true,visual:true}});
 check(!visualReply.error&&!visualReply.result.isError&&visualReply.result.content.length===1,"headless visual refusal emits no image");
 let visual=JSON.parse(visualReply.result.content[0].text);
 check(visual.passed&&visual.capture==="unavailable_headless"&&visual.gpu_ms===null&&visual.renderer_cpu_ms===null,"explicit headless visual unavailability with actual numeric play result");
 check(visual.observations.every((o,i)=>o.x===green.observations[i].x&&o.y===green.observations[i].y&&o.score===green.observations[i].score)&&visual.session!==green.session,"viewport headless semantic replay agrees");
 let alternate=await a.call("run_fixture_plan",{revision:edited.revision,steps:[{action:"right",ticks:4},{action:"idle",ticks:8}],assert_pickup:false});
 check(alternate.passed&&alternate.observations.length===2&&alternate.observations[0].tick===4&&alternate.observations[1].tick===12,"different client-authored typed plan executes");
 let stillOther=await b.call("get_fixture_state");
 check(stillOther.pickup_x===50&&stillOther.revision===s.revision,"separate adapter fixture untouched");
 let otherRed=await b.call("run_fixture_plan",{revision:stillOther.revision,steps,assert_pickup:true});
 check(!otherRed.passed&&otherRed.observations.every(o=>o.coin_x===50)&&otherRed.session!==red.session,"second actual independent fixture still baseline");
 console.log("MCP_DISPOSABLE_PLAYTEST_CHECKS="+checks+" PASS");
}
main().catch(e=>{console.error(e.message);process.exitCode=1;}).finally(()=>{a.child.stdin.end();b.child.stdin.end();});
