"use strict";
const cp=require("node:child_process"),path=require("node:path"),readline=require("node:readline"),assert=require("node:assert/strict");
const engine=process.argv[2];if(!engine||!path.isAbsolute(engine))throw Error("Pass absolute native Mathdot editor path");
const PREFIX="io.modelcontextprotocol/",V="2026-07-28",OLD="2025-11-25";
let checks=0;const check=(x,label)=>assert.ok(x,"check "+(++checks)+": "+label);
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function client(modern,enabled){
 const child=cp.spawn(process.execPath,[path.join(__dirname,"mathdot_playtest_adapter.cjs"),engine,...(enabled?["--allow-semantic-events"]:[])],{stdio:["pipe","pipe","inherit"]});let id=0,pending=new Map();
 readline.createInterface({input:child.stdout}).on("line",line=>{let r=JSON.parse(line),p=pending.get(r.id);if(p){pending.delete(r.id);clearTimeout(p.timer);p.resolve(r);}});
 child.on("exit",()=>{for(let p of pending.values()){clearTimeout(p.timer);p.reject(Error("adapter exited"));}pending.clear();});
 function req(method,params={}){let n=++id;if(modern)params={_meta:{[PREFIX+"protocolVersion"]:V,[PREFIX+"clientCapabilities"]:{}},...params};return new Promise((resolve,reject)=>{let timer=setTimeout(()=>{pending.delete(n);reject(Error("RPC timeout"));},120000);pending.set(n,{resolve,reject,timer});child.stdin.write(JSON.stringify({jsonrpc:"2.0",id:n,method,params})+"\n");});}
 function note(method){child.stdin.write(JSON.stringify({jsonrpc:"2.0",method})+"\n");}
 async function call(name,args={}){let r=await req("tools/call",{name,arguments:args});if(r.error||r.result.isError)return {rejected:true};return JSON.parse(r.result.content[0].text);}
 return {child,req,note,call};
}

