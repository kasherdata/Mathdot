// Standalone IEEE-like separate-rounded float32 skeletal bound reuse model.
const seed=0x919fb3d8;let state=seed;const rand=()=>((state=(Math.imul(state,1664525)+1013904223)>>>0)/2**32);
const f=Math.fround;
const a=(x,y)=>f(f(x)+f(y)),s=(x,y)=>f(f(x)-f(y)),m=(x,y)=>f(f(x)*f(y));
function box(p,z){return {p:p.map(f),z:z.map(f)}}
function xform(B,T,w){w.xforms++;let p=[],e=[],max=B.p.map((x,i)=>a(x,B.z[i]));for(let i=0;i<3;i++){let lo=T[4*i+3],hi=lo;for(let j=0;j<3;j++){let u=m(T[4*i+j],B.p[j]),v=m(T[4*i+j],max[j]);lo=a(lo,u<v?u:v);hi=a(hi,u<v?v:u)}p.push(lo);e.push(s(hi,lo))}return {p,z:e}}
function merge(A,B,w){w.merges++;if(!A)return B;let p=[],z=[];for(let i=0;i<3;i++){let l=A.p[i]<B.p[i]?A.p[i]:B.p[i],ae=a(A.p[i],A.z[i]),be=a(B.p[i],B.z[i]),h=ae>be?ae:be;p.push(l);z.push(s(h,l))}return {p,z}}
const st=()=>({xforms:0,merges:0,compareWords:0,cacheWrites:0,guard:0,hit:0});
const mat=()=>Array.from({length:12},(_,i)=>f(i%4===3?(rand()-.5)*5:(rand()-.5)*2));
function identical(a,b,w){if(!a||!b)return false;for(let i=0;i<12;i++){w.compareWords++;if(!Object.is(a[i],b[i]))return false}return true}
function equal(a,b){return [...a.p,...a.z].every((x,i)=>Object.is(x,[...b.p,...b.z][i]))}
function sum(a,b){for(let k in a)a[k]+=b[k]}
const results={};let mismatch=0;
for(let mode of ["sparse","cluster","dense","frozen","alternating","reset"]){let total=[st(),st(),st()],bad=0,queries=0,resets=0,policyCold=0;
for(let run=0;run<16;run++){let n=[32,64,128,256][run%4],B=Array.from({length:n},()=>box(Array.from({length:3},()=> (rand()-.5)*100),Array.from({length:3},()=>rand()*20+.001))),S=mat(),I=mat(),T=Array.from({length:n},mat),C=[],old=[],vals=[],valid=false,
history=0;let active=Array.from({length:n},()=>rand()>.12);for(let frame=0;frame<120;frame++){let gen=frame===0||mode==="reset"&&frame%10===0;if(gen){if(frame>0){S=mat();I=mat();active=active.map(()=>rand()>.12);resets++}C=[];old=[];vals=[];valid=false;history=0}
let frac=mode==="sparse"?.025:mode==="cluster"?.125:mode==="dense"?1:mode==="frozen"?0:mode==="alternating"?(frame%2?1:.025):.2;
for(let k=0;k<n;k++)if((mode==="cluster"?k<Math.floor(n*frac):rand()<frac))T[k]=mat();
let [w0,w1,w2]=[st(),st(),st()],a0=null,a1=null,a2=null;
// previous density is merely a cost gate, not correctness. Bypass dense and hold cache invalid.
let reuse=valid&&history<.4;w2.guard++;
let hits=0,used=0;
for(let j=0;j<n;j++){if(!active[j])continue;used++;
let b0=xform(xform(B[j],S,w0),T[j],w0);a0=merge(a0,b0,w0);
if(!C[j]){C[j]=xform(B[j],S,w1);w1.cacheWrites++}
let b1=xform(C[j],T[j],w1);a1=merge(a1,b1,w1);
if(gen){w2.xforms++;w2.cacheWrites++}// same precomputed C allocation charged to hybrid
let hit=reuse&&identical(T[j],old[j],w2);
let b2;
if(hit){b2=vals[j];hits++;w2.hit++}
else{b2=xform(C[j],T[j],w2);old[j]=T[j].slice();vals[j]=b2;w2.cacheWrites++}
a2=merge(a2,b2,w2)}
if(a0){a0=xform(a0,I,w0);a1=xform(a1,I,w1);a2=xform(a2,I,w2);if(!equal(a0,a1)||!equal(a0,a2))bad++}
valid=true; // exact snapshot rebuilt on dense bypass
// If bypass, sample the input prior to next frame by paying comparisons on next frame again.
// Every 8th frame probes to allow switching back; otherwise prior dense holds fixed-cache-only.
history=reuse?1-hits/Math.max(1,used):frame%8===7?0:1;
if(!reuse)policyCold++;
for(let k=0;k<3;k++)sum(total[k],[w0,w1,w2][k]);queries++}}
results[mode]={bad,queries,resets,policyCold,baseline:total[0],staticFactor:total[1],selective:total[2]};mismatch+=bad}
// explicit nonassociativity witness search: flattening the ordered join can change F32 bounds.
let badJoin=null;
for(let i=0;i<100000&&!badJoin;i++){let vals=Array.from({length:3},()=>box([f((rand()-.5)*1e8),0,0],[f(rand()*1e8),1,1]));let w=st(),l=merge(merge(vals[0],vals[1],w),vals[2],w),r=merge(vals[0],merge(vals[1],vals[2],w),w);if(!equal(l,r))badJoin={boxes:vals,left:l,right:r}}
// Wrong generation control: same animated rows but changed surface transform.
// Simply trusting last transformed static bounds demonstrably breaks parity.
let b=box([1,2,3],[4,5,6]),S0=[1,0,0,0,0,1,0,0,0,0,1,0],S1=S0.slice(),Id=S0.slice();S1[3]=1;
let stale=xform(xform(b,S0,st()),Id,st()),fresh=xform(xform(b,S1,st()),Id,st());
console.log(JSON.stringify({seed,results,mismatch,badJoin,wrongGeneration:{stale,fresh,equal:equal(stale,fresh)}},null,2));
