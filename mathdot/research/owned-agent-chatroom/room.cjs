// Local trusted fixture only. Messages are inert data, never actions.
"use strict";
const MAX=512,LIMIT=64,KINDS=["text","status","question","answer","decision","progress"];
const id=x=>typeof x==="string"&&/^[a-zA-Z0-9_-]{1,40}$/.test(x);
const exact=(x,keys)=>x&&typeof x==="object"&&!Array.isArray(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const clean=x=>typeof x==="string"&&x.length>=1&&x.length<=1000&&!/[\x00-\x1f\x7f-\x9f\u061c\u200e\u200f\u2028-\u202e\u2066-\u2069\ufeff]/u.test(x)&&!/[\ud800-\udfff]/u.test(x);
const clone=x=>JSON.parse(JSON.stringify(x));
function createRoom(cfg,history=[],persist=()=>{}){
 if(!exact(cfg,["enabled","project","session","members","resources"])||typeof cfg.enabled!=="boolean"||!id(cfg.project)||!id(cfg.session)||!Array.isArray(cfg.members)||cfg.members.length<1||cfg.members.length>16||cfg.members.some(x=>!id(x))||new Set(cfg.members).size!==cfg.members.length||!Array.isArray(cfg.resources)||cfg.resources.length>32||cfg.resources.some(x=>!id(x))||new Set(cfg.resources).size!==cfg.resources.length||!Array.isArray(history)||history.length>MAX||typeof persist!=="function")throw Error("invalid fixed configuration");
 cfg=clone(cfg);let log=[],claims=new Map(cfg.resources.map(x=>[x,{owner:null,revision:0}])),seen=new Map,uncertain=false;
 const no=reason=>({ok:false,reason});
 function normalize(member,r){
  if(!cfg.members.includes(member)||!id(r?.request))return null;
  if(exact(r,["request","kind","text"])&&KINDS.includes(r.kind)&&clean(r.text))return {request:r.request,kind:r.kind,text:r.text};
  if(exact(r,["request","kind","resource","expectedRevision"])&&["claim","release"].includes(r.kind)&&claims.has(r.resource)&&Number.isSafeInteger(r.expectedRevision)&&r.expectedRevision>=0)return {request:r.request,kind:r.kind,resource:r.resource,expectedRevision:r.expectedRevision};
  return null;
 }
 function append(member,r,replay){
  if(!cfg.enabled)return no("disabled");
  if(uncertain)return no("persistence_uncertain");
  let op=normalize(member,r);if(!op)return no("invalid");
  let key=member+":"+op.request,prior=seen.get(key);
  if(prior)return JSON.stringify(prior.op)===JSON.stringify(op)?{ok:true,duplicate:true,seq:prior.seq}:no("request_conflict");
  if(log.length>=MAX)return no("full");
  let c=claims.get(op.resource);
  if(c&&(op.expectedRevision!==c.revision||(op.kind==="claim"?c.owner!==null:c.owner!==member)))return no("stale_or_unowned");
  let row={project:cfg.project,session:cfg.session,seq:log.length+1,member,op};
  if(!replay){try{persist(clone(row))}catch{return uncertain=true,no("persistence_uncertain")}}
  log.push(row);seen.set(key,{op,seq:row.seq});
  if(c){c.owner=op.kind==="claim"?member:null;c.revision++}
  return {ok:true,duplicate:false,seq:row.seq};
 }
 for(const row of history){
  if(!exact(row,["project","session","seq","member","op"])||row.project!==cfg.project||row.session!==cfg.session||row.seq!==log.length+1)throw Error("wrong room or sequence");
  const q=append(row.member,row.op,true);if(!q.ok||q.duplicate)throw Error("invalid replay");
 }
 function read(after=0,limit=LIMIT){
  if(!cfg.enabled)return no("disabled");
  if(uncertain)return no("persistence_uncertain");
  if(!Number.isSafeInteger(after)||after<0||after>log.length||!Number.isSafeInteger(limit)||limit<1||limit>LIMIT)return no("cursor");
  const rows=log.slice(after,after+limit);return {ok:true,rows:clone(rows),cursor:after+rows.length,more:after+rows.length<log.length};
 }
 function state(){if(!cfg.enabled)return no("disabled");if(uncertain)return no("persistence_uncertain");return {ok:true,resources:clone(Object.fromEntries(claims)),seq:log.length};}
 function connect(member){if(!cfg.members.includes(member))throw Error("unknown member");return Object.freeze({post:r=>append(member,r,false),read,state})}
 // Only the owner/trusted host receives this handle. Plain text: no HTML or Markdown.
 function transcript(){if(!cfg.enabled)return "CHAT DISABLED";if(uncertain)return "CHAT STATE UNCERTAIN - RESTART AND VALIDATE";return log.map(row=>{let op=row.op;return row.seq+" ["+row.member+"/"+op.kind+"] "+(op.text??(op.resource+" rev "+op.expectedRevision));}).join("\n")}
 return Object.freeze({connect,transcript});
}
module.exports={createRoom};
