// Model GPUParticles3D capture source for bounded non-trail, no alignment, no remainder cases.
// Inputs are native represented mesh/T values; actual GPU particle capture is NOT executed.
const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,s)=>a.map(x=>x*s),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.hypot(...a),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const linear=(M,p)=>add(add(mul(M[0],p[0]),mul(M[1],p[1])),mul(M[2],p[2])),point=(M,p)=>add(M[3],linear(M,p));
function inverse(M){let r0=cross(M[1],M[2]),r1=cross(M[2],M[0]),r2=cross(M[0],M[1]),d=dot(M[0],r0);let N=[0,1,2].map(i=>[r0[i]/d,r1[i]/d,r2[i]/d]);return [...N,mul(linear(N,M[3]),-1)];}
function compose(A,B){return [...B.slice(0,3).map(v=>linear(A,v)),point(A,B[3])];}
function box(P){if(!P.length)return [[0,0,0],[0,0,0]];let lo=P[0].map((_,i)=>Math.min(...P.map(p=>p[i]))),hi=P[0].map((_,i)=>Math.max(...P.map(p=>p[i])));return [lo,sub(hi,lo)];}
function corners(B){return Array.from({length:8},(_,i)=>B[0].map((v,k)=>v+(i&(1<<k)?B[1][k]:0)));}
function merge(B){return box(B.flatMap(corners));}
function grow(B,r){return [B[0].map(v=>v-r),B[1].map(v=>v+2*r)];}
function bxf(T,B){let c=point(T,add(B[0],mul(B[1],.5))),h=B[1].map((_,i)=>.5*B[1].reduce((s,x,j)=>s+Math.abs(T[j][i])*x,0));return [sub(c,h),mul(h,2)];}
function gap(B,P){return Math.max(0,...P.flatMap(p=>p.flatMap((v,i)=>[B[0][i]-v,v-B[0][i]-B[1][i]])));}
const volume=B=>B[1].reduce((a,b)=>a*b,1);
function evaluate(c){let inv=c.local?[[1,0,0],[0,1,0],[0,0,1],[0,0,0]]:inverse(c.emitter),Ts=c.transforms.map(T=>compose(inv,T)),active=c.flags.map((f,i)=>f&1?i:-1).filter(i=>i>=0),rd=c.flags.map((f,i)=>f?i:-1).filter(i=>i>=0),gl=active.filter(i=>c.transforms[i][0][0]>0); // inactive GLSL copy writes matrix zero / sentinel.
 let L=Math.max(0,...c.mesh_bounds.flatMap(B=>B[1])),reference=c.truth_bounds?merge(c.truth_bounds.map(q=>q.aabb)):merge(active.flatMap(i=>c.mesh_bounds.map(B=>bxf(Ts[i],B)))),vertices=c.truth_bounds?c.truth_bounds.flatMap(q=>q.vertices):active.flatMap(i=>c.mesh_bounds.flatMap(B=>corners(B).map(p=>point(Ts[i],p))));
 let currentRD=grow(box(rd.map(i=>Ts[i][3])),L),currentGL=grow(box(gl.map(i=>Ts[i][3])),L),safePerPass=merge(active.flatMap(i=>c.mesh_bounds.map(B=>bxf(Ts[i],B)))),union=merge(c.mesh_bounds),safeUnion=merge(active.map(i=>bxf(Ts[i],union)));
 // Strong simple specialist: Frobenius operator bound, max radius enclosing all mesh box corners.
 let amp=Math.max(0,...active.map(i=>Math.hypot(...Ts[i].slice(0,3).flat()))),rad=Math.max(0,...c.mesh_bounds.flatMap(B=>corners(B).map(norm))),safeRadial=grow(box(active.map(i=>Ts[i][3])),amp*rad); 
 let B={reference,currentRD,currentGL,safePerPass,safeUnion,safeRadial};let miss=Object.fromEntries(Object.entries(B).map(([k,v])=>[k,gap(v,vertices)]));return {geometryVertexCount:vertices.length,active,rd,gl,L,B,miss,volumeRatios:Object.fromEntries(Object.entries(B).map(([k,v])=>[k,volume(reference)?volume(v)/volume(reference):null]))};}
let rng=0x571a;function rand(){rng=(Math.imul(rng,1664525)+1013904223)>>>0;return rng/4294967296;}
function rotation(a){return [[Math.cos(a),0,-Math.sin(a)],[0,1,0],[Math.sin(a),0,Math.cos(a)]];}
function sweep(){let o={};for(let group of ["center_unit","offset_unit","center_scaled","offset_scaled","multiple_pass","angle_180_mixed"]){let a={n:0,rdMiss:0,glMiss:0,passMiss:0,unionMiss:0,radialMiss:0,maxRD:0,maxGL:0,ratios:{rd:0,gl:0,pass:0,union:0,radial:0}};for(let j=0;j<2000;j++){let count=3,meshBounds=[[[-1,-1,-1],[2,2,2]]],T=[],offset=group.includes("offset")?[(rand()-.5)*30,(rand()-.5)*30,(rand()-.5)*30]:[0,0,0];meshBounds[0][0]=add(meshBounds[0][0],offset);if(group==="multiple_pass")meshBounds.push([[4,-3,5],[1,2,3]],[[-4,1,-3],[2,1,2]]);for(let i=0;i<count;i++){let p=i===2?[30,0,0]:[(rand()-.5)*20,(rand()-.5)*20,(rand()-.5)*20],rot=group==="angle_180_mixed"?(i===2?Math.PI:0):rand()*Math.PI*2,s=group.includes("scaled")?[.05+rand()*6,.05+rand()*6,.05+rand()*6]:[1,1,1];T.push([...rotation(rot).map((x,k)=>mul(x,s[k])),p]);}
 let r=evaluate({local:true,mesh_bounds:meshBounds,transforms:T,flags:[1,1,1]});a.n++;a.rdMiss+=r.miss.currentRD>1e-9;a.glMiss+=r.miss.currentGL>1e-9;a.passMiss+=r.miss.safePerPass>1e-9;a.unionMiss+=r.miss.safeUnion>1e-9;a.radialMiss+=r.miss.safeRadial>1e-9;a.maxRD=Math.max(a.maxRD,r.miss.currentRD);a.maxGL=Math.max(a.maxGL,r.miss.currentGL);for(let [k,v] of Object.entries({rd:"currentRD",gl:"currentGL",pass:"safePerPass",union:"safeUnion",radial:"safeRadial"}))a.ratios[k]+=r.volumeRatios[v];}
 for(let k in a.ratios)a.ratios[k]/=a.n;o[group]=a;}return o;}
function run(r){return {native:Object.fromEntries(Object.entries(r.cases).map(([k,c])=>[k,evaluate(c)])),sweep:sweep()};}
if(typeof require!=="undefined"&&require.main===module)console.log(JSON.stringify(run(require("./native-results.json")),null,2));
