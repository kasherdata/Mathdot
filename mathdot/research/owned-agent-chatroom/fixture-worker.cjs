"use strict";
// Trusted synthetic fixture child. No member/path may be supplied by a caller.
// Launcher builds this fixed role/phase command line and binds the pipe independently.
const assert=require("node:assert/strict"),readline=require("node:readline");
const role=process.argv[2],phase=process.argv[3];
assert.ok(["art","logic","qa"].includes(role)&&["initial","restart"].includes(phase)&&process.argv.length===4);
let pending=null,serial=0;
const rl=readline.createInterface({input:process.stdin,crlfDelay:Infinity});
function call(op,args){return new Promise((resolve,reject)=>{assert.equal(pending,null);const id="rpc"+(++serial);pending={id,resolve,reject};process.stdout.write(JSON.stringify({id,op,args})+"\n")})}
rl.on("line",line=>{let r=JSON.parse(line);assert.ok(pending&&pending.id===r.id&&r.result);let p=pending;pending=null;p.resolve(r.result)});
rl.on("close",()=>{if(pending){pending.reject(Error("premature owner close"));pending=null}});
async function run(){
 const message={request:"msg",kind:"status",text:"Synthetic "+role+" ready."};
 if(phase==="initial"){
  const first=await call("post",message);assert.equal(first.ok,true);assert.equal(first.duplicate,false);
  const claim=await call("claim",{request:"claim",resource:"arena",expectedRevision:0});
  assert.ok(claim.ok===true||claim.reason==="stale_or_unowned");
  const retry=await call("post",message);assert.equal(retry.ok,true);assert.equal(retry.duplicate,true);assert.equal(retry.seq,first.seq);
  const malformed=await call("post",{...message,member:"spoof"});assert.equal(malformed.reason,"schema");
 }else{
  const retry=await call("post",message);assert.equal(retry.ok,true);assert.equal(retry.duplicate,true);
  const state=await call("status",{});assert.equal(state.ok,true);
  if(state.resources.arena.owner===role){const rel=await call("release",{request:"release",resource:"arena",expectedRevision:1});assert.equal(rel.ok,true);}
  const stale=await call("claim",{request:"stale",resource:"arena",expectedRevision:0});assert.equal(stale.reason,"stale_or_unowned");
 }
 const read=await call("read",{after:0,limit:64});assert.equal(read.ok,true);assert.ok(read.rows.length>=4);
 rl.close();process.stdin.destroy();
}
run().catch(e=>{console.error(e.message);process.exitCode=1;rl.close();process.stdin.destroy()});
