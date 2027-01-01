"use strict";
// Trusted operator-only end-to-end acceptance runner; not an MCP tool or service.
// It launches the pinned fixed stdio host and one fixed game runner, never accepts
// a project/artifact path from an RPC request or response.
const fs=require("node:fs"),path=require("node:path"),os=require("node:os"),cp=require("node:child_process"),rl=require("node:readline"),crypto=require("node:crypto"),assert=require("node:assert/strict");
const engine=process.argv[2],server=process.argv[3];
if(process.argv.length!==4||!path.isAbsolute(engine||"")||!path.isAbsolute(server||"")||path.basename(server)!=="server.cjs"||!fs.statSync(engine).isFile()||!fs.statSync(server).isFile())throw Error("Pass the trusted exact reviewed editor and owned-scene stdio server.cjs");
const descriptors=JSON.parse(fs.readFileSync(path.join(__dirname,"expected_entries.json"),"utf8"));
assert.equal(descriptors.length,16);
const owned=fs.mkdtempSync(path.join(os.tmpdir(),"mathdot-owned-coin-acceptance-"));
const hostTemp=path.join(owned,"host-temp"),runtime=path.join(owned,"runtime"),evidence=path.join(owned,"evidence");
for(const d of [hostTemp,runtime,evidence])fs.mkdirSync(d);
const sha=b=>crypto.createHash("sha256").update(b).digest("hex");
const fileSha=p=>sha(fs.readFileSync(p));
function profile(label,temp){
 const base=path.join(owned,label);fs.mkdirSync(base);
 const env={...process.env,TEMP:temp,TMP:temp,TMPDIR:temp};
 for(const [k,n] of [["APPDATA","appdata"],["LOCALAPPDATA","localappdata"],["XDG_CONFIG_HOME","config"],["XDG_DATA_HOME","data"],["XDG_CACHE_HOME","cache"]]){const d=path.join(base,n);fs.mkdirSync(d);env[k]=d;}
 return env;
}
let log=[],serial=0,stderr="",closed=false;
const scrub=x=>JSON.parse(JSON.stringify(x,(k,v)=>["token","session","owner_id","project_id"].includes(k)&&typeof v==="string"?"[OWNED_ID]":v));
const record=(name,data)=>{log.push({utc:new Date().toISOString(),name,data:scrub(data)});};
const child=cp.spawn(process.execPath,[server,"--trusted-fixture",engine],{env:profile("host-profile",hostTemp),stdio:["pipe","pipe","pipe"],windowsHide:true});
let pending=new Map();
child.stderr.on("data",b=>stderr+=b.toString());
rl.createInterface({input:child.stdout}).on("line",line=>{try{const x=JSON.parse(line),p=pending.get(x.id);if(p){pending.delete(x.id);clearTimeout(p.timer);p.resolve(x);}}catch(e){record("protocol_parse_failure",String(e));}});
const ended=new Promise(resolve=>child.on("close",code=>{closed=true;for(const p of pending.values()){clearTimeout(p.timer);p.reject(Error("host closed"));}pending.clear();resolve(code);}));
function req(method,params={}){
 if(closed)return Promise.reject(Error("host closed"));
 const id=++serial;
 return new Promise((resolve,reject)=>{const timer=setTimeout(()=>{pending.delete(id);reject(Error("MCP request deadline"))},90000);pending.set(id,{resolve,reject,timer});child.stdin.write(JSON.stringify({jsonrpc:"2.0",id,method,params})+"\n")});
}
async function call(name,args={}){
 const r=await req("tools/call",{name,arguments:args});record(name,{arguments:args,response:r});
 if(r.error||r.result?.isError||r.result?.content?.length!==1||r.result.content[0].type!=="text")throw Error("Advertised owned tool did not return successful typed result: "+name);
 const v=JSON.parse(r.result.content[0].text);
 assert.equal(v.ok,true,name+" native operation refused");
 return v;
}
function equal(a,b){
 if(typeof a==="number"&&typeof b==="number")return Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a-b)<=1e-6;
 if(Array.isArray(a)||Array.isArray(b))return Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((x,i)=>equal(x,b[i]));
 if(a&&b&&typeof a==="object"&&typeof b==="object"){const ak=Object.keys(a).sort(),bk=Object.keys(b).sort();return JSON.stringify(ak)===JSON.stringify(bk)&&ak.every(k=>equal(a[k],b[k]));}
 return a===b;
}
function safeDir(p){const s=fs.lstatSync(p);assert(s.isDirectory()&&!s.isSymbolicLink(),"owned directory");}
function safeFile(p){const s=fs.lstatSync(p);assert(s.isFile()&&!s.isSymbolicLink()&&s.size>0&&s.size<=262144,"fixed scene artifact");}
function sourceHandoff(receipt){
 // No artifact pathname from RPC. Start with our own freshly created host TEMP,
 // then require exactly one trusted host prefix and the fixed child/filename.
 const list=fs.readdirSync(hostTemp,{withFileTypes:true});
 assert.equal(list.length,1,"host-temp contains exactly one owned workspace");
 assert(list[0].isDirectory()&&list[0].name.startsWith("mathdot-owned-stdio-"),"fixed host prefix");
 const ownHost=path.join(hostTemp,list[0].name),project=path.join(ownHost,"project"),file=path.join(project,"mathdot_owned_scene.tscn");
 safeDir(ownHost);safeDir(project);safeFile(file);
 assert.equal(fileSha(file),receipt.disk_sha256,"native terminal receipt matches actual saved scene bytes");
 const raw=fs.readFileSync(file,"utf8");
 assert(!/\[(?:ext_resource|sub_resource|connection)\b|\bscript\s*=|\binstance\s*=|\bgroups\s*=/i.test(raw),"resource-free saved geometry only");
 const copied=path.join(runtime,"mathdot_owned_scene.tscn");
 fs.copyFileSync(file,copied,fs.constants.COPYFILE_EXCL);
 assert.equal(fileSha(copied),receipt.disk_sha256);
 for(const n of ["project.godot","main.tscn","coin_controller.gd","test.gd"])fs.copyFileSync(path.join(__dirname,"runtime-template",n),path.join(runtime,n),fs.constants.COPYFILE_EXCL);
 fs.copyFileSync(path.join(__dirname,"expected_entries.json"),path.join(runtime,"expected_entries.json"),fs.constants.COPYFILE_EXCL);
 fs.writeFileSync(path.join(runtime,"trusted_receipt.json"),JSON.stringify({schema:1,scene_sha256:receipt.disk_sha256,saved_nodes:receipt.readback_nodes-1})+"\n",{flag:"wx"});
 return {file,copied};
}
async function main(){
 const init=await req("initialize",{protocolVersion:"2025-06-18",capabilities:{},clientInfo:{name:"owned-coin-acceptance",version:"1"}});record("initialize",init);
 assert.equal(init.result?.protocolVersion,"2025-06-18");
 child.stdin.write(JSON.stringify({jsonrpc:"2.0",method:"notifications/initialized",params:{}})+"\n");
 const catalog=await req("tools/list",{});record("tools/list",catalog);
 assert.deepEqual(catalog.result.tools.map(t=>t.name).sort(),["owned_scene_status","owned_scene_begin","owned_scene_capture","owned_scene_apply","owned_scene_undo","owned_scene_save","owned_scene_discard"].sort());
 const status=await call("owned_scene_status");
 assert.equal(status.revision,0);
 const begun=await call("owned_scene_begin",{expected_revision:0});
 assert.equal(begun.phase,"blank");assert.equal(begun.revision,1);
 const applied=await call("owned_scene_apply",{expected_revision:begun.revision,entries:descriptors});
 assert.equal(applied.phase,"applied");assert.equal(applied.revision,2);assert(equal(applied.entries,descriptors),"native typed apply readback matches requested descriptors");
 const captured=await call("owned_scene_capture",{expected_revision:applied.revision});
 assert.equal(captured.revision,applied.revision);assert.equal(captured.live_verified,true);assert(equal(captured.entries,descriptors),"live native capture");
 const saved=await call("owned_scene_save",{expected_revision:applied.revision});
 assert.equal(saved.phase,"saved");assert.equal(saved.saved,true);assert.equal(saved.terminal,true);assert.equal(saved.readback_nodes,17);assert(/^[0-9a-f]{64}$/.test(saved.disk_sha256));assert.notEqual(saved.disk_sha256,begun.disk_sha256);
 child.stdin.end();
 let closeTimer;const rc=await Promise.race([ended,new Promise((_,reject)=>{closeTimer=setTimeout(()=>reject(Error("host close deadline")),25000)})]).finally(()=>clearTimeout(closeTimer));assert.equal(rc,0,"trusted stdio host must close cleanly");
 const closeLines=stderr.split(/\r?\n/).filter(x=>x.startsWith("OWNED_STDIO_FIXTURE_RESULT="));assert.equal(closeLines.length,1);
 const closeReceipt=JSON.parse(closeLines[0].slice("OWNED_STDIO_FIXTURE_RESULT=".length));assert(closeReceipt.ok&&closeReceipt.exit===0&&closeReceipt.clean&&closeReceipt.configUnchanged&&closeReceipt.copiesUnchanged&&closeReceipt.diskMatches&&closeReceipt.changedScene&&!closeReceipt.uncertain,"host independently verified terminal disk/source/native close");
 record("host_close",closeReceipt);
 record("native_authoring_terminal",{saved_nodes:saved.readback_nodes,disk_sha256:saved.disk_sha256,host_exit:rc});
 const files=sourceHandoff(saved);
 let previous=null,checks=0;
 for(let i=0;i<2;i++){
  const temp=path.join(owned,"run-temp-"+i);fs.mkdirSync(temp);
  const r=cp.spawnSync(engine,["--headless","--path",runtime,"--fixed-fps","60","--script","res://test.gd"],{cwd:runtime,env:profile("run-profile-"+i,temp),encoding:"utf8",timeout:30000,maxBuffer:1024*1024,windowsHide:true});
  const output=(r.stdout||"")+(r.stderr||"");
  fs.writeFileSync(path.join(evidence,"game-"+i+".log"),output);
  assert(!r.error&&!r.signal&&r.status===0&&!/^\s*(?:SCRIPT ERROR:|SHADER ERROR:|ERROR:)/m.test(output),"native game acceptance failed; preserve log");
  const marker=output.split(/\r?\n/).filter(x=>x.startsWith("OWNED_COIN_RESULT="));
  assert.equal(marker.length,1);
  const summary=JSON.parse(marker[0].slice("OWNED_COIN_RESULT=".length));
  assert(summary.passes&&summary.failures.length===0&&summary.checks>=20&&summary.source_sha===saved.disk_sha256);
  checks=summary.checks;
  const trace=output.split(/\r?\n/).filter(x=>x.startsWith("OWNED_COIN_STATE="));
  assert.equal(trace.length,summary.trace_count);
  if(previous!==null)assert.deepEqual(trace,previous,"exact same-build deterministic trace");
  previous=trace;
  assert.equal(fileSha(files.file),saved.disk_sha256);
  assert.equal(fileSha(files.copied),saved.disk_sha256);
 }
 console.log("OWNED_COIN_ACCEPTANCE="+JSON.stringify({mcp_authored_descriptors:16,native_save_nodes:17,receipt_sha:saved.disk_sha256,game_checks_per_run:checks,repeats:2,repeat_trace_exact:true,controller_authorship:"trusted_source",gameplay_runtime:"trusted_local_fallback"}));
}
main().catch(e=>{console.error(e.message);process.exitCode=1}).finally(async()=>{
 if(!closed){child.stdin.end();let timer;await Promise.race([ended,new Promise(r=>{timer=setTimeout(r,15000)})]).finally(()=>clearTimeout(timer));if(!closed)child.kill();}
 fs.writeFileSync(path.join(evidence,"authoring.json"),JSON.stringify(log,null,2)+"\n");
 fs.writeFileSync(path.join(evidence,"host-stderr.log"),stderr);
 console.log("Trusted local owned evidence directory: "+evidence);
});
