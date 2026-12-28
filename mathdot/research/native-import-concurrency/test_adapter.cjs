"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),os=require("node:os");
const {session,decodeSnapshot,loadFixedProject}=require("./mathdot_mcp_adapter.cjs");
const V="2026-07-28",OLD="2025-11-25",PREFIX="io.modelcontextprotocol/",SCENE="mathdot://editor/scene",RUNS="mathdot://editor/runs";
const now=100000,epoch="1".repeat(32)+":1",runEpoch="2".repeat(32);
const good={schema:1,enabled:true,generation:"3".repeat(32),seq:1,published_ms:now,
scene:{mode:"full",epoch,revision:2,nodes:[{id:"1",parent:"",order:0,name:"Root",class:"Node"},{id:"2",parent:"1",order:0,name:"untrusted name",class:"Node3D",hidden:"not exposed"}]},
scene_delta:{mode:"delta",epoch,revision:2,base:1,upserts:[{id:"2",parent:"1",order:0,name:"untrusted name",class:"Node3D"}],removed:[]},
runs:{ok:true,epoch:runEpoch,editor_playing:true,native_device_run:false,tracked_launch_count:2,instances:[{id:runEpoch+":1",tracking:"editor_launch_record",debugger_status:"reported_pid_match",debugger_breaked:false,pid:12},{id:runEpoch+":2",tracking:"editor_launch_record",debugger_status:"no_reported_pid_match",debugger_breaked:null}]},hidden:"not exported"};
let checks=0;const check=(x)=>assert.ok(x, "check "+(++checks));
let payload=good;const d=session(()=>decodeSnapshot(JSON.stringify(payload),now));
const q=(method,params={},id=1)=>({jsonrpc:"2.0",id,method,params:{_meta:{[PREFIX+"protocolVersion"]:V,[PREFIX+"clientCapabilities"]:{}},...params}});
const old=(method,params={},id=1)=>({jsonrpc:"2.0",id,method,params});
const tool=(name,args={})=>d(q("tools/call",{name,arguments:args})).result;
check(d(q("server/discover")).result.supportedVersions.includes(OLD));check(d(q("tools/list")).result.tools.length===3);check(d(q("resources/list")).result.resources.length===2);
let text=tool("get_editor_scene").content[0].text;check(JSON.parse(text).nodes.length===2);check(!text.includes("hidden"));
let runText=tool("get_editor_runs").content[0].text;check(JSON.parse(runText).instances.length===2);check(!runText.includes('"pid":'));
check(JSON.parse(tool("get_editor_scene",{epoch,revision:2}).content[0].text).mode==="unchanged");check(JSON.parse(tool("get_editor_scene",{epoch,revision:1}).content[0].text).mode==="delta");
check(JSON.parse(tool("get_editor_scene",{epoch,revision:99}).content[0].text).mode==="full");
for(let meth of ["shell","execute","resources/subscribe","ping"])check(d(q(meth)).error.code===-32601);
for(let uri of ["file:///etc/passwd","mathdot://editor/scene/..","mathdot://editor/scene?path=x","Mathdot://editor/scene"])check(d(q("resources/read",{uri})).error.code===-32602);
for(let args of [{path:"/tmp/x"},{epoch:"bad",revision:1},{epoch},{revision:1},{epoch,revision:-1},{epoch,revision:2,path:"x"}])check(d(q("tools/call",{name:"get_editor_scene",arguments:args})).error.code===-32602);
check(d(q("tools/call",{name:"get_editor_runs",arguments:{id:"x"}})).error.code===-32602);
for(let variant of [{enabled:false},{published_ms:now-5001},{published_ms:now+1001},{seq:-1},{generation:"wrong"},{schema:2},
 {scene:{...good.scene,nodes:[...good.scene.nodes,good.scene.nodes[1]]}},{scene:{...good.scene,nodes:[{...good.scene.nodes[0],parent:"2"}]}},
 {scene:{...good.scene,nodes:[{...good.scene.nodes[0],name:"bad\0"}]}},{scene_delta:{...good.scene_delta,removed:["2"]}},
 {runs:{...good.runs,instances:[good.runs.instances[0],good.runs.instances[0]]}},
 {runs:{...good.runs,tracked_launch_count:1}}]){
 payload={...good,...variant};check(d(q("resources/list")).result.resources.length===0);check(tool("get_editor_scene").isError);
}
payload={...good,imports:{epoch:good.generation,revision:9,scanning:true,importing:false,filesystem_events:5,import_started_events:2,import_finished_events:2,last_reported_count:1}};check(JSON.parse(tool("get_editor_import_status").content[0].text).scanning===true);check(d(q("resources/list")).result.resources.length===3);payload=good;check(d(q("server/discover",{_meta:{}})).error.code===-32602);check(d(q("server/discover",{_meta:{[PREFIX+"protocolVersion"]:"1900-01-01",[PREFIX+"clientCapabilities"]:{}}})).error.code===-32022);
check(d(old("resources/read",{uri:SCENE})).error.code===-32602);
check(d(old("initialize",{protocolVersion:OLD,capabilities:{},clientInfo:{name:"fixture",version:"0"}})).result.protocolVersion===OLD);
check(d(old("resources/read",{uri:SCENE})).error.code===-32602);check(d({jsonrpc:"2.0",method:"notifications/initialized"})===null);
check(d(old("resources/read",{uri:SCENE})).result.contents.length===1);check(!("resultType" in d(old("tools/list")).result));check(d(old("ping")).result);
check(d(old("resources/read",{uri:"bad"})).error.code===-32002);check(d(old("initialize",{protocolVersion:OLD,capabilities:{},clientInfo:{name:"fixture",version:"0"}})).error.code===-32602);
check(d(q("resources/read",{uri:RUNS})).result.resultType==="complete");check(d([]).error.code===-32600);
check(decodeSnapshot("x".repeat(2*1024*1024+1),now)===null);
payload={...good,generation:"4".repeat(32),seq:0,scene:null,scene_delta:null};check(d(q("resources/list")).result.resources.length===1);check(tool("get_editor_scene").isError);check(!tool("get_editor_runs").isError);
payload=good;
const root=fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(),"mathdot-adapter-test-")));
try{
 fs.mkdirSync(path.join(root,".godot"));let target=path.join(root,".godot","mathdot_mcp_snapshot.json"),tmp=target+".tmp";
 check(loadFixedProject(root)===null);fs.writeFileSync(tmp,JSON.stringify({...good,published_ms:Date.now()}));fs.renameSync(tmp,target);
 check(loadFixedProject(root).scene.nodes.length===2);
 fs.writeFileSync(target,Buffer.from([0xff,0xfe]));check(loadFixedProject(root)===null);
 fs.writeFileSync(target,JSON.stringify({...good,published_ms:Date.now()-10000}));check(loadFixedProject(root)===null);
 fs.writeFileSync(target,JSON.stringify({...good,published_ms:Date.now(),import_event_publication:true,imports:{epoch:good.generation,revision:2,scanning:false,importing:false,filesystem_events:2,import_started_events:0,import_finished_events:0,last_reported_count:0}}));
 let importEvent=path.join(root,".godot","mathdot_mcp_import_status.json");
 let ongoing={schema:1,generation:good.generation,published_ms:Date.now(),imports:{epoch:good.generation,revision:3,scanning:true,importing:true,filesystem_events:2,import_started_events:1,import_finished_events:0,last_reported_count:0}};
 check(loadFixedProject(root).imports===null);
 fs.writeFileSync(importEvent,JSON.stringify(ongoing));check(loadFixedProject(root).imports.importing===true);
 fs.writeFileSync(importEvent,JSON.stringify({...ongoing,generation:"9".repeat(32)}));check(loadFixedProject(root).imports===null);
 fs.writeFileSync(importEvent,JSON.stringify({...ongoing,published_ms:Date.now()-10000}));check(loadFixedProject(root).imports===null);
 fs.writeFileSync(importEvent,JSON.stringify({...ongoing,imports:{...ongoing.imports,revision:1,filesystem_events:1,import_started_events:0}}));check(loadFixedProject(root).imports===null);
 fs.unlinkSync(importEvent);fs.unlinkSync(target);
 if(process.platform!=="win32"){fs.writeFileSync(path.join(root,"other"),JSON.stringify({...good,published_ms:Date.now()}));fs.symlinkSync(path.join(root,"other"),target);check(loadFixedProject(root)===null);}
}finally{fs.rmSync(root,{recursive:true,force:true});}
console.log("MCP_ADAPTER_CHECKS="+checks+" PASS");
