"use strict";
// Test-only consolidation: existing read-only MCP session plus a structural
// proposal validator. Never dispatches to editor methods, writes, or processes.
const {session: observerSession}=require("./observer.cjs");
const object=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
const exact=(x,k)=>object(x)&&Object.keys(x).length===k.length&&k.every(j=>Object.hasOwn(x,j));
const id=x=>typeof x==="string"&&/^[0-9]{1,20}$/.test(x);
const token=x=>typeof x==="string"&&/^[a-f0-9]{32}$/.test(x);
const position=x=>Array.isArray(x)&&x.length===2&&x.every(v=>typeof v==="number"&&Number.isFinite(v)&&Math.abs(v)<=100000);
const same=(a,b)=>position(a)&&position(b)&&a[0]===b[0]&&a[1]===b[1];
const name=x=>typeof x==="string"&&/^Probe_[A-Za-z0-9_]{1,34}$/.test(x);
const hint={readOnlyHint:true,destructiveHint:false,idempotentHint:true,openWorldHint:false};
const S={id:{type:"string",pattern:"^[0-9]{1,20}$"},position:{type:"array",minItems:2,maxItems:2,items:{type:"number",minimum:-100000,maximum:100000}}};
const schemas=[
 {op:"set_position",fields:{id:S.id,expected:S.position,position:S.position}},
 {op:"create_node2d",fields:{parent:S.id,name:{type:"string",pattern:"^Probe_[A-Za-z0-9_]{1,34}$"},position:S.position}},
 {op:"remove_leaf",fields:{id:S.id,expected_parent:S.id,expected_position:S.position}},
 {op:"reparent_leaf",fields:{id:S.id,expected_parent:S.id,expected_position:S.position,parent:S.id}}
];
const empty={type:"object",additionalProperties:false,properties:{}};
const info={scope:"synthetic_fixture",implementation:"proposal_validation_only",nativeApply:false,revision:"opaque_structural_token_not_observer_epoch",allowedOperations:schemas.map(x=>x.op),maxOperations:16,maxStructuralOperations:1};
const tools=[
 {name:"get_fixture_capabilities",description:"Read fixture proposal capability; no editor command dispatch.",inputSchema:empty,annotations:hint},
 {name:"get_fixture_projection",description:"Read synthetic fixture structural token and projection; not native editor state.",inputSchema:empty,annotations:hint},
 {name:"validate_fixture_scene_edit",description:"Validate one proposal against the synthetic fixture projection; does not apply or save edits.",inputSchema:{type:"object",additionalProperties:false,required:["token","operations"],properties:{token:{type:"string",pattern:"^[a-f0-9]{32}$"},operations:{type:"array",minItems:1,maxItems:16,items:{oneOf:schemas.map(s=>({type:"object",properties:{op:{const:s.op},...s.fields},required:["op",...Object.keys(s.fields)],additionalProperties:false}))}}}},annotations:hint}
];
function validProjection(p) {
 if(!exact(p,["token","nodes"])||!token(p.token)||!Array.isArray(p.nodes)||p.nodes.length<1||p.nodes.length>512)return false;
 const seen=new Map(),names=new Set(),orders=new Set();let root;
 for(const n of p.nodes){
  if(!exact(n,["id","parent","order","name","class","position"])||!id(n.id)||seen.has(n.id)||!Number.isInteger(n.order)||n.order<0||n.order>511||typeof n.name!=="string"||n.name.length>128)return false;
  if(!n.parent){if(root||n.parent!==""||n.class!=="Node"||n.name!=="MathdotSceneFixture"||n.position!==null||n.order!==0)return false;root=n;}
  else{if(!id(n.parent)||n.class!=="Node2D"||!position(n.position))return false;}
  const k=JSON.stringify([n.parent,n.name]),o=JSON.stringify([n.parent,n.order]);if(names.has(k)||orders.has(o))return false;
  names.add(k);orders.add(o);seen.set(n.id,n);
 }
 if(!root)return false;
 for(const n of p.nodes){let x=n,depth=0;while(x.parent){x=seen.get(x.parent);if(!x||++depth>32)return false;}if(x!==root)return false;}
 return true;
}
const fail=(code,index)=>({ok:false,code,...(index===undefined?{}:{operationIndex:index}),applied:false,saved:false});
function validate(p,a) {
 if(!exact(a,["token","operations"])||!token(a.token)||!Array.isArray(a.operations)||a.operations.length<1||a.operations.length>16)return fail("batch_schema");
 if(!validProjection(p))return fail("fixture_unavailable");
 if(a.token!==p.token)return fail("stale_token");
 const rows=new Map(p.nodes.map(n=>[n.id,n])),used=new Set();let structural=null;
 const children=parent=>p.nodes.filter(n=>n.parent===parent);
 for(let i=0;i<a.operations.length;i++){
  const o=a.operations[i],s=object(o)&&schemas.find(s=>s.op===o.op);
  if(!s||!exact(o,["op",...Object.keys(s.fields)])||Object.entries(s.fields).some(([k,v])=>v===S.id?!id(o[k]):v===S.position?!position(o[k]):!name(o[k])))return fail("operation_schema",i);
  if(o.id){if(!rows.has(o.id)||used.has(o.id))return fail("unknown_or_repeated_node",i);used.add(o.id);}
  if(o.op==="set_position"){
   const n=rows.get(o.id);if(n.class!=="Node2D"||!same(n.position,o.expected)||same(n.position,o.position))return fail("position_precondition",i);continue;
  }
  if(structural)return fail("structural_batch_bound",i);
  const old=o.id?rows.get(o.id):null;
  if(o.op==="create_node2d"){
   if(!rows.has(o.parent)||children(o.parent).some(n=>n.name===o.name)||p.nodes.length>=512)return fail("create_precondition",i);
  }else{
   if(old.class!=="Node2D"||children(old.id).length||old.parent!==o.expected_parent||!same(old.position,o.expected_position))return fail("leaf_precondition",i);
   if(o.op==="reparent_leaf"&&(!rows.has(o.parent)||o.parent===old.parent||o.parent===old.id||children(o.parent).some(n=>n.name===old.name)))return fail("reparent_precondition",i);
  }
  if(o.parent){let n=rows.get(o.parent),d=1;while(n.parent){n=rows.get(n.parent);d++;}if(d>32)return fail("depth_bound",i);}
  structural={old:old?.parent,new:o.parent,index:i};
 }
 if(structural&&(used.has(structural.old)||used.has(structural.new)))return fail("structural_parent_conflict",structural.index);
 return {ok:true,code:"proposal_valid",token:p.token,validated:a.operations.length,applied:false,saved:false};
}
function capabilitySession(loadObserver,loadFixture){
 const base=observerSession(loadObserver);
 return q=>{
  if(q?.method==="tools/list"){let r=base(q);if(r?.result?.tools)r.result.tools=[...r.result.tools,...tools];return r;}
  if(q?.method!=="tools/call"||!tools.some(t=>t.name===q?.params?.name))return base(q);
  // Base handles the MCP lifecycle and metadata. No notification side effects.
  const p=q.params;
  if(!object(p)||Object.keys(p).some(k=>!["name","arguments","_meta"].includes(k)))return {jsonrpc:"2.0",id:q.id??null,error:{code:-32602,message:"Unknown parameters"}};
  const gate=base({...q,method:"tools/list",params:Object.hasOwn(p,"_meta")?{_meta:p._meta}:{}});
  if(!gate?.result?.tools)return gate;
  const args=Object.hasOwn(p,"arguments")?p.arguments:{};
  let result;
  if(p.name==="validate_fixture_scene_edit")result=validate(loadFixture(),args);
  else if(!exact(args,[]))result=fail("unexpected_arguments");
  else if(p.name==="get_fixture_capabilities")result=info;
  else{const f=loadFixture();result=validProjection(f)?structuredClone(f):fail("fixture_unavailable");}
  delete gate.result.tools;gate.result.content=[{type:"text",text:JSON.stringify(result)}];if(result.ok===false)gate.result.isError=true;
  return gate;
 };
}
module.exports={capabilitySession,validate,validProjection};
