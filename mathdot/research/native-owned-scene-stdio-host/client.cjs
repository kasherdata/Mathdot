"use strict";
const {spawn}=require("node:child_process"),path=require("node:path"),fs=require("node:fs"),readline=require("node:readline"),assert=require("node:assert/strict");
const {setTimeout:delay}=require("node:timers/promises");
const engine=process.argv[2];
if(process.argv.length!==3||!engine||!path.isAbsolute(engine)||!fs.statSync(engine).isFile())throw Error("Trusted absolute matching editor required.");
const server=path.join(__dirname,"server.cjs");
class Client{
 constructor(enabled){
  this.enabled=enabled;this.seq=0;this.pending=new Map;this.stderr="";this.failure=null;this.exit=null;this.child=spawn(process.execPath,[server,...(enabled?["--trusted-fixture",engine]:[])],{stdio:["pipe","pipe","pipe"],windowsHide:true,shell:false});
  this.child.stderr.on("data",d=>{this.stderr+=d.toString();if(this.stderr.length>1024*1024){this.failure=Error("excess stderr");this.child.kill()}});
  this.child.on("error",e=>{this.failure=e;for(const p of this.pending.values())p.reject(e);this.pending.clear()});
  this.child.on("exit",code=>{this.exit=code;for(const p of this.pending.values())p.reject(Error("server exited"));this.pending.clear()});
  readline.createInterface({input:this.child.stdout,crlfDelay:Infinity}).on("line",line=>{
   try{if(line.length>65536)throw Error("response limit");const m=JSON.parse(line);if(m.jsonrpc!=="2.0"||!this.pending.has(m.id)||Object.hasOwn(m,"result")===Object.hasOwn(m,"error"))throw Error("invalid stdio response");const p=this.pending.get(m.id);this.pending.delete(m.id);p.resolve(m)}
   catch(e){this.failure=e;this.child.kill();for(const p of this.pending.values())p.reject(e);this.pending.clear()}
  });
 }
 async request(method,params){
  const id=++this.seq;
  const result=new Promise((resolve,reject)=>{const timer=setTimeout(()=>{this.pending.delete(id);reject(Error("client timeout"))},method==="initialize"?90000:30000);this.pending.set(id,{resolve:v=>{clearTimeout(timer);resolve(v)},reject:e=>{clearTimeout(timer);reject(e)}})});
  this.child.stdin.write(JSON.stringify({jsonrpc:"2.0",id,method,params})+"\n");return await result;
 }
 notify(method){this.child.stdin.write(JSON.stringify({jsonrpc:"2.0",method})+"\n")}
 async initialize(){
  const r=await this.request("initialize",{protocolVersion:"2025-06-18",capabilities:{},clientInfo:{name:"mathdot-owned-stdio-test",version:"0.1.0"}});
  assert.equal(r.result.protocolVersion,"2025-06-18");this.notify("notifications/initialized");
  const list=await this.request("tools/list",{});assert.equal(list.result.tools.length,this.enabled?7:0);return list.result.tools.map(t=>t.name).sort();
 }
 async raw(name,args){return this.request("tools/call",{name,arguments:args})}
 async tool(op,args){
  const r=await this.raw("owned_scene_"+op,args);assert.ok(r.result&&!r.error,JSON.stringify(r));assert.equal(r.result.content.length,1);assert.equal(r.result.content[0].type,"text");
  const v=JSON.parse(r.result.content[0].text);assert.equal(r.result.isError,!v.ok);assert.ok(!Object.hasOwn(v,"token")&&!Object.hasOwn(v,"owner_id"));return v;
 }
 async finish(changed){
  this.child.stdin.end();const end=Date.now()+20000;while(this.exit===null&&Date.now()<end)await delay(50);
  if(this.exit===null){this.child.kill();throw Error("server stop timeout")}
  assert.equal(this.failure,null);assert.equal(this.exit,0,this.stderr);
  if(this.enabled){
   const r=this.stderr.split(/\r?\n/).filter(x=>x.startsWith("OWNED_STDIO_FIXTURE_RESULT="));assert.equal(r.length,1,this.stderr);
   const v=JSON.parse(r[0].slice("OWNED_STDIO_FIXTURE_RESULT=".length));assert.equal(v.ok,true);assert.equal(v.changedScene,changed);assert.equal(v.uncertain,false);assert.ok(v.clean&&v.configUnchanged&&v.copiesUnchanged&&v.diskMatches);return v;
  }
  assert.ok(!this.stderr.includes("OWNED_STDIO_FIXTURE_RESULT="));return{ok:true,disabled:true};
 }
}
const entries=[
 {kind:"group",name:"Prototype",parent:-1},
 {kind:"node2d",name:"World",parent:0,position:[10,20]},
 {kind:"rect2d",name:"Wall",parent:1,position:[3,4],size:[40,20],color:[0.25,0.5,0.75,1]},
 {kind:"node3d",name:"World3D",parent:0,position:[1,2,3]},
 {kind:"control",name:"Menu",parent:0,position:[10,10],size:[320,220]},
 {kind:"label",name:"Title",parent:4,position:[8,8],size:[250,60],text:"Coin Corridor"},
 {kind:"color_rect",name:"Badge",parent:4,position:[8,70],size:[100,40],color:[0.5,0.25,0.75,1]},
 {kind:"button",name:"Start",parent:4,position:[8,120],size:[160,50],text:"START"},
 {kind:"static_body3d",name:"Floor",parent:3,position:[0,-0.5,0],rotation:[0,0.5,0]},
 {kind:"collision3d",name:"FloorShape",parent:8,position:[0,0,0],rotation:[0,0,0],shape:"box",size:[20,1,20]},
 {kind:"mesh3d",name:"FloorMesh",parent:8,position:[0,0,0],rotation:[0,0,0],shape:"box",size:[20,1,20],color:[0.25,0.5,0.25,1]},
 {kind:"camera3d",name:"Eye",parent:3,position:[0,8,14],rotation:[-0.5,0,0]},
 {kind:"light3d",name:"Sun",parent:3,position:[0,10,0],rotation:[-1,0,0],color:[1,1,0.75,1]}
];
async function run(mode){
 const c=new Client(mode!=="disabled");
 try{
 const tools=await c.initialize();
 if(mode==="disabled"){assert.equal((await c.raw("owned_scene_status",{})).error.code,-32601);return {mode,...await c.finish(false)}}
 assert.deepEqual(tools,["owned_scene_apply","owned_scene_begin","owned_scene_capture","owned_scene_discard","owned_scene_save","owned_scene_status","owned_scene_undo"]);
 let x=await c.tool("status",{});assert.equal(x.phase,"new");assert.equal(x.revision,0);
 assert.equal((await c.raw("owned_scene_begin",{expected_revision:0,path:"res://other.tscn"})).error.code,-32602);
 assert.equal((await c.raw("owned_scene_status",{owner_id:"f".repeat(32)})).error.code,-32602);
 assert.equal((await c.raw("unknown_tool",{})).error.code,-32602);
 assert.equal((await c.request("resources/list",{})).error.code,-32601);
 assert.equal((await c.tool("begin",{expected_revision:1})).reason,"stale_revision");
 x=await c.tool("begin",{expected_revision:0});
 // Retry only an explicitly refused, not attempted initial claim in the test fixture.
 for(let i=0;!x.ok&&x.reason==="editor_busy_or_ineligible"&&i<4;i++){await delay(100);x=await c.tool("begin",{expected_revision:0})}
 assert.equal(x.phase,"blank",JSON.stringify(x));assert.equal(x.revision,1);assert.equal(x.live_verified,true);
 assert.equal((await c.tool("capture",{expected_revision:1})).revision,1);
 const bad=JSON.parse(JSON.stringify(entries));bad[2].path="res://other.tres";
 assert.equal((await c.raw("owned_scene_apply",{expected_revision:1,entries:bad})).error.code,-32602);
 const dup=JSON.parse(JSON.stringify(entries));dup[3].name="World";
 assert.equal((await c.raw("owned_scene_apply",{expected_revision:1,entries:dup})).error.code,-32602);
 assert.equal((await c.tool("apply",{expected_revision:0,entries})).reason,"stale_revision");
 x=await c.tool("apply",{expected_revision:1,entries});assert.equal(x.phase,"applied",JSON.stringify(x));assert.equal(x.revision,2);assert.deepEqual(x.entries,entries);
 x=await c.tool("capture",{expected_revision:2});assert.equal(x.live_verified,true);assert.deepEqual(x.entries,entries);
 assert.equal((await c.tool("save",{expected_revision:1})).reason,"stale_revision");
 if(mode==="save"){x=await c.tool("save",{expected_revision:2});assert.equal(x.phase,"saved",JSON.stringify(x));assert.equal(x.revision,3);assert.equal(x.readback_nodes,entries.length+1);assert.match(x.disk_sha256,/^[a-f0-9]{64}$/);assert.deepEqual(x.entries,entries);assert.equal((await c.tool("status",{})).live_verified,false);assert.equal((await c.tool("save",{expected_revision:3})).reason,"wrong_phase")}
 else if(mode==="undo"){x=await c.tool("undo",{expected_revision:2});assert.equal(x.phase,"undone");assert.equal(x.revision,3);assert.deepEqual(x.entries,[]);x=await c.tool("discard",{expected_revision:3});assert.equal(x.phase,"sealed");assert.equal(x.revision,4);assert.equal(x.discarded,true)}
 else{x=await c.tool("discard",{expected_revision:2});assert.equal(x.phase,"sealed");assert.equal(x.revision,3);assert.equal(x.discarded,true)}
 return {mode,...await c.finish(mode==="save")}
 }catch(e){c.child.stdin.end();await delay(100);if(c.exit===null)c.child.kill();throw Error(mode+": "+e.message+"\n"+c.stderr)}
}
(async()=>{const runs=[];for(const mode of ["disabled","save","undo","discard"])runs.push(await run(mode));console.log("OWNED_STDIO_CLIENT_RESULT="+JSON.stringify({ok:true,runs}))})().catch(e=>{console.error(e);process.exitCode=1});
