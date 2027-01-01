async function runTests(api){
 let checks=0,calls=0,received=[];const check=(v,label)=>{checks++;if(!v)throw Error(label)};
 const proto=api.makeProtocol(true,async r=>{calls++;received.push(r);return{ok:true,operation:r.operation}});
 const req=(id,method,params)=>({jsonrpc:"2.0",id,method,params});
 let seq=0;
 const call=(name,args)=>proto(req(++seq,"tools/call",{name,arguments:args}));
 let r=await call("owned_scene_status",{});check(r.error.code===-32000,"no pre-init calls");
 r=await proto(req(++seq,"initialize",{protocolVersion:"2025-06-18",capabilities:{},clientInfo:{name:"test",version:"1"}}));check(r.result.protocolVersion==="2025-06-18","init");
 check(await proto({jsonrpc:"2.0",method:"notifications/initialized"})===null,"init notification");
 r=await proto(req(++seq,"tools/list",{}));check(r.result.tools.length===7,"exact seven tools");
 check(r.result.tools.every(t=>t.inputSchema.additionalProperties===false),"strict tool schema");
 const valid=[{kind:"group",name:"Root",parent:-1},{kind:"node2d",name:"World",parent:0,position:[0,1]},{kind:"rect2d",name:"Wall",parent:1,position:[2,3],size:[10,20],color:[0.25,0.5,0.75,1]}];
 r=await call("owned_scene_apply",{expected_revision:1,entries:valid});check(r.result.isError===false&&calls===1,"valid typed apply");check(Object.keys(received[0]).sort().join(",")==="entries,expected_revision,operation","only fixed dispatch fields");
 const at={position:[0,0,0],rotation:[0,0,0]},level=[valid[0],{kind:"static_body3d",name:"Floor",parent:0,...at},{kind:"collision3d",name:"Shape",parent:1,...at,shape:"box",size:[4,1,4]},{kind:"mesh3d",name:"Mesh",parent:1,...at,shape:"box",size:[4,1,4],color:[1,1,1,1]}];
 r=await call("owned_scene_apply",{expected_revision:1,entries:level});check(r.result.isError===false&&calls===2,"valid 3D apply");
 r=await call("owned_scene_apply",{expected_revision:1,entries:[valid[0],...Array.from({length:63},(_,i)=>({kind:"node3d",name:"N"+i,parent:0,position:[0,0,0]}))]});check(r.result.isError===false&&calls===3,"64 entries");
 const badCases=[
 ["owned_scene_status",{path:"res://other.tscn"}],["owned_scene_status",{owner_id:"id"}],["owned_scene_status",{project_id:"id"}],["owned_scene_unknown",{}],
 ["owned_scene_begin",{expected_revision:"0"}],["owned_scene_begin",{expected_revision:0.25}],["owned_scene_begin",{expected_revision:-1}],["owned_scene_begin",{expected_revision:0,exec:"x"}],
 ["owned_scene_apply",{expected_revision:1,entries:[{kind:"Object",name:"X",parent:-1}]}],
 ["owned_scene_apply",{expected_revision:1,entries:[{kind:"node2d",name:"../X",parent:-1,position:[0,0]}]}],
 ["owned_scene_apply",{expected_revision:1,entries:[{kind:"node2d",name:"X",parent:-1,position:[0,Infinity]}]}],
 ["owned_scene_apply",{expected_revision:1,entries:[{kind:"node2d",name:"X",parent:-1,position:[0,0,0]}]}],
 ["owned_scene_apply",{expected_revision:1,entries:[{kind:"rect2d",name:"X",parent:-1,position:[0,0],size:[1,1],color:[0,0,0,2]}]}],
 ["owned_scene_apply",{expected_revision:1,entries:[{kind:"label",name:"X",parent:-1,position:[0,0],size:[1,1],text:"bad\ntext"}]}],
 ["owned_scene_apply",{expected_revision:1,entries:[{kind:"node2d",name:"X",parent:-1,position:[0,0],script:"x"}]}],
 ["owned_scene_apply",{expected_revision:1,entries:[{kind:"node2d",name:"X",parent:-1,position:[0,0]},{kind:"label",name:"Y",parent:0,position:[0,0],size:[1,1],text:"X"}]}],
 ["owned_scene_apply",{expected_revision:1,entries:[...valid,{kind:"node2d",name:"World",parent:0,position:[0,0]}]}],
 ["owned_scene_apply",{expected_revision:1,entries:[{kind:"group",name:"R",parent:-1},...Array.from({length:5},(_,i)=>({kind:"node2d",name:"X"+i,parent:i,position:[0,0]}))]}],
 ["owned_scene_apply",{expected_revision:1,entries:[valid[0],...Array.from({length:64},(_,i)=>({kind:"node3d",name:"N"+i,parent:0,position:[0,0,0]}))]}],
 ...[{shape:"cone"},{shape:"plane",size:[1,0,1]},{size:[1,1]},{size:[1,0,1]},{size:[101,1,1]},{shape:"sphere",size:[1,2,1]},{shape:"capsule",size:[2,1,2]},{rotation:[7,0,0]},{color:[1,1,1,1]},{parent:0},{resource:"x"}].map(change=>["owned_scene_apply",{expected_revision:1,entries:[...level.slice(0,2),{...level[2],...change}]}]),
 ["owned_scene_apply",{expected_revision:1,entries:[...level.slice(0,3),{...level[3],color:[1,1,1,0.5]}]}],
 ["owned_scene_apply",{expected_revision:1,entries:[...level.slice(0,2),{...level[1],name:"Inner",parent:1}]}]
 ];
 for(const [name,args] of badCases){r=await call(name,args);check(r.error.code===-32602,"invalid tool arguments");check(calls===3,"invalid never dispatched")}
 r=await proto({jsonrpc:"2.0",method:"tools/call",params:{name:"owned_scene_save",arguments:{expected_revision:2}}});check(r===null&&calls===3,"notification cannot mutate");
 r=await proto(req(seq,"tools/call",{name:"owned_scene_save",arguments:{expected_revision:2}}));check(r.error.code===-32600&&calls===3,"replay refused");
 r=await proto(req(++seq,"resources/list",{}));check(r.error.code===-32601&&calls===3,"no resource method");
 r=await call("owned_scene_status",{});check(r.result.isError===false&&calls===4,"valid status");
 const disabled=api.makeProtocol(false,async()=>{throw Error("disabled invoke")});
 await disabled(req(1,"initialize",{protocolVersion:"2025-06-18",capabilities:{},clientInfo:{name:"test",version:"1"}}));await disabled({jsonrpc:"2.0",method:"notifications/initialized"});
 r=await disabled(req(2,"tools/list",{}));check(r.result.tools.length===0,"disabled no tools");
 r=await disabled(req(3,"tools/call",{name:"owned_scene_status",arguments:{}}));check(r.error.code===-32601,"disabled no invocation");
 return {ok:true,checks,calls,badCases:badCases.length};
}

if(typeof module!=="undefined"&&require.main===module) runTests(require("./protocol.cjs")).then(r=>console.log(JSON.stringify(r))).catch(e=>{console.error(e);process.exitCode=1});
