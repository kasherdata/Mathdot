"use strict";
const cp=require("node:child_process"),path=require("node:path"),readline=require("node:readline"),assert=require("node:assert/strict");
const engine=process.argv[2];if(!engine||!path.isAbsolute(engine))throw Error("Pass trusted absolute native Mathdot executable");
let checks=0;
const check=(x,label)=>{assert.ok(x,"check "+(++checks)+": "+label)};
function client(ui){
 const child=cp.spawn(process.execPath,[path.join(__dirname,"mathdot_playtest_adapter.cjs"),engine,...(ui?["--allow-ui-snapshot"]:[])],{stdio:["pipe","pipe","inherit"],windowsHide:true});
 let id=0,pending=new Map();
 readline.createInterface({input:child.stdout}).on("line",line=>{const r=JSON.parse(line),p=pending.get(r.id);if(p){pending.delete(r.id);clearTimeout(p.timer);p.resolve(r)}});
 child.on("exit",()=>{for(const p of pending.values()){clearTimeout(p.timer);p.reject(Error("adapter exited"))}pending.clear()});
 function req(method,params={}){const n=++id;return new Promise((resolve,reject)=>{const timer=setTimeout(()=>{pending.delete(n);reject(Error("RPC timeout"))},120000);pending.set(n,{resolve,reject,timer});child.stdin.write(JSON.stringify({jsonrpc:"2.0",id:n,method,params})+"\n")})}
 async function init(){const r=await req("initialize",{protocolVersion:"2025-11-25",capabilities:{},clientInfo:{name:"ui-snapshot-test",version:"1"}});assert.equal(r.result.protocolVersion,"2025-11-25");child.stdin.write(JSON.stringify({jsonrpc:"2.0",method:"notifications/initialized",params:{}})+"\n")}
 async function call(name,args={}){const r=await req("tools/call",{name,arguments:args});if(r.error||r.result.isError)return {rejected:true};return JSON.parse(r.result.content[0].text)}
 return {child,req,init,call};
}
const a=client(true),b=client(true),legacy=client(false);
const read=(c,revision,session)=>c.call("get_fixture_ui_snapshot",{revision,session});
function ui(x,score,tick){
 return !x.rejected&&x.scope==="disposable_fixture_ui"&&x.tick===tick&&x.ui?.availability==="available"&&x.ui.tick===tick&&Number.isInteger(x.ui.frame)&&x.ui.image_availability==="unavailable_headless"&&JSON.stringify(x.ui.viewport_size)==="[640,360]"&&x.ui.items.length===3&&x.ui.items[0].id==="score"&&x.ui.items[0].text==="Score: "+score+" / 1"&&x.ui.items[0].visible&&x.ui.items[1].text===(score?"Token collected":"Collect the token")&&x.ui.items[2].id==="claimed_status"&&x.ui.items[2].visible===Boolean(score)&&x.ui.items[2].disabled===true&&JSON.stringify(x.ui.items.map(i=>i.bounds))==="[[16,12,200,28],[16,44,280,28],[16,76,200,36]]";
}
async function main(){
 await Promise.all([a.init(),b.init(),legacy.init()]);
 const [la,lb,ll]=await Promise.all([a.req("tools/list"),b.req("tools/list"),legacy.req("tools/list")]);
 check(la.result.tools.length===9&&lb.result.tools.length===9&&ll.result.tools.length===8&&!ll.result.tools.some(t=>t.name==="get_fixture_ui_snapshot"),"trusted opt-in adds exactly one tool; previous catalogue unchanged");
 const tool=la.result.tools.find(t=>t.name==="get_fixture_ui_snapshot");
 check(tool.annotations.readOnlyHint&&tool.inputSchema.additionalProperties===false&&JSON.stringify(tool.inputSchema.required)==='["revision","session"]',"read-only exact schema");
 const ra=await a.call("get_fixture_state"),rb=await b.call("get_fixture_state");
 check((await read(a,ra.revision,"0".repeat(32))).rejected,"no active session refused");
 check((await legacy.call("get_fixture_ui_snapshot",{revision:ra.revision,session:"0".repeat(32)})).rejected,"unadvertised default route refused");
 const [sa,sb]=await Promise.all([a.call("start_fixture_live",{revision:ra.revision,visual:true}),b.call("start_fixture_live",{revision:rb.revision})]);
 check(sa.tick===0&&sb.tick===0&&sa.session!==sb.session,"two isolated actual game sessions");
 const [ua,ub]=await Promise.all([read(a,ra.revision,sa.session),read(b,rb.revision,sb.session)]);
 check(ui(ua,0,0)&&ui(ub,0,0),"actual native labels, hidden disabled status button and bounds in headless UI");
 check(ua.state_hash===sa.state_hash&&ua.revision===ra.revision&&ua.completed_seq===0,"UI identity bound to published state");
 check((await read(a,rb.revision,sb.session)).rejected,"other owned session refused");
 check((await read(a,"0".repeat(64),sa.session)).rejected,"stale revision refused");
 check((await a.call("get_fixture_ui_snapshot",{revision:ra.revision,session:sa.session,node:"score"})).rejected,"arbitrary control rejected");
 check((await a.call("get_fixture_ui_snapshot",{revision:ra.revision,session:sa.session,path:"res://game.tscn"})).rejected,"arbitrary path rejected");
 const again=await read(a,ra.revision,sa.session);
 check(ui(again,0,0)&&again.completed_seq===0&&again.state_hash===ua.state_hash&&again.ui.frame>=ua.ui.frame,"read leaves state/sequence unchanged");
 const captured=await a.req("tools/call",{name:"capture_fixture_live",arguments:{revision:ra.revision,session:sa.session,seq:1}});
 const cap=JSON.parse(captured.result.content[0].text);
 check(!captured.result.isError&&captured.result.content.length===1&&cap.last_capture.status==="unavailable_headless"&&cap.tick===0&&cap.state_hash===ua.state_hash,"headless capture returns no pixels and no state change");
 const afterCap=await read(a,ra.revision,sa.session);
 check(ui(afterCap,0,0)&&afterCap.completed_seq===1&&afterCap.state_hash===ua.state_hash,"same UI state after refused pixel capture");
 const step=await a.call("step_fixture_live",{revision:ra.revision,session:sa.session,seq:2,action:"right",ticks:30});
 const blocked=await read(a,ra.revision,sa.session);
 check(step.tick===30&&step.observation.wall_contacts>0&&ui(blocked,0,30)&&blocked.state_hash===step.state_hash,"wall blocks pickup; UI agrees with actual numeric score");
 const stopped=await a.call("stop_fixture_live",{session:sa.session,seq:3});
 check(stopped.exited&&stopped.tick===30&&(await read(a,ra.revision,sa.session)).rejected,"stopped UI refused");
 const edit=await a.call("edit_fixture_pickup",{revision:ra.revision,expected_x:50,new_x:20});
 check(edit.committed&&edit.saved&&edit.revision!==ra.revision,"owned native pickup edit/save");
 const next=await a.call("start_fixture_live",{revision:edit.revision});
 check(next.session!==sa.session&&ui(await read(a,edit.revision,next.session),0,0),"fresh UI resets on newly loaded revision");
 check((await read(a,ra.revision,sa.session)).rejected,"stale session/revision refused after restart");
 const hit=await a.call("step_fixture_live",{revision:edit.revision,session:next.session,seq:1,action:"right",ticks:30});
 const collected=await read(a,edit.revision,next.session);
 check(hit.observation.score===1&&ui(collected,1,30)&&collected.state_hash===hit.state_hash,"actual collected score changes labels and status visibility consistently");
 const still=await read(b,rb.revision,sb.session);
 check(ui(still,0,0)&&still.state_hash===ub.state_hash,"other native fixture UI unchanged");
 const done=await Promise.all([a.call("stop_fixture_live",{session:next.session,seq:2}),b.call("stop_fixture_live",{session:sb.session,seq:1})]);
 check(done.every(x=>x.exited)&&done[0].tick===30&&done[1].tick===0,"both own native processes stopped");
 console.log("UI_SNAPSHOT_NATIVE_CHECKS="+checks+" PASS");
}
main().catch(e=>{console.error(e.message);process.exitCode=1}).finally(()=>{a.child.stdin.end();b.child.stdin.end();legacy.child.stdin.end()});
