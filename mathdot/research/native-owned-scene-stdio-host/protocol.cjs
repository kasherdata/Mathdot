"use strict";
const VERSION="2025-06-18", SERVER={name:"mathdot-owned-scene-local-fixture",version:"0.1.0"};
const OPERATIONS=["status","begin","capture","apply","undo","save","discard"];
const KINDS=["group","node2d","node3d","rect2d","control","label","button","color_rect","mesh3d","collision3d","static_body3d","character_body3d","area3d","camera3d","light3d"];
const MAX_ENTRIES=64,MAX_TURN=6.2832;
const prefix="owned_scene_";
const obj=v=>v!==null&&typeof v==="object"&&!Array.isArray(v);
const keys=(v,expected)=>obj(v)&&Object.keys(v).length===expected.length&&expected.every(k=>Object.hasOwn(v,k));
const int=(v,lo,hi)=>Number.isSafeInteger(v)&&v>=lo&&v<=hi;
const vec=(v,n,lo,hi)=>Array.isArray(v)&&v.length===n&&v.every(x=>typeof x==="number"&&Number.isFinite(x)&&x>=lo&&x<=hi);
const BODIES=["static_body3d","character_body3d","area3d"],PLACED=["mesh3d","collision3d",...BODIES,"camera3d","light3d"],PLACED_FREE=PLACED.filter(k=>k!=="collision3d");
const parents={group:["node2d","node3d","rect2d","control","label","button","color_rect",...PLACED_FREE],node2d:["node2d","rect2d"],node3d:["node3d",...PLACED_FREE],...Object.fromEntries(BODIES.map(b=>[b,["node3d","mesh3d","collision3d","camera3d"]])),control:["control","label","button","color_rect"]};
// Sizes are the bounding box, checked as the 32-bit numbers the engine keeps.
function solidValid(d){
 if(!vec(d.size,3,0,100))return false;
 const [x,y,z]=d.size.map(Math.fround),min=Math.fround(0.01);
 if(x<min||z<min)return false;
 if(d.shape==="plane")return d.kind==="mesh3d"&&y===0;
 if(y<min)return false;
 return d.shape==="box"||x===z&&(d.shape==="cylinder"||d.shape==="sphere"&&y===x||d.shape==="capsule"&&y>=x);
}
function shape(kind){
 const k=["kind","name","parent"];
 if(PLACED.includes(kind)){k.push("position","rotation");if(["mesh3d","collision3d"].includes(kind))k.push("shape","size");if(["mesh3d","light3d"].includes(kind))k.push("color");return k}
 if(kind!=="group")k.push("position");
 if(!["group","node2d","node3d"].includes(kind))k.push("size");
 if(["rect2d","color_rect"].includes(kind))k.push("color");
 if(["label","button"].includes(kind))k.push("text");return k;
}
function entriesValid(entries){
 if(!Array.isArray(entries)||entries.length<1||entries.length>MAX_ENTRIES)return false;
 let depths=[],siblings=new Set;
 for(let i=0;i<entries.length;i++){
  const d=entries[i];if(!obj(d)||!KINDS.includes(d.kind)||!keys(d,shape(d.kind))||typeof d.name!=="string"||!/^[A-Za-z][A-Za-z0-9_]{0,31}$/.test(d.name)||!int(d.parent,-1,MAX_ENTRIES-1))return false;
  if(i===0){if(d.parent!==-1||d.kind==="collision3d")return false;depths.push(0)}else{if(d.parent<0||d.parent>=i||!(parents[entries[d.parent].kind]||[]).includes(d.kind))return false;depths.push(depths[d.parent]+1);if(depths[i]>4)return false}
  if(d.kind==="group"&&i!==0)return false;
  const sibling=d.parent+":"+d.name;if(siblings.has(sibling))return false;siblings.add(sibling);
  if(PLACED.includes(d.kind)){
   if(!vec(d.position,3,-100,100)||!vec(d.rotation,3,-MAX_TURN,MAX_TURN))return false;
   if(Object.hasOwn(d,"shape")&&!solidValid(d))return false;
   if(Object.hasOwn(d,"color")&&(!vec(d.color,4,0,1)||d.color[3]!==1))return false;
   continue;
  }
  if(d.kind==="node3d"&&!vec(d.position,3,-100,100))return false;
  if(!["group","node3d"].includes(d.kind)&&!vec(d.position,2,-4096,4096))return false;
  if(Object.hasOwn(d,"size")&&!vec(d.size,2,1,1024))return false;
  if(Object.hasOwn(d,"color")&&!vec(d.color,4,0,1))return false;
  if(Object.hasOwn(d,"text")&&(typeof d.text!=="string"||!/^[\x20-\x7e]{0,48}$/.test(d.text)))return false;
 }
 return true;
}
const tuple=(n,lo,hi)=>({type:"array",minItems:n,maxItems:n,items:{type:"number",minimum:lo,maximum:hi}});
function entrySchema(kind){
 const props={kind:{const:kind},name:{type:"string",pattern:"^[A-Za-z][A-Za-z0-9_]{0,31}$"},parent:{type:"integer",minimum:-1,maximum:MAX_ENTRIES-1}};
 if(PLACED.includes(kind)){
  props.position=tuple(3,-100,100);props.rotation={...tuple(3,-MAX_TURN,MAX_TURN),description:"Euler angles in radians"};
  if(shape(kind).includes("shape")){props.shape={enum:["box","sphere","capsule","cylinder",...(kind==="mesh3d"?["plane"]:[])]};props.size={...tuple(3,0,100),description:"Bounding box, each side at least 0.01. Round shapes need x equal to z, a sphere three equal sides, a capsule y of at least x. A plane has y 0."}}
  if(shape(kind).includes("color"))props.color={...tuple(4,0,1),description:"Red, green, blue and an alpha of 1"};
  return {type:"object",properties:props,required:shape(kind),additionalProperties:false};
 }
 if(kind!=="group")props.position=kind==="node3d"?tuple(3,-100,100):tuple(2,-4096,4096);
 if(shape(kind).includes("size"))props.size=tuple(2,1,1024);
 if(shape(kind).includes("color"))props.color=tuple(4,0,1);
 if(shape(kind).includes("text"))props.text={type:"string",maxLength:48,pattern:"^[ -~]*$"};
 return {type:"object",properties:props,required:shape(kind),additionalProperties:false};
}
const descriptions={
 status:"Read current owned synthetic scene revision; active status performs native verification.",
 begin:"Explicitly claim the original blank synthetic scene at revision zero.",
 capture:"Read exact typed descriptors at the expected revision, without mutation.",
 apply:"Apply one bounded typed compound to the blank synthetic scene; does not save.",
 undo:"Undo the fixture's own applied compound at the expected revision.",
 save:"Terminal explicit save of the fixed owned synthetic scene and native readback.",
 discard:"Terminal discard of this fixture session, undoing its own applied compound if needed; no disk write."
};
function toolList(){
 return OPERATIONS.map(op=>{
  const properties={},required=[];
  if(op!=="status"){properties.expected_revision={type:"integer",minimum:0,maximum:8};required.push("expected_revision")}
  if(op==="apply"){properties.entries={type:"array",minItems:1,maxItems:MAX_ENTRIES,items:{oneOf:KINDS.map(entrySchema)}};required.push("entries")}
  return {name:prefix+op,description:descriptions[op],inputSchema:{type:"object",properties,required,additionalProperties:false},annotations:{readOnlyHint:["status","capture"].includes(op)}};
 });
}
function callValid(params){
 if(!keys(params,["name","arguments"])||typeof params.name!=="string"||!params.name.startsWith(prefix))return null;
 const op=params.name.slice(prefix.length);if(!OPERATIONS.includes(op))return null;
 const a=params.arguments,expected=op==="status"?[]:op==="apply"?["expected_revision","entries"]:["expected_revision"];
 if(!keys(a,expected)||op!=="status"&&!int(a.expected_revision,0,8)||op==="apply"&&!entriesValid(a.entries))return null;
 const request={operation:op};if(op!=="status")request.expected_revision=a.expected_revision;if(op==="apply")request.entries=a.entries;
 return request;
}
const validId=id=>typeof id==="string"?id.length>0&&id.length<=64:Number.isSafeInteger(id)&&id>=0;
const success=(id,result)=>({jsonrpc:"2.0",id,result});
const error=(id,code,message)=>({jsonrpc:"2.0",id,error:{code,message}});
function toolResult(r){
 return {content:[{type:"text",text:JSON.stringify(r)}],isError:r.ok!==true};
}
// Fixed legacy MCP fixture protocol, no discovery/remote/sampling/resources/prompts methods.
function makeProtocol(enabled,invoke){
 let stage=0,seen=new Set,calls=0;
 return async function handle(m){
  const hasId=obj(m)&&Object.hasOwn(m,"id"),id=hasId&&validId(m.id)?m.id:null;
  if(!obj(m)||m.jsonrpc!=="2.0"||typeof m.method!=="string"||Object.keys(m).some(k=>!["jsonrpc","id","method","params"].includes(k))||hasId&&id===null)return error(null,-32600,"Invalid request");
  if(!hasId){
   if(m.method==="notifications/initialized"&&stage===1&&(!Object.hasOwn(m,"params")||keys(m.params,[])))stage=2;
   return null; // no notifications invoke tools
  }
  const idKey=typeof id+":"+id;if(seen.has(idKey)||seen.size>=128)return error(id,-32600,"Request ID reused or fixture request cap");
  seen.add(idKey);
  if(m.method==="initialize"){
   const p=m.params;if(stage!==0||!keys(p,["protocolVersion","capabilities","clientInfo"])||typeof p.protocolVersion!=="string"||p.protocolVersion.length>32||!obj(p.capabilities)||!keys(p.clientInfo,["name","version"])||typeof p.clientInfo.name!=="string"||typeof p.clientInfo.version!=="string"||p.clientInfo.name.length>128||p.clientInfo.version.length>64)return error(id,-32602,"Invalid initialization");
   stage=1;return success(id,{protocolVersion:VERSION,capabilities:{tools:{listChanged:false}},serverInfo:SERVER});
  }
  if(m.method==="ping"){
   if(Object.hasOwn(m,"params")&&!keys(m.params,[]))return error(id,-32602,"Invalid ping");
   return success(id,{});
  }
  if(stage!==2)return error(id,-32000,"Fixture initialization required");
  if(m.method==="tools/list"){
   if(Object.hasOwn(m,"params")&&!keys(m.params,[]))return error(id,-32602,"Invalid list parameters");
   return success(id,{tools:enabled?toolList():[]});
  }
  if(m.method==="tools/call"){
   if(!enabled)return error(id,-32601,"Trusted fixture opt-in required");
   const request=callValid(m.params);if(!request)return error(id,-32602,"Unknown tool or invalid fixed arguments");
   if(++calls>64)return error(id,-32000,"Fixture operation cap");
   try{const r=await invoke(request);if(!obj(r)||typeof r.ok!=="boolean"||Object.hasOwn(r,"token"))return success(id,toolResult({ok:false,reason:"native_protocol_refused"}));return success(id,toolResult(r))}
   catch(e){return success(id,toolResult({ok:false,reason:"fixture_transport_refused",transport_uncertain:true}))}
  }
  return error(id,-32601,"Method not found");
 };
}
if(typeof module!=="undefined")module.exports={VERSION,OPERATIONS,entriesValid,callValid,toolList,makeProtocol};
