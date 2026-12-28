"use strict";
const cp=require("node:child_process"),path=require("node:path"),rl=require("node:readline"),assert=require("node:assert/strict");
const engine=process.argv[2];if(!engine||!path.isAbsolute(engine))throw Error("trusted engine executable required");
const host=path.join(__dirname,"host.cjs");
function launch(profile){
 const p=cp.spawn(process.execPath,[host,engine,profile],{stdio:["pipe","pipe","pipe"]});
 let serial=0,stderr="",pending=new Map();p.stderr.on("data",b=>stderr+=b);
 rl.createInterface({input:p.stdout}).on("line",line=>{const q=JSON.parse(line),cb=pending.get(q.id);if(!cb)throw Error("unexpected response");pending.delete(q.id);cb(q)});
 const ended=new Promise(resolve=>p.on("close",code=>resolve({code,stderr})));
 function req(method,params){const id=++serial;return new Promise(resolve=>{pending.set(id,resolve);p.stdin.write(JSON.stringify({jsonrpc:"2.0",id,method,params})+"\n")});}
 return {p,req,ended,call:(name,args={})=>req("tools/call",{name,arguments:args}),notify:()=>p.stdin.write(JSON.stringify({jsonrpc:"2.0",method:"notifications/initialized",params:{}})+"\n"),close:()=>p.stdin.end()};
}
const data=r=>JSON.parse(r.result.content[0].text), rejected=r=>!!r.error||r.result?.isError;
let checks=0;
const check=(x,label)=>{assert.ok(x,label);checks++};
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const expected=[
 {id:"box_blue",mesh:"BoxMesh",hash:"5ab5bee685aae932bd5f5bd592c10d779892378c226ca0242de2f44442ae91f1",color:[.25,.5,.75,1],roughness:.5,metallic:.25,energy:1},
 {id:"sphere_amber",mesh:"SphereMesh",hash:"5178c6b098a971862f412ecee9d1a6014569b1e08e8355428d4a1de9b8da4702",color:[.875,.375,.125,1],roughness:.25,metallic:.625,energy:3.5}
];
const A=launch(expected[0].id),B=launch(expected[1].id);
const timeout=setTimeout(()=>{A.p.kill();B.p.kill();process.exit(1)},100000);
(async()=>{try{
 const bad=cp.spawnSync(process.execPath,[host,engine,"unsupported"],{encoding:"utf8",timeout:3000});
 check(bad.status!==0&&bad.stderr.includes("unsupported fixture profile")&&!bad.stdout,"unsupported launcher profile refused");
 await Promise.all([A,B].map(async(c,i)=>{
  const init=await c.req("initialize",{protocolVersion:"2025-11-25",capabilities:{},clientInfo:{name:"profile"+i,version:"1"}});
  check(init.result.protocolVersion==="2025-11-25","initialize "+i);c.notify();
  const list=await c.req("tools/list",{});check(list.result.tools.length===3,"fixed tool catalog "+i);
 }));
 const snapshots=await Promise.all([A,B].map(async(c)=>data(await c.call("read_fixture_material"))));
 check(snapshots[0].token!==snapshots[1].token,"different native profile tokens");
 for(let i=0;i<2;i++){
  const c=[A,B][i],s=snapshots[i],e=expected[i];
  check(s.ok&&s.profile===e.id&&s.geometry===e.mesh&&s.scene_sha256===e.hash,"native profile and distinct mesh "+i);
  check(s.alias&&s.control_original&&same(s.color,e.color)&&same(s.control_color,e.color)&&s.roughness===e.roughness&&s.metallic===e.metallic&&s.energy===e.energy&&s.fixture_bytes_unchanged,"native exact original profile "+i);
  check(rejected(await c.call("read_fixture_material",{profile:expected[1-i].id})),"RPC profile switch refused "+i);
  const proposal={token:s.token,color:i?[.125,.625,.75,1]:[.75,.25,.5,1],roughness:i?.75:.125,metallic:i?.125:.75,energy:i?5:2};
  const cross=await c.call("apply_fixture_material",{...proposal,token:snapshots[1-i].token});
  check(rejected(cross)&&!data(cross).committed,"cross-profile token natively rejected "+i);
  check(rejected(await c.call("apply_fixture_material",{...proposal,path:"other.tscn"})),"arbitrary path refused "+i);
  const r=data(await c.call("apply_fixture_material",proposal));
  check(r.ok&&r.committed&&!r.saved&&r.snapshot.profile===e.id&&r.snapshot.geometry===e.mesh,"native commit exact profile "+i);
  check(!r.snapshot.alias&&r.snapshot.target_unsaved&&r.snapshot.control_original&&same(r.snapshot.control_color,e.color)&&r.snapshot.control_roughness===e.roughness&&r.snapshot.control_metallic===e.metallic,"copy-on-write protects profile's shared Control "+i);
  check(same(r.snapshot.color,proposal.color)&&r.snapshot.roughness===proposal.roughness&&r.snapshot.metallic===proposal.metallic&&r.snapshot.energy===proposal.energy&&r.snapshot.history_count===s.history_count+1&&r.snapshot.history_version===s.history_version+1,"exact four fields and one native undo action "+i);
  check(rejected(await c.call("apply_fixture_material",proposal)),"stale old token refused "+i);
  const u=data(await c.call("undo_fixture_material",{token:r.snapshot.token}));
  check(u.ok&&u.snapshot.alias&&u.snapshot.control_original&&u.snapshot.profile===e.id&&u.snapshot.geometry===e.mesh&&same(u.snapshot.color,e.color)&&u.snapshot.roughness===e.roughness&&u.snapshot.metallic===e.metallic&&u.snapshot.energy===e.energy&&u.snapshot.fixture_bytes_unchanged,"native stock undo exact profile "+i);
  c.close();const end=await c.ended;check(end.code===0&&end.stderr.includes("MATERIAL_PROFILE_MCP_CLOSE_OK"),"source and copy unchanged close "+i);
 }
 console.log("MATERIAL_PROFILE_NATIVE_CHECKS="+checks+" PASS profiles=2");
 }catch(e){console.error(e);A.p.kill();B.p.kill();process.exitCode=1;}finally{clearTimeout(timeout);}
})();
