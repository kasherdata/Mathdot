/* Cloud-only reference model for a trusted authored render cell.
 * Not a native renderer registry, authorization system, or arbitrary-scene scanner.
 * Symbolic recipe IDs are fixtures, not approved hashes of real game shaders.
 */
const OUT_W=256, OUT_H=192, LIMIT_W=256, LIMIT_H=192;
const RECIPES=new Set(["fixture_opaque_unshaded_v1","fixture_binary_cutout_no_mip_unshaded_v1"]);
const DISABLED=["shadows","screen_read","depth_read","screen_space_reflections","fog","volumetrics","taa","jitter","exposure_adaptation","post_processing","camera_overlay","global_illumination","reflection_probes","particles","decals","material_overlays","shader_displacement","animation_deform"];
const EPOCHS=["world","style","renderer","structural","camera","placement","registry"];
const reject=(reason)=>({admit:false,reason});
function floorDiv(a,b) { if(b<=0n) throw Error("denominator"); const q=a/b,r=a%b; return r<0n?q-1n:q; }
function ceilDiv(a,b) { return -floorDiv(-a,b); }
function rationalCoord(v,w,h,vertical) { const [x,y,z]=v.map(BigInt); return vertical?[(z-y)*BigInt(h),2n*z]:[(z+x)*BigInt(w),2n*z]; }
function less(a,b) {return a[0]*b[1]<b[0]*a[1];}
function greater(a,b) {return a[0]*b[1]>b[0]*a[1];}
function validPoint(v) {
  return Array.isArray(v)&&v.length===3&&v.every(Number.isSafeInteger)&&v[2]>0&&v[2]<=10000&&Math.abs(v[0])<=100000&&Math.abs(v[1])<=100000;
}
// Input is exact homogeneous clip (x,y,w) for known static planar vertices.
// Positive w ensures fractions over convex simplices are weighted combinations
// of vertex fractions; no claim about generating exact GPU clip coordinates.
function support(vertices,w=OUT_W,h=OUT_H,pad=2) {
  if (!Array.isArray(vertices)||vertices.length<3||vertices.length>64||!vertices.every(validPoint)) return null;
  let minx=null,maxx=null,miny=null,maxy=null;
  for(const v of vertices){
    const x=rationalCoord(v,w,h,false),y=rationalCoord(v,w,h,true);
    if(minx===null||less(x,minx))minx=x;
    if(maxx===null||greater(x,maxx))maxx=x;
    if(miny===null||less(y,miny))miny=y;
    if(maxy===null||greater(y,maxy))maxy=y;
  }
  const left=Number(floorDiv(minx[0],minx[1]))-pad, top=Number(floorDiv(miny[0],miny[1]))-pad;
  const right=Number(ceilDiv(maxx[0],maxx[1]))+pad,bottom=Number(ceilDiv(maxy[0],maxy[1]))+pad;
  return [left,top,right-left,bottom-top];
}
function fits(r) {
  const [x,y,w,h]=r;
  return Number.isSafeInteger(w)&&Number.isSafeInteger(h)&&x>=0&&y>=0&&w>0&&h>0&&x+w<=OUT_W&&y+h<=OUT_H&&w*4<=LIMIT_W&&h*4<=LIMIT_H&&16*w*h<=LIMIT_W*LIMIT_H;
}
function entryMap(a) {
  if(!Array.isArray(a)||a.length===0||a.length>64)return null;
  const m=new Map();
  for(const e of a){if(!e||typeof e.id!=="string"||m.has(e.id))return null;m.set(e.id,e);}
  return m;
}
function exactEpochs(a,b,keys=EPOCHS){return a&&b&&keys.every(k=>Number.isSafeInteger(a[k])&&a[k]>=0&&a[k]===b[k]);}
// Trusted inputs are a precondition; callers cannot turn these model booleans
// into authorization or proof that a real renderer roster is complete.
function admit(receipt,current,trustedIssuer) {
  if(trustedIssuer!==true||!receipt||receipt.styleComplete!==true||receipt.closedRegistryVerified!==true) return reject("untrusted or incomplete receipt");
  if(!current||current.closedRegistryVerified!==true||current.worldId!==receipt.worldId||current.cameraId!==receipt.cameraId) return reject("unowned world/camera/registry");
  if(!exactEpochs(receipt.epochs,current.epochs))return reject("stale revision");
  if(!current.effects||DISABLED.some(k=>current.effects[k]!==false))return reject("unsupported or unknown render dependency");
  if(!current.camera||current.camera.mode!=="symmetric_perspective"||current.camera.keepHeight!==true||current.camera.interpolation!==false||current.camera.offsetsZero!==true) return reject("unsupported camera");
  const signed=entryMap(receipt.roster),live=entryMap(current.roster);
  if(!signed||!live||signed.size!==live.size)return reject("incomplete/duplicate roster");
  let vertices=[],targets=0;
  for(const [id,e] of live){
    const r=signed.get(id);
    if(!r||r.geometry!==e.geometry||r.material!==e.material||r.recipe!==e.recipe||r.role!==e.role||r.visible!==e.visible) return reject("styled contributor differs from receipt");
    if(e.visible!==true&&e.visible!==false)return reject("unknown visibility");
    // Even off-crop unknown/malformed or inactive contributors are not auto-admitted
    // by this first deliberately strict contract.
    if(!RECIPES.has(e.recipe)||e.owned!==true||e.extraPass!==false||e.shaderDependency!==false||e.transformCertified!==true)return reject("unclassified contributor");
    if(e.role==="target"&&e.visible){
      if(e.recipe!=="fixture_binary_cutout_no_mip_unshaded_v1"||!Array.isArray(e.clipVertices)||!e.clipVertices.every(validPoint)||e.clipCertified!==true)return reject("target support unknown");
      targets+=1;vertices.push(...e.clipVertices);
    } else if(e.role!=="background"&&e.role!=="foreground"&&e.role!=="target")return reject("unsupported role");
  }
  if(targets<1||targets>3)return reject("target count");
  const rect=support(vertices);
  if(!rect||!fits(rect))return reject("support exceeds fixed budget or invalid");
  return {admit:true,rect,certificate:{worldId:current.worldId,cameraId:current.cameraId,epochs:{...current.epochs},rect}};
}
function fast(c,current,trustedOwner) {
  return trustedOwner===true&&c&&current&&c.worldId===current.worldId&&c.cameraId===current.cameraId&&exactEpochs(c.epochs,current.epochs)&&fits(c.rect);
}
function fixture() {
  const epochs={world:1,style:2,renderer:1,structural:3,camera:2,placement:4,registry:7};
  const e=(id,role,recipe)=>({id,role,recipe,geometry:"g_"+id,material:"m_"+id,visible:true,owned:true,extraPass:false,shaderDependency:false,transformCertified:true});
  const t=e("hair","target","fixture_binary_cutout_no_mip_unshaded_v1");
  t.clipCertified=true;t.clipVertices=[[-10,-8,100],[12,-8,100],[12,10,100],[-10,10,100]];
  const r=[t,e("front","foreground","fixture_opaque_unshaded_v1"),e("back","background","fixture_opaque_unshaded_v1")];
  const current={worldId:"closed_cell",cameraId:"authored_camera",epochs:{...epochs},closedRegistryVerified:true,effects:Object.fromEntries(DISABLED.map(k=>[k,false])),camera:{mode:"symmetric_perspective",keepHeight:true,interpolation:false,offsetsZero:true},roster:r};
  const receipt={styleComplete:true,closedRegistryVerified:true,worldId:current.worldId,cameraId:current.cameraId,epochs:{...epochs},roster:r.map(x=>({id:x.id,geometry:x.geometry,material:x.material,recipe:x.recipe,role:x.role,visible:x.visible}))};
  return {receipt,current};
}
function runTests(){
  let passed=0;const failures=[];
  const expect=(name,ok)=>{if(ok)passed++;else failures.push(name);};
  let {receipt,current}=fixture();let result=admit(receipt,current,true);
  expect("valid closed authored cell admitted",result.admit&&fits(result.rect));
  expect("unchanged fast certificate",fast(result.certificate,current,true));
  const cases=[
    ["untrusted issuer",(r,c)=>{},false],
    ["style deferred incomplete",(r,c)=>r.styleComplete=false,true],
    ["style revision stale",(r,c)=>c.epochs.style++,true],
    ["new viewport camera",(r,c)=>c.cameraId="other",true],
    ["renderer contributor registry incomplete",(r,c)=>c.closedRegistryVerified=false,true],
    ["unowned new overlay",(r,c)=>c.roster.push({...c.roster[1],id:"overlay"}),true],
    ["duplicate identity",(r,c)=>c.roster.push(c.roster[0]),true],
    ["effective material changed",(r,c)=>c.roster[0].material="styled_new",true],
    ["custom style recipe",(r,c)=>{r.roster[0].recipe=c.roster[0].recipe="custom_toon";},true],
    ["known recipe but extra pass",(r,c)=>c.roster[0].extraPass=true,true],
    ["unknown outside crop not auto-excluded",(r,c)=>{r.roster[2].recipe=c.roster[2].recipe="unknown_offscreen";},true],
    ["enabled reflections",(r,c)=>c.effects.screen_space_reflections=true,true],
    ["unknown screen effect",(r,c)=>delete c.effects.screen_read,true],
    ["camera ink/overlay",(r,c)=>c.effects.camera_overlay=true,true],
    ["camera interpolation",(r,c)=>c.camera.interpolation=true,true],
    ["uncertified geometry transform",(r,c)=>c.roster[0].transformCertified=false,true],
    ["clip support unknown",(r,c)=>c.roster[0].clipCertified=false,true],
    ["near denominator invalid",(r,c)=>c.roster[0].clipVertices[0][2]=0,true],
    ["native crop over budget",(r,c)=>c.roster[0].clipVertices[0][0]=-100,true],
    ["unowned contributor",(r,c)=>c.roster[1].owned=false,true],
    ["shader dependency",(r,c)=>c.roster[0].shaderDependency=true,true],
    ["target absent",(r,c)=>c.roster[0].visible=false,true]
  ];
  for(const [name,change,trust] of cases){const f=fixture();change(f.receipt,f.current);expect(name,!admit(f.receipt,f.current,trust).admit);}
  const changed=fixture();const cert=admit(changed.receipt,changed.current,true).certificate;
  for(const k of EPOCHS){const state={...changed.current,epochs:{...changed.current.epochs,[k]:changed.current.epochs[k]+1}};expect("fast stale "+k,!fast(cert,state,true));}
  expect("fast unowned",!fast(cert,changed.current,false));
  // Exact-rational theorem witness: positive homogeneous convex combinations
  // stay inside padded projected vertex bounds. Deterministic integer cases.
  let rng=123456789;
  const rand=n=>{rng=(Math.imul(rng,1664525)+1013904223)>>>0;return rng%n;};
  let boundsViolations=0,casesTested=0;
  function contains(r,v) {
    const x=rationalCoord(v,OUT_W,OUT_H,false),y=rationalCoord(v,OUT_W,OUT_H,true);
    return x[0]>=BigInt(r[0])*x[1]&&x[0]<=BigInt(r[0]+r[2])*x[1]&&y[0]>=BigInt(r[1])*y[1]&&y[0]<=BigInt(r[1]+r[3])*y[1];
  }
  for(let k=0;k<1500;k++){
    const vs=Array.from({length:4},()=>[rand(151)-75,rand(151)-75,10+rand(180)]);
    const rect=support(vs);
    const weights=Array.from({length:4},()=>1+rand(11));
    const p=[0,0,0];
    for(let i=0;i<4;i++)for(let j=0;j<3;j++)p[j]+=weights[i]*vs[i][j];
    casesTested++;
    if(!rect||!contains(rect,p))boundsViolations++;
  }
  expect("all exact positive homogeneous convex combinations covered",boundsViolations===0);
  return {status:failures.length?"FAIL":"PASS",passed,failed:failures.length,failures,boundsCases:casesTested,boundsViolations,admittedExample:result.rect};
}
if(typeof console!=="undefined")console.log(JSON.stringify(runTests()));
