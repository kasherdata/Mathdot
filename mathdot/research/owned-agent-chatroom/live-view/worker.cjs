"use strict";
const assert=require("node:assert/strict"),readline=require("node:readline");
const role=process.argv[2];assert.ok(["art","logic"].includes(role)&&process.argv.length===3);
let pending=null,serial=0;
const rl=readline.createInterface({input:process.stdin,crlfDelay:Infinity});
function rpc(method,params){return new Promise((resolve,reject)=>{assert.equal(pending,null);const id="rpc"+(++serial);pending={id,resolve,reject};process.stdout.write(JSON.stringify({jsonrpc:"2.0",id,method,params})+"\n")})}
rl.on("line",line=>{let r=JSON.parse(line);assert.ok(pending&&pending.id===r.id&&r.jsonrpc==="2.0");let p=pending;pending=null;p.resolve(r)});
rl.on("close",()=>{if(pending){pending.reject(Error("premature owner close"));pending=null}});
async function tool(name,args){let r=await rpc("tools/call",{name,arguments:args});assert.ok(r.result&&!r.error);return JSON.parse(r.result.content[0].text)}
async function run(){
 let init=await rpc("initialize",{protocolVersion:"2025-06-18",capabilities:{},clientInfo:{name:"fixture-"+role,version:"0_1"}});assert.equal(init.result.protocolVersion,"2025-06-18");
 process.stdout.write(JSON.stringify({jsonrpc:"2.0",method:"notifications/initialized"})+"\n");
 let list=await rpc("tools/list",{});assert.deepEqual(list.result.tools.map(t=>t.name),["owned_chat_post","owned_chat_read","owned_chat_status"]);
 let first=await tool("owned_chat_post",{request:"m1",kind:"status",text:role+" started."});assert.ok(first.ok&&!first.duplicate);
 let second=await tool("owned_chat_post",{request:"m2",kind:"progress",text:role+" completed."});assert.ok(second.ok&&!second.duplicate);
 let retry=await tool("owned_chat_post",{request:"m2",kind:"progress",text:role+" completed."});assert.ok(retry.ok&&retry.duplicate&&retry.seq===second.seq);
 let page=await tool("owned_chat_read",{after:0,limit:16});assert.ok(page.ok&&page.rows.length>=2&&page.rows.some(x=>x.member===role));
 rl.close();process.stdin.destroy();
}
run().catch(e=>{console.error(e.message);process.exitCode=1;rl.close();process.stdin.destroy()});
