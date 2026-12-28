"use strict";
// Synthetic CPU precision test: a fixed axis-aligned box and linearly moving sphere.
// Original source endpoints/center are binary64. Compare quantize-then-rebase to rebase-then-quantize.
let seed=122381;const rnd=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/2**32);
const f=Math.fround, a32=new Float32Array(1),u32=new Uint32Array(a32.buffer);
function adj(x,dir){a32[0]=x;if(x===0){u32[0]=dir>0?1:0x80000001;return a32[0]}u32[0]+=(x>0)===(dir>0)?1:-1;return a32[0]}
function halfCell(x){return .5*Math.max(adj(x,1)-x,x-adj(x,-1))}
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
function dist2(p,v,b,t){return p.reduce((s,x,i)=>{let d=Math.max(0,Math.abs(x+t*v[i])-b[i]);return s+d*d},0)}
// Numerical independent reference: convex minimization; no piecewise face crossing used.
function refMin(p,v,b){let lo=0,hi=1;for(let i=0;i<100;i++){let a=lo+(hi-lo)/3,z=hi-(hi-lo)/3;if(dist2(p,v,b,a)<dist2(p,v,b,z))hi=z;else lo=a}return Math.sqrt(Math.min(dist2(p,v,b,0),dist2(p,v,b,1),dist2(p,v,b,(lo+hi)/2)))}
// Candidate explicit breakpoints + quadratic minimization in each interval.
function pieceMin(p,v,b){let xs=[0,1];for(let k=0;k<3;k++)if(v[k]!==0)for(let sign of [-1,1]){let t=(sign*b[k]-p[k])/v[k];if(t>0&&t<1)xs.push(t)}xs.sort((a,b)=>a-b);let best=Infinity;for(let j=1;j<xs.length;j++){let t=xs[j-1],h=xs[j]-t,m=t+h/2,A=0,B=0;for(let k=0;k<3;k++){let q=p[k]+m*v[k],z=q>b[k]?b[k]:q< -b[k]?-b[k]:null;if(z!==null){A+=v[k]*v[k];B+=v[k]*(p[k]+t*v[k]-z)}}let u=A>0?Math.max(0,Math.min(h,-B/A)):0;best=Math.min(best,dist2(p,v,b,t+u),dist2(p,v,b,t),dist2(p,v,b,t+h))}return Math.sqrt(best)}
function quantize(x0,x1,center,b,r,mode){let c=mode==="world"?center.map(f):[0,0,0],p0=(mode==="world"?x0:x0.map((x,i)=>x-center[i])).map(f),p1=(mode==="world"?x1:x1.map((x,i)=>x-center[i])).map(f);
let p=p0.map((x,i)=>x-c[i]),v=p1.map((x,i)=>x-p0[i]),bb=b.map(f),rr=f(r);
// If both input endpoints and center were rounded independently, their rounding cells compose.
// Relative interpolation endpoint errors lie within max(e0,e1)+ec, coordinatewise.
let e=p0.map((x,i)=>Math.max(halfCell(x),halfCell(p1[i]))+(mode==="world"?halfCell(c[i]):0)+halfCell(bb[i]));
// distance-to-box is Lipschitz; independent radius rounding also contributes.
const E=Math.sqrt(dot(e,e))+halfCell(rr);
return {p,v,b:bb,r:rr,E}}
function fixtures(){let arr=[];for(let i=0;i<4000;i++){let b=Array.from({length:3},()=>.1+2*rnd()),r=.005+.8*rnd(),p=Array.from({length:3},()=>6*(rnd()-.5)),v=Array.from({length:3},()=>12*(rnd()-.5));arr.push({p,v,b,r,kind:"random"})}
for(let i=0;i<4000;i++){let b=Array.from({length:3},()=>.1+2*rnd()),r=.005+.8*rnd(),a=.05+rnd()*(Math.PI/2-.1),eps=(i%2?1:-1)*10**(-3-8*rnd()),p=[-b[0]-r-1,b[1]+r*(1+eps)*Math.cos(a),b[2]+r*(1+eps)*Math.sin(a)],v=[2*b[0]+2*r+2,0,0];arr.push({p,v,b,r,kind:"grazing"})}
for(let i=0;i<2000;i++){let b=Array.from({length:3},()=>.1+2*rnd()),r=.005+.8*rnd(),p=[-b[0]-r-1,b[1]*(2*rnd()-1),b[2]*(2*rnd()-1)],v=[2*b[0]+2*r+2,0,0];arr.push({p,v,b,r,kind:"face"})}return arr}
function run(qs){let rows={};for(let offset of [0,1e3,1e6,1e8]){let row=rows[offset]={binary64sourceChanged:0,world:{},local:{}};for(let q of qs){let center=[offset,-offset*1.3,offset*.7],x0=q.p.map((x,i)=>x+center[i]),x1=q.p.map((x,i)=>x+q.v[i]+center[i]),p=x0.map((x,i)=>x-center[i]),v=x1.map((x,i)=>x-x0[i]);let intended=refMin(q.p,q.v,q.b)<=q.r,ref=refMin(p,v,q.b)<=q.r;row.binary64sourceChanged+=intended!==ref;
for(let mode of ["world","local"]){let z=quantize(x0,x1,center,q.b,q.r,mode),m=pieceMin(z.p,z.v,z.b),reference=refMin(z.p,z.v,z.b),pred=m<=z.r,margin=m-z.r;
// Numerical pad protects this finite normalized fixture from small binary64 evaluation discrepancies;
// this is not outward-rounded interval arithmetic nor a theorem for arbitrary magnitudes.
const pad=1e-12*(1+Math.max(...z.p.map(Math.abs),...z.v.map(Math.abs),...z.b,z.r));
let classify=margin< -z.E-pad?"hit":margin>z.E+pad?"miss":"unknown",s=row[mode][q.kind]??={n:0,rawWrong:0,unknown:0,decidedWrong:0,inputErrorBoundFailures:0,maxOracleError:0,maxBound:0};
s.n++;s.rawWrong+=pred!==ref;s.unknown+=classify==="unknown";s.decidedWrong+=classify!=="unknown"&&(classify==="hit")!==ref;
let actual=refMin(p,v,q.b)-q.r;s.inputErrorBoundFailures+=Math.abs(actual-margin)>z.E+pad;s.maxOracleError=Math.max(s.maxOracleError,Math.abs(m-reference));s.maxBound=Math.max(s.maxBound,z.E)
}}}return rows}
const initial=run(fixtures());seed=649521;const holdout=run(fixtures());
const C=1e8, example=[.25,.4].map(x=>({sourceRelative:(C+x)-C,sourceHit:(C+x)-C<=.2+.1,worldRounded:f(C+x)-f(C),localRounded:f((C+x)-C)}));
console.log(JSON.stringify({initial,holdout,example},null,2));
