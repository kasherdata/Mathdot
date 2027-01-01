"use strict";
const cp=require("node:child_process"),readline=require("node:readline"),fs=require("node:fs");
const path=require("node:path"),assert=require("node:assert/strict"),crypto=require("node:crypto");
const host=process.argv[2],engine=process.argv[3],out=process.argv[4];
const child=cp.spawn(process.execPath,[host,engine],{stdio:["pipe","pipe","inherit"],windowsHide:true});
let id=0,pending=new Map(),trace=[],summary={};
const stamp=()=>new Date().toISOString();
const redact=x=>JSON.parse(JSON.stringify(x,(k,v)=>["session","revision","previous_revision","token"].includes(k)&&typeof v==="string"?"<redacted>":v));
readline.createInterface({input:child.stdout}).on("line",line=>{let r=JSON.parse(line),p=pending.get(r.id);if(p){pending.delete(r.id);clearTimeout(p.timer);p.resolve(r);}});
child.on("exit",()=>{for(let p of pending.values()){clearTimeout(p.timer);p.reject(Error("adapter exited"));}pending.clear();});
function req(method,params={}){let n=++id;return new Promise((resolve,reject)=>{let timer=setTimeout(()=>{pending.delete(n);reject(Error("RPC timeout"));},120000);pending.set(n,{resolve:r=>{trace.push({time:stamp(),method,request:redact(params),response:redact(r)});resolve(r);},reject,timer});child.stdin.write(JSON.stringify({jsonrpc:"2.0",id:n,method,params})+"\n");});}
function note(method){child.stdin.write(JSON.stringify({jsonrpc:"2.0",method})+"\n");}
async function call(name,args={}){let r=await req("tools/call",{name,arguments:args});if(r.error||r.result.isError)return {rejected:true};return JSON.parse(r.result.content[0].text);}
const steps=[{action:"right",ticks:30},{action:"left",ticks:5},{action:"idle",ticks:4}];
async function main(){
 let h=await req("initialize",{protocolVersion:"2025-11-25",capabilities:{},clientInfo:{name:"coin-corridor-challenge",version:"1"}});
 assert.equal(h.result.protocolVersion,"2025-11-25");note("notifications/initialized");
 const catalog=(await req("tools/list")).result.tools;
 summary.catalog=catalog.map(t=>({name:t.name,description:t.description,inputSchema:t.inputSchema}));
 summary.first_blocker={time:stamp(),expected:"Create or select disposable original project, author menu/player/three coins/gate/hazard, wire state transitions and input",actual:"Only eight fixed fixture tools advertised; no project creation, scene creation, node creation, script authoring, arbitrary game play or event wiring",workaround:"Ordinary local source workflow after MCP component demonstration; not attributed to MCP"};
 let s=await call("get_fixture_state");
 assert.ok(s.available&&s.pickup_x===50);
 let red=await call("run_fixture_plan",{revision:s.revision,steps,assert_pickup:true});
 assert.ok(!red.passed&&red.failures[0]==="pickup_reachable_once"&&red.observations[0].wall_contacts>0);
 let edit=await call("edit_fixture_pickup",{revision:s.revision,expected_x:50,new_x:20});
 assert.ok(edit.committed&&edit.saved&&edit.pickup_x===20&&edit.revision!==s.revision);
 let green=await call("run_fixture_plan",{revision:edit.revision,steps,assert_pickup:true});
 let replay=await call("run_fixture_plan",{revision:edit.revision,steps,assert_pickup:true});
 assert.ok(green.passed&&replay.passed&&green.observations.every(o=>o.score===1));
 assert.deepEqual(green.observations,replay.observations);
 assert.ok(green.observations.every((o,i)=>o.x===red.observations[i].x&&o.y===red.observations[i].y&&o.wall_contacts===red.observations[i].wall_contacts));
 summary.component_proof={red:red.observations,green:green.observations,replay_identical:true,edit_saved:edit.saved,original_game_authored_through_mcp:false};
 summary.ok=true;
}
main().catch(e=>{summary.ok=false;summary.error=String(e.message);process.exitCode=1;}).finally(()=>{fs.writeFileSync(out,JSON.stringify({summary,trace},null,2));console.log(JSON.stringify(summary,null,2));child.stdin.end();});
