"use strict";
const cp=require("node:child_process"),path=require("node:path"),readline=require("node:readline"),assert=require("node:assert/strict");
const engine=process.argv[2];if(!engine||!path.isAbsolute(engine))throw Error("Pass absolute native Mathdot editor path");
const PREFIX="io.modelcontextprotocol/",V="2026-07-28",OLD="2025-11-25";
let checks=0;const check=(x,label)=>assert.ok(x,"check "+(++checks)+": "+label);
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function client(modern){
 const child=cp.spawn(process.execPath,[path.join(__dirname,"mathdot_playtest_adapter.cjs"),engine],{stdio:["pipe","pipe","inherit"]});let id=0,pending=new Map();
 readline.createInterface({input:child.stdout}).on("line",line=>{let r=JSON.parse(line),p=pending.get(r.id);if(p){pending.delete(r.id);clearTimeout(p.timer);p.resolve(r);}});
 child.on("exit",()=>{for(let p of pending.values()){clearTimeout(p.timer);p.reject(Error("adapter exited"));}pending.clear();});
 function req(method,params={}){let n=++id;if(modern)params={_meta:{[PREFIX+"protocolVersion"]:V,[PREFIX+"clientCapabilities"]:{}},...params};return new Promise((resolve,reject)=>{let timer=setTimeout(()=>{pending.delete(n);reject(Error("RPC timeout"));},120000);pending.set(n,{resolve,reject,timer});child.stdin.write(JSON.stringify({jsonrpc:"2.0",id:n,method,params})+"\n");});}
 function note(method){child.stdin.write(JSON.stringify({jsonrpc:"2.0",method})+"\n");}
 async function call(name,args={}){let r=await req("tools/call",{name,arguments:args});if(r.error||r.result.isError)return {rejected:true};return JSON.parse(r.result.content[0].text);}
 return {child,req,note,call};
}
const a=client(false),b=client(true);
async function main(){
 check((await a.req("initialize",{protocolVersion:OLD,capabilities:{},clientInfo:{name:"test",version:"0"}})).result.protocolVersion===OLD,"legacy");a.note("notifications/initialized");
 check((await b.req("server/discover")).result.supportedVersions.includes(V),"modern");
 check((await a.req("tools/list")).result.tools.length===8,"eight fixture-specific tools");
 const ra=await a.call("get_fixture_state"),rb=await b.call("get_fixture_state");
 check(ra.revision===rb.revision&&ra.pickup_x===50&&rb.pickup_x===50,"equal initial independently copied fixture revisions");
 let [sa,sb]=await Promise.all([a.call("start_fixture_live",{revision:ra.revision,visual:true}),b.call("start_fixture_live",{revision:rb.revision})]);
 check(!sa.rejected&&!sb.rejected&&sa.session!==sb.session&&sa.tick===0&&sb.tick===0,"two actual game sessions with distinct identities");
 await sleep(650);
 let [ia,ib]=await Promise.all([a.call("get_fixture_live_state"),b.call("get_fixture_live_state")]);
 check(ia.tick===0&&ib.tick===0&&ia.state_hash===sa.state_hash&&ib.state_hash===sb.state_hash,"idle physics gate both stable");
 let stale=await a.call("step_fixture_live",{revision:ra.revision,session:sa.session,seq:2,action:"right",ticks:30});
 check(stale.rejected,"out-of-order action rejected");
 let a1=await a.call("step_fixture_live",{revision:ra.revision,session:sa.session,seq:1,action:"right",ticks:30});
 check(a1.tick===30&&a1.observation.wall_contacts>0&&a1.observation.score===0&&a1.observation.x>31&&a1.observation.x<35,"actual native right movement collision");
 ib=await b.call("get_fixture_live_state");check(ib.tick===0&&ib.state_hash===sb.state_hash,"independent B did not move");
 check((await a.call("step_fixture_live",{revision:ra.revision,session:sa.session,seq:1,action:"right",ticks:30})).rejected,"same sequence refused");
 let a2=await a.call("step_fixture_live",{revision:ra.revision,session:sa.session,seq:2,action:"left",ticks:5});
 let a3=await a.call("step_fixture_live",{revision:ra.revision,session:sa.session,seq:3,action:"idle",ticks:4});
 check(a2.tick===35&&a3.tick===39&&Math.abs(a1.observation.x-a2.observation.x-10)<.15&&a2.observation.x===a3.observation.x,"direction and idle actual fixed steps");
 check((await a.call("edit_fixture_pickup",{revision:ra.revision,expected_x:50,new_x:20})).rejected,"cannot edit running mutable game fixture");
 let captured=await a.req("tools/call",{name:"capture_fixture_live",arguments:{revision:ra.revision,session:sa.session,seq:4}});
 let cap=JSON.parse(captured.result.content[0].text);
 check(!captured.result.isError&&captured.result.content.length===1&&cap.last_capture.status==="unavailable_headless"&&cap.tick===39&&cap.state_hash===a3.state_hash,"dummy visual capture explicitly refuses pixels and preserves the exact state");
 let aStop=await a.call("stop_fixture_live",{session:sa.session,seq:5});
 check(aStop.exited&&aStop.status==="stopped"&&aStop.tick===39&&aStop.actions.length===3&&aStop.state_hash===a3.state_hash,"typed own-stop verified and records retained");
 let [edit,b1]=await Promise.all([a.call("edit_fixture_pickup",{revision:ra.revision,expected_x:50,new_x:20}),b.call("step_fixture_live",{revision:rb.revision,session:sb.session,seq:1,action:"right",ticks:30})]);
 check(edit.committed&&edit.saved&&edit.revision!==ra.revision&&edit.pickup_x===20,"actual isolated native edit and revision change");
 check(b1.tick===30&&b1.observation.coin_x===50&&b1.observation.score===0&&b1.session===sb.session,"other process advanced unchanged while editing");
 check((await a.call("start_fixture_live",{revision:ra.revision})).rejected,"old revision cannot start");
 let next=await a.call("start_fixture_live",{revision:edit.revision});
 check(next.session!==sa.session&&next.observation.coin_x===20&&next.tick===0,"fresh edited game session");
 let g1=await a.call("step_fixture_live",{revision:edit.revision,session:next.session,seq:1,action:"right",ticks:30});
 let g2=await a.call("step_fixture_live",{revision:edit.revision,session:next.session,seq:2,action:"left",ticks:5});
 let g3=await a.call("step_fixture_live",{revision:edit.revision,session:next.session,seq:3,action:"idle",ticks:4});
 check(g1.observation.score===1&&g2.observation.score===1&&g3.observation.score===1,"new pickup reachable in live physics");
 check([g1,g2,g3].every((g,i)=>g.tick===[a1,a2,a3][i].tick&&g.observation.x===[a1,a2,a3][i].observation.x&&g.observation.wall_contacts===[a1,a2,a3][i].observation.wall_contacts),"same real physics otherwise");
 let [gs,bs]=await Promise.all([a.call("stop_fixture_live",{session:next.session,seq:4}),b.call("stop_fixture_live",{session:sb.session,seq:2})]);
 check(gs.exited&&bs.exited&&bs.tick===30&&gs.tick===39,"both own processes exited independently");
 console.log("MCP_LIVE_PLAYTEST_CHECKS="+checks+" PASS");
}
main().catch(e=>{console.error(e.message);process.exitCode=1;}).finally(()=>{a.child.stdin.end();b.child.stdin.end();});
