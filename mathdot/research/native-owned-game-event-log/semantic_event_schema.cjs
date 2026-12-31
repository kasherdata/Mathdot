"use strict";
// Fixed game-owned semantic profile. No dynamic selectors, methods, or strings.
const PROFILE="coin_corridor_events_v1";
const obj=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
const only=(o,ks)=>obj(o)&&Object.keys(o).sort().join(",")===ks.slice().sort().join(",");
const int=(x,a,b)=>Number.isSafeInteger(x)&&x>=a&&x<=b;
const hex64=/^[a-f0-9]{64}$/,hex32=/^[a-f0-9]{32}$/;
const kinds=Object.freeze(["session_started","pickup_collected","wall_contact_first"]);
const checkNames=Object.freeze(["pickup_collected_once","wall_contact_seen","pickup_before_first_wall"]);
function validateSemantic(raw,state,previous,sha){
 try{
 if(!only(raw,["schema","profile","events","checkpoints","canonical","sha256"])||raw.schema!==1||raw.profile!==PROFILE||!Array.isArray(raw.events)||raw.events.length<1||raw.events.length>3||!Array.isArray(raw.checkpoints)||raw.checkpoints.length!==3||typeof raw.canonical!=="string"||raw.canonical.length>1024||!hex64.test(raw.sha256)||!hex32.test(state.session)||!int(state.tick,0,600)||!int(state.completed_seq,0,32)||!hex64.test(state.state_hash)||typeof sha!=="function")return null;
 let events=[],seen=new Set(),lastTick=0;
 for(let [i,e]of raw.events.entries()){
 if(!only(e,["id","kind","tick"])||e.id!==i+1||!kinds.includes(e.kind)||seen.has(e.kind)||!int(e.tick,lastTick,state.tick)||i===0&&(e.kind!=="session_started"||e.tick!==0)||i>0&&e.kind==="session_started")return null;
 events.push({id:e.id,kind:e.kind,tick:e.tick});seen.add(e.kind);lastTick=e.tick;
 }
 let p=events.find(e=>e.kind==="pickup_collected"),w=events.find(e=>e.kind==="wall_contact_first"),o=state.observation;
 if(!obj(o)||!int(o.score,0,1)||!int(o.wall_contacts,0,state.tick)||Boolean(p)!==(o.score===1)||Boolean(w)!==(o.wall_contacts>0)||w&&w.tick===0)return null;
 let order=w?(!p||p.tick>w.tick?"failed":p.tick===w.tick?"indeterminate":"passed"):p?"passed":"pending";
 let expected=[p?"passed":"pending",w?"passed":"pending",order],checkpoints=[];
 for(let [i,c]of raw.checkpoints.entries()){
 if(!only(c,["name","status"])||c.name!==checkNames[i]||c.status!==expected[i])return null;
 checkpoints.push({name:c.name,status:c.status});
 }
 const rows=[events.map(e=>[e.id,e.kind,e.tick]),checkpoints.map(c=>[c.name,c.status])],canonical=[1,PROFILE,state.session,state.tick,state.completed_seq,state.state_hash,...rows];
 if(JSON.stringify(JSON.parse(raw.canonical))!==JSON.stringify(canonical)||sha(raw.canonical)!==raw.sha256)return null;
 if(previous){
 if(previous.session!==state.session||!Array.isArray(previous.events)||state.tick<previous.tick||state.completed_seq<previous.completed_seq||previous.events.length>events.length||previous.events.some((e,i)=>JSON.stringify(e)!==JSON.stringify(events[i]))||state.tick===previous.tick&&events.length!==previous.events.length||state.completed_seq===previous.completed_seq&&state.tick!==previous.tick&&state.status!=="busy")return null;
 if(state.tick===previous.tick&&state.completed_seq===previous.completed_seq&&raw.sha256!==previous.event_hash)return null;
 }
 return {schema:1,profile:PROFILE,session:state.session,events,checkpoints,event_hash:raw.sha256,tick:state.tick,completed_seq:state.completed_seq};
 }catch{return null;}
}
function eventResponse(s,revision,session,cursor){
 if(!s||!s.semantic_events||s.status!=="ready"||!hex64.test(revision)||!hex32.test(session)||s.session!==session||!int(cursor,0,3)||cursor>s.semantic_events.events.length)return {error:"unavailable semantic event snapshot or cursor"};
 let e=s.semantic_events;
 return {scope:"disposable_fixture",revision,session,tick:s.tick,completed_seq:s.completed_seq,state_hash:s.state_hash,schema:e.schema,profile:e.profile,after_event_id:cursor,last_event_id:e.events.length,events:e.events.filter(x=>x.id>cursor),checkpoints:e.checkpoints,event_hash:e.event_hash};
}
module.exports={PROFILE,validateSemantic,eventResponse};
