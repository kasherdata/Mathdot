"use strict";
const assert=require("node:assert/strict"),crypto=require("node:crypto");
const {validateSemantic,eventResponse}=require("./semantic_event_schema.cjs");
const {session}=require("./mathdot_playtest_adapter.cjs");

function testSemantic(validateSemantic,eventResponse,sha,check){let n=0;const ok=(x,m)=>{check(x,m);n++;};const A="1".repeat(32),B="2".repeat(32),R="3".repeat(64),H="4".repeat(64),P="coin_corridor_events_v1";
function state(session,tick,seq,score,wall,status="ready"){return{session,tick,completed_seq:seq,state_hash:H,status,observation:{score,wall_contacts:wall}};}
const event=(id,kind,tick)=>({id,kind,tick}),start=event(1,"session_started",0),wall=event(2,"wall_contact_first",17),pickup=event(2,"pickup_collected",8);
function payload(s,events,statuses){let checkpoints=["pickup_collected_once","wall_contact_seen","pickup_before_first_wall"].map((name,i)=>({name,status:statuses[i]})),canonical=JSON.stringify([1,P,s.session,s.tick,s.completed_seq,s.state_hash,events.map(e=>[e.id,e.kind,e.tick]),checkpoints.map(c=>[c.name,c.status])]);return{schema:1,profile:P,events,checkpoints,canonical,sha256:sha(canonical)};}
let s0=state(A,0,0,0,0),p0=payload(s0,[start],["pending","pending","pending"]),v0=validateSemantic(p0,s0,null,sha);ok(!!v0,"initial owned event");
let s1=state(A,30,1,0,14),p1=payload(s1,[start,wall],["pending","passed","failed"]),v1=validateSemantic(p1,s1,v0,sha);ok(!!v1,"wall event plus pending pickup");
let s2=state(A,30,1,1,14),p2=payload(s2,[start,pickup,event(3,"wall_contact_first",17)],["passed","passed","passed"]);ok(!!validateSemantic(p2,s2,v0,sha),"native game-owned order success");
let s3=state(A,30,1,1,14);ok(!!validateSemantic(payload(s3,[start,event(2,"pickup_collected",17),event(3,"wall_contact_first",17)],["passed","passed","indeterminate"]),s3,v0,sha),"same tick order indeterminate");
let s4=state(A,30,1,1,14);ok(!!validateSemantic(payload(s4,[start,wall,event(3,"pickup_collected",25)],["passed","passed","failed"]),s4,v0,sha),"late pickup order failed");
ok(!validateSemantic({...p1,profile:"foreign"},s1,v0,sha),"wrong profile");ok(!validateSemantic({...p1,path:"anything"},s1,v0,sha),"extra field");ok(!validateSemantic({...p1,sha256:"0".repeat(64)},s1,v0,sha),"hash mismatch");ok(!validateSemantic(p1,{...s1,state_hash:"5".repeat(64)},v0,sha),"state binding");
ok(!validateSemantic(payload(s1,[wall],["pending","passed","failed"]),s1,null,sha),"missing session start");
ok(!validateSemantic(payload(s1,[start,event(2,"wall_contact_first",31)],["pending","passed","failed"]),s1,v0,sha),"future tick");
ok(!validateSemantic(payload(s1,[start,event(3,"wall_contact_first",17)],["pending","passed","failed"]),s1,v0,sha),"bad event id");
ok(!validateSemantic(payload(s1,[start,wall,event(3,"wall_contact_first",18)],["pending","passed","failed"]),s1,v0,sha),"duplicate kind");
ok(!validateSemantic(payload(s1,[start,event(2,"wall_contact_first",0)],["pending","passed","failed"]),s1,v0,sha),"wall cannot be tick zero");
ok(!validateSemantic(payload(s1,[start,wall],["passed","passed","failed"]),s1,v0,sha),"invented checkpoint");
ok(!validateSemantic(payload(s1,[start],["pending","pending","pending"]),s1,v0,sha),"missing event vs actual observation");
ok(!validateSemantic(payload(s1,[start,event(2,"arbitrary",17)],["pending","passed","failed"]),s1,v0,sha),"unlisted event name");
ok(!validateSemantic(p0,s0,v1,sha),"rollback-prefix refused");
ok(!validateSemantic(p2,s2,v1,sha),"rewritten history");
let sameTick=state(A,30,2,1,14);ok(!validateSemantic(payload(sameTick,[start,wall,event(3,"pickup_collected",30)],["passed","passed","failed"]),sameTick,v1,sha),"append without simulation advance refused");
let other=state(B,0,0,0,0);ok(!validateSemantic(payload(other,[start],["pending","pending","pending"]),other,v0,sha),"previous session binding");
ok(!!validateSemantic(payload(other,[start],["pending","pending","pending"]),other,null,sha),"fresh independent session");
let read={...s1,semantic_events:v1},res=eventResponse(read,R,A,1);ok(res.events.length===1&&res.events[0].kind==="wall_contact_first"&&res.last_event_id===2&&res.completed_seq===1&&res.state_hash===H,"cursor read");
ok(eventResponse(read,R,A,2).events.length===0,"tail cursor");
ok(!!eventResponse(read,R,A,3).error,"future cursor");ok(!!eventResponse(read,R,B,0).error,"wrong session");ok(!!eventResponse({...read,status:"busy"},R,A,0).error,"busy refusal");ok(!!eventResponse({...read,status:"stopped"},R,A,0).error,"stopped refusal");ok(!!eventResponse(s1,R,A,0).error,"missing capability data");ok(JSON.stringify(read.semantic_events)===JSON.stringify(v1),"query leaves input unchanged");
return n;}

const sha=s=>crypto.createHash("sha256").update(s).digest("hex");
async function main(){let checks=testSemantic(validateSemantic,eventResponse,sha,(x,m)=>assert.ok(x,m));const check=(x,m)=>{assert.ok(x,m);checks++;};let calls=0;const enabled={semanticEventsEnabled:true,observeEvents:a=>{calls++;return a;}};const disabled={semanticEventsEnabled:false,observeEvents:()=>{throw Error("disabled called");}};const a=session(enabled),b=session(disabled),m={["io.modelcontextprotocol/protocolVersion"]:"2026-07-28",["io.modelcontextprotocol/clientCapabilities"]:{}};const req=(method,params={})=>({jsonrpc:"2.0",id:1,method,params:{_meta:m,...params}});let A=await a(req("tools/list")),B=await b(req("tools/list"));check(A.result.tools.length===9&&B.result.tools.length===8,"launcher tools exact");check(A.result.tools.filter(t=>t.name==="get_fixture_events"&&t.annotations.readOnlyHint===true).length===1,"read-only annotation");let q=req("tools/call",{name:"get_fixture_events",arguments:{revision:"3".repeat(64),session:"1".repeat(32),after_event_id:0}});check((await b(q)).error.code===-32602&&calls===0,"disabled route rejects");check(!(await a(q)).result.isError&&calls===1,"enabled route only calls read handler");console.log("SEMANTIC_EVENT_SCHEMA_CHECKS="+checks+" PASS");}
main().catch(e=>{console.error(e.message);process.exitCode=1;});