const a=client(false,true),b=client(true,true),c=client(true,false);
function events(client,revision,session,after_event_id=0){return client.call("get_fixture_events",{revision,session,after_event_id});}
function checkpoint(x,name){return x.checkpoints.find(z=>z.name===name)?.status;}
async function main(){
 check((await a.req("initialize",{protocolVersion:OLD,capabilities:{},clientInfo:{name:"events",version:"1"}})).result.protocolVersion===OLD,"legacy");a.note("notifications/initialized");
 check((await b.req("server/discover")).result.supportedVersions.includes(V),"modern");
 check((await a.req("tools/list")).result.tools.length===9&&(await b.req("tools/list")).result.tools.length===9&&(await c.req("tools/list")).result.tools.length===8,"trusted opt-in tool only");
 check((await c.call("get_fixture_events",{revision:"0".repeat(64),session:"0".repeat(32),after_event_id:0})).rejected,"default query refused");
 let ra=await a.call("get_fixture_state"),rb=await b.call("get_fixture_state");
 check(ra.revision===rb.revision&&ra.pickup_x===50&&rb.pickup_x===50,"independent copies same initial revision");
 let [sa,sb]=await Promise.all([a.call("start_fixture_live",{revision:ra.revision}),b.call("start_fixture_live",{revision:rb.revision})]);
 check(!sa.rejected&&!sb.rejected&&sa.session!==sb.session&&sa.tick===0&&sb.tick===0,"actual distinct session IDs");
 check(!Object.hasOwn(sa,"semantic_events")&&!Object.hasOwn(sb,"semantic_events"),"existing live response schema unchanged");
 let ea=await events(a,ra.revision,sa.session),eb=await events(b,rb.revision,sb.session);
 check(ea.events.length===1&&eb.events.length===1&&ea.events[0].kind==="session_started"&&ea.events[0].tick===0&&ea.completed_seq===0&&checkpoint(ea,"pickup_collected_once")==="pending","initial authored event and checkpoints");
 check((await events(a,rb.revision,sb.session)).rejected,"foreign session refused");
 check((await events(a,"0".repeat(64),sa.session)).rejected,"stale revision refused");
 check((await events(a,ra.revision,sa.session,2)).rejected,"future cursor refused");
 check((await a.call("get_fixture_events",{revision:ra.revision,session:sa.session,after_event_id:0,kind:"arbitrary"})).rejected,"unknown argument refused");
 let tail=await events(a,ra.revision,sa.session,1),after=await a.call("get_fixture_live_state");
 check(tail.events.length===0&&tail.last_event_id===1&&tail.event_hash===ea.event_hash&&after.tick===sa.tick&&after.completed_seq===sa.completed_seq&&after.state_hash===sa.state_hash,"read-only repeated query no step/sequence");
 let a1=await a.call("step_fixture_live",{revision:ra.revision,session:sa.session,seq:1,action:"right",ticks:30});
 check(a1.tick===30&&a1.observation.score===0&&a1.observation.wall_contacts>0,"actual baseline collision");
 let wall=await events(a,ra.revision,sa.session,1);
 check(wall.events.length===1&&wall.events[0].kind==="wall_contact_first"&&wall.events[0].tick>0&&wall.events[0].tick<=30&&checkpoint(wall,"wall_contact_seen")==="passed"&&checkpoint(wall,"pickup_before_first_wall")==="failed","actual wall event and game-owned checkpoints");
 let beforeB=await events(b,rb.revision,sb.session);
 check(beforeB.last_event_id===1&&beforeB.tick===0&&beforeB.state_hash===eb.state_hash&&beforeB.event_hash===eb.event_hash,"B unaffected by A event");
 let a2=await a.call("step_fixture_live",{revision:ra.revision,session:sa.session,seq:2,action:"left",ticks:5});
 let nextA=await events(a,ra.revision,sa.session,1);
 check(a2.tick===35&&nextA.events.length===1&&JSON.stringify(nextA.events)===JSON.stringify(wall.events),"append-only event prefix");
 let cap=await a.call("capture_fixture_live",{revision:ra.revision,session:sa.session,seq:3});
 let postCap=await events(a,ra.revision,sa.session,1);
 check(cap.last_capture.status==="unavailable_headless"&&postCap.tick===35&&postCap.completed_seq===3&&postCap.state_hash===a2.state_hash&&JSON.stringify(postCap.events)===JSON.stringify(wall.events),"capture no game event mutation");
 let as=await a.call("stop_fixture_live",{session:sa.session,seq:4});
 check(as.exited&&(await events(a,ra.revision,sa.session)).rejected,"stopped session has no event query");
 let [edit,b1]=await Promise.all([a.call("edit_fixture_pickup",{revision:ra.revision,expected_x:50,new_x:20}),b.call("step_fixture_live",{revision:rb.revision,session:sb.session,seq:1,action:"right",ticks:30})]);
 check(edit.committed&&edit.revision!==ra.revision&&b1.observation.coin_x===50&&b1.observation.score===0,"edit own revision, other game unaffected");
 let bw=await events(b,rb.revision,sb.session,1);
 check(bw.events.length===1&&bw.events[0].kind==="wall_contact_first","other game owns distinct journal");
 let fresh=await a.call("start_fixture_live",{revision:edit.revision});
 check(fresh.session!==sa.session&&fresh.tick===0,"fresh edited session");
 let f0=await events(a,edit.revision,fresh.session);
 check(f0.events.length===1&&f0.events[0].kind==="session_started"&&checkpoint(f0,"pickup_collected_once")==="pending","journal reset on restart");
 check((await events(a,ra.revision,sa.session)).rejected&&(await events(a,ra.revision,fresh.session)).rejected,"old session and revision refused");
 let g=await a.call("step_fixture_live",{revision:edit.revision,session:fresh.session,seq:1,action:"right",ticks:30}),ge=await events(a,edit.revision,fresh.session);
 check(g.observation.score===1&&ge.events.length===3&&ge.events[1].kind==="pickup_collected"&&ge.events[2].kind==="wall_contact_first"&&ge.events[1].tick<ge.events[2].tick&&checkpoint(ge,"pickup_collected_once")==="passed"&&checkpoint(ge,"pickup_before_first_wall")==="passed","edited real pickup and wall events in game-owned order");
 let [gs,bs]=await Promise.all([a.call("stop_fixture_live",{session:fresh.session,seq:2}),b.call("stop_fixture_live",{session:sb.session,seq:2})]);
 check(gs.exited&&bs.exited,"both owned processes stop");
 console.log("NATIVE_SEMANTIC_EVENTS_CHECKS="+checks+" PASS");
}
main().catch(e=>{console.error(e.message);process.exitCode=1;}).finally(()=>{a.child.stdin.end();b.child.stdin.end();c.child.stdin.end();});
