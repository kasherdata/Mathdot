"use strict";
const assert=require("node:assert/strict");
const {capabilitySession,validProjection}=require("./capability.cjs");
const {decodeSnapshot}=require("./observer.cjs");
const prefix="io.modelcontextprotocol/",old="2025-11-25",newV="2026-07-28";
let projection={token:"1".repeat(32),nodes:[{id:"1",parent:"",order:0,name:"MathdotSceneFixture",class:"Node",position:null},{id:"2",parent:"1",order:0,name:"Left",class:"Node2D",position:[10,0]},{id:"3",parent:"2",order:0,name:"Leaf",class:"Node2D",position:[1,2]},{id:"4",parent:"1",order:1,name:"Right",class:"Node2D",position:[-5,0]}]};
const initial=structuredClone(projection),generation="2".repeat(32);
const raw={schema:1,enabled:true,generation,seq:1,published_ms:10,scene:{mode:"full",epoch:generation+":1",revision:1,nodes:projection.nodes.map(({position,...r})=>r)},scene_delta:null,runs:{ok:true,epoch:generation,editor_playing:false,native_device_run:false,tracked_launch_count:0,instances:[]},imports:{epoch:generation,revision:2,scanning:false,importing:false,filesystem_events:2,import_started_events:0,import_finished_events:0,last_reported_count:0}};
const load=()=>decodeSnapshot(JSON.stringify(raw),10);
const a=capabilitySession(load,()=>projection),b=capabilitySession(load,()=>projection);
const q=(method,params={})=>({jsonrpc:"2.0",id:1,method,params});
const m=(method,params={})=>q(method,{...params,_meta:{[prefix+"protocolVersion"]:newV,[prefix+"clientCapabilities"]:{}}});
let checks=0;function check(x){assert.ok(x,"check "+(++checks));}
const call=(s,qf,name,args={})=>{const r=s(qf("tools/call",{name,arguments:args}));return r?.result?.content?JSON.parse(r.result.content[0].text):r;};
check(validProjection(projection));
check(a(q("tools/list")).error.code===-32602);check(a(q("initialize",{protocolVersion:old,clientInfo:{name:"fixture",version:"1"},capabilities:{}})).result.protocolVersion===old);
check(a({jsonrpc:"2.0",method:"notifications/initialized"})===null);
check(b(m("server/discover")).result.supportedVersions.includes(old));
check(a(q("tools/list")).result.tools.length===6);check(b(m("tools/list")).result.tools.length===6);
check(a(q("tools/list")).result.tools.every(t=>t.annotations.readOnlyHint));
check(call(a,q,"get_fixture_capabilities").nativeApply===false);
check(call(b,m,"get_editor_import_status").revision===2);check(call(a,q,"get_editor_runs").tracked_launch_count===0);check(call(b,m,"get_editor_scene").nodes.length===4);
const t=call(a,q,"get_fixture_projection").token;check(t===call(b,m,"get_fixture_projection").token);
const v=(token,operations)=>({token,operations}),validate=args=>call(a,q,"validate_fixture_scene_edit",args);
const good={op:"set_position",id:"3",expected:[1,2],position:[5,6]};
for(const op of [good,{op:"create_node2d",parent:"4",name:"Probe_New",position:[1,0]},{op:"remove_leaf",id:"3",expected_parent:"2",expected_position:[1,2]},{op:"reparent_leaf",id:"3",parent:"4",expected_parent:"2",expected_position:[1,2]}]){const r=validate(v(t,[op]));check(r.ok&&!r.applied&&!r.saved);}
for(const [ops,c] of [[[ {...good,path:"x"}],"operation_schema"],[[{...good,position:[Infinity,0]}],"operation_schema"],[[{...good,position:[100001,0]}],"operation_schema"],[[{...good,id:3}],"operation_schema"],[[{...good,expected:[0,0]}],"position_precondition"],[[good,good],"unknown_or_repeated_node"],[[{op:"remove_leaf",id:"2",expected_parent:"1",expected_position:[10,0]}],"leaf_precondition"],[[{op:"reparent_leaf",id:"3",parent:"2",expected_parent:"2",expected_position:[1,2]}],"reparent_precondition"],[[{op:"create_node2d",parent:"4",name:"Other",position:[1,0]}],"operation_schema"],[[{op:"create_node2d",parent:"4",name:"Probe_New",position:[1,0]},{op:"remove_leaf",id:"3",expected_parent:"2",expected_position:[1,2]}],"structural_batch_bound"],[[{op:"create_node2d",parent:"4",name:"Probe_New",position:[1,0]},{op:"set_position",id:"4",expected:[-5,0],position:[1,0]}],"structural_parent_conflict"],[[],"batch_schema"],[Array(17).fill(good),"batch_schema"]]){const r=validate(v(t,ops));check(!r.ok&&!r.applied&&r.code===c);}
check(validate({...v(t,[good]),extra:true}).code==="batch_schema");
check(call(b,m,"apply_fixture_scene_edit",v(t,[good])).error.code===-32602);
check(validate(v("bad",[good])).code==="batch_schema");
check(validate(v("9".repeat(32),[good])).code==="stale_token");
check(JSON.stringify(projection)===JSON.stringify(initial));
check(call(a,q,"get_fixture_projection",{path:"/"}).code==="unexpected_arguments");
projection={...projection,token:"3".repeat(32)};
check(call(b,m,"validate_fixture_scene_edit",v(t,[good])).code==="stale_token");
check(call(a,q,"validate_fixture_scene_edit",v(projection.token,[good])).ok);
projection={...projection,nodes:[...projection.nodes,{...projection.nodes[1]}]};check(validate(v(projection.token,[good])).code==="fixture_unavailable");
check(call(b,m,"get_fixture_projection").code==="fixture_unavailable");
console.log("CAPABILITY_SCHEMA_CHECKS="+checks+" PASS");
