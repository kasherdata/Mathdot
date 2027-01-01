"use strict";
// Trusted launcher owns this new synthetic directory; never a client-supplied path.
const fs=require("node:fs"),path=require("node:path"),os=require("node:os"),assert=require("node:assert/strict");
const {createRoom}=require("./room.cjs");
const dir=fs.mkdtempSync(path.join(os.tmpdir(),"mathdot-chat-fixture-"));
const file=path.join(dir,"room.jsonl"),transcript=path.join(dir,"transcript.txt");
const cfg={enabled:true,project:"synthetic",session:"fixed",members:["art","logic","qa"],resources:["arena"]};
let fd=fs.openSync(file,"wx",0o600);
function write(row){let line=Buffer.from(JSON.stringify(row)+"\n","utf8"),i=0;while(i<line.length){const n=fs.writeSync(fd,line,i,line.length-i);if(n<=0)throw Error("incomplete append");i+=n}fs.fsyncSync(fd)}
function read(){if(fs.statSync(file).size>4*1024*1024)throw Error("oversize");let raw=fs.readFileSync(file,"utf8");if(!raw.endsWith("\n"))throw Error("torn record");let rows=raw.slice(0,-1).split("\n").map(JSON.parse);assert.deepEqual(rows.shift(),cfg);return rows}
write(cfg);
let room=createRoom(cfg,[],write),a=room.connect("art"),b=room.connect("logic"),qa=room.connect("qa");
assert.equal(a.post({request:"a1",kind:"status",text:"Arena layout ready."}).seq,1);
assert.equal(b.post({request:"b1",kind:"question",text:"May I claim arena?"}).seq,2);
assert.equal(qa.post({request:"q1",kind:"decision",text:"Review geometry first."}).seq,3);
assert.equal(b.post({request:"b2",kind:"claim",resource:"arena",expectedRevision:0}).seq,4);fs.closeSync(fd);
let saved=read();fd=fs.openSync(file,"a");room=createRoom(cfg,saved,write);b=room.connect("logic");
assert.equal(b.post({request:"b2",kind:"claim",resource:"arena",expectedRevision:0}).duplicate,true);
assert.equal(b.post({request:"b3",kind:"release",resource:"arena",expectedRevision:1}).seq,5);
assert.equal(room.connect("art").read(4).rows[0].member,"logic");
fs.writeFileSync(transcript,room.transcript()+"\n",{flag:"wx",mode:0o600});fs.closeSync(fd);
assert.equal(read().length,5);
assert.ok(fs.readFileSync(transcript,"utf8").includes("[qa/decision]"));
fd=fs.openSync(file,"a");fs.writeSync(fd,"{");fs.fsyncSync(fd);fs.closeSync(fd);
assert.throws(read,/torn record/);
// Test data only, retained for local inspection. No real project or private chat data.
console.log(JSON.stringify({ok:true,checks:10,scope:"single-writer durable synthetic local fixture"}));
