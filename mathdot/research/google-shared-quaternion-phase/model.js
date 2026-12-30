// Original synthetic research, no engine code.
const PI=Math.PI, dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0), norm=a=>Math.hypot(...a), add=(a,b)=>a.map((x,i)=>x+b[i]), sub=(a,b)=>a.map((x,i)=>x-b[i]), mul=(a,s)=>a.map(x=>x*s), unit=a=>mul(a,1/norm(a)), neg=a=>mul(a,-1), clamp=(x,a,b)=>Math.max(a,Math.min(x,b));
const qm=(a,b)=>[a[3]*b[0]+a[0]*b[3]+a[1]*b[2]-a[2]*b[1],a[3]*b[1]-a[0]*b[2]+a[1]*b[3]+a[2]*b[0],a[3]*b[2]+a[0]*b[1]-a[1]*b[0]+a[2]*b[3],a[3]*b[3]-a[0]*b[0]-a[1]*b[1]-a[2]*b[2]];
const qc=q=>[-q[0],-q[1],-q[2],q[3]], rot=(q,v)=>qm(qm(q,[...v,0]),qc(q)).slice(0,3), ax=(a,t)=>[...mul(a,Math.sin(t)),Math.cos(t)];
const sphere=(a,b)=>2*Math.asin(clamp(norm(sub(a,b))/2,0,1)), dist=(a,b)=>2*sphere(a,dot(a,b)<0?neg(b):b);
function slerp(a,b,t){if(dot(a,b)<0)b=neg(b);const h=sphere(a,b);if(h<1e-9)return unit(add(mul(a,1-t),mul(b,t)));return unit(add(mul(a,Math.sin((1-t)*h)/Math.sin(h)),mul(b,Math.sin(t*h)/Math.sin(h))));}
function clockRange(v){const lo=Math.fround(Math.min(...v)),hi=Math.fround(Math.max(...v));return {lo,hi,codes:v.map(x=>hi===lo?0:clamp(Math.round((x-lo)/(hi-lo)*65535),0,65535)), values:v.map(x=>hi===lo?lo:lo+clamp(Math.round((x-lo)/(hi-lo)*65535),0,65535)*(hi-lo)/65535)};}
function reducedClock(v,tol){
 const full=clockRange(v),keys=[0,v.length-1], stack=[[0,v.length-1]];
 while(stack.length){let [a,b]=stack.pop(),max=0,which=-1;for(let i=a+1;i<b;++i){let e=Math.abs(v[i]-(full.values[a]+(full.values[b]-full.values[a])*(i-a)/(b-a)));if(e>max){max=e;which=i;}}if(max>tol&&which>=0){keys.push(which);stack.push([a,which],[which,b]);}}
 keys.sort((a,b)=>a-b);let values=[];for(let j=0;j<keys.length-1;++j){const a=keys[j],b=keys[j+1];for(let i=a;i<b;++i)values[i]=full.values[a]+(full.values[b]-full.values[a])*(i-a)/(b-a);}values[v.length-1]=full.values[v.length-1];return {values,keys,bytes:8+4*keys.length};
}
function basisPack(a,b){const aa=unit(a.map(Math.fround));return [aa,unit(sub(b.map(Math.fround),mul(aa,dot(aa,b.map(Math.fround)))))];}
const fromPhase=(B,p)=>unit(add(mul(B[0],Math.cos(p)),mul(B[1],Math.sin(p))));
function sm3(q){let k=0;for(let i=1;i<4;++i)if(Math.abs(q[i])>Math.abs(q[k]))k=i;if(q[k]<0)q=neg(q);const v=q.map((x,i)=>i===k?0:Math.round(clamp(x*Math.SQRT2,-1,1)*32767)/32767/Math.SQRT2);v[k]=Math.sqrt(Math.max(0,1-dot(v,v)));return unit(v);}
function phaseOf(B,q,prev){let x=Math.atan2(dot(B[1],q),dot(B[0],q));return x+Math.round((prev-x)/PI)*PI;}
function edgeCert(r0,r1,c0,c1,phaseDiff){
  // Align reference at BOTH endpoints to the decoded signed embedding; require unique shared shortest arc.
  r0=dot(r0,c0)<0?neg(r0):r0;r1=dot(r1,c1)<0?neg(r1):r1;
  const d=Math.max(sphere(r0,c0),sphere(r1,c1)), theta=sphere(c0,c1), upper=theta+2*d;
  if(Math.abs(phaseDiff)>=PI/2-1e-8||upper>=PI/2-1e-8||dot(r0,r1)<=0)return Infinity;
  return 2*d/Math.cos(upper/2); // physical rotation angle at every t, exact real arithmetic
}
function make(seed,kind,N=24,F=120){
 let s=seed;const rng=()=>((s=(Math.imul(s,1664525)+1013904223)>>>0)/4294967296),v3=()=>unit([rng()-.5,rng()-.5,rng()-.5]);
 const parent=Array.from({length:N},(_,i)=>i===0?-1:(i<5?i-1:i<10?4:i<17?4:Math.floor((i-17)/2)+5));
 // modify into four 5-bone limbs, plus spine
 for(let i=5;i<N;++i){let z=(i-5)%5;parent[i]=z===0?4:i-1;}
 const offsets=Array.from({length:N},(_,i)=>i===0?[0,0,0]:mul(v3(),.045+.08*rng()));
 const group=Array.from({length:N},(_,i)=>i%5);
 const phases=Array.from({length:5},(_,g)=>Array.from({length:F},(_,k)=>kind==='halfturn'&&g===0?(k%2)*PI/2:(.15+.14*g)*Math.sin(2*PI*k/(F-1)+g*.77)+.13*Math.sin(4*PI*k/(F-1)+g)));
 const bases=Array.from({length:N},()=>{const a=ax(v3(),(rng()-.5)*PI);return [a,qm(a,[...v3(),0])];});
 const refs=bases.map((b,j)=>phases[group[j]].map((p,k)=>{
   const altered=kind==='phase drift'&&j%4===0?p+.02*Math.sin(k*.19+j):p;
   let q=fromPhase(b,altered);
   const sigma=kind==='tiny noise'?4e-6:kind==='moderate noise'?3e-4:kind==='axis change'&&j%4===0?.07:0;
   q=qm(q,ax([0,1,0],sigma*Math.sin(k*.24+j)));return (k+j)%3===0?neg(q):q;}));
 const samples=Array.from({length:N},(_,i)=>({i,p:mul(v3(),.01+.025*rng()),n:v3(),w:.3+.4*rng()}));
 const travel=offsets.map(norm), lever=Array.from({length:N},()=>0);
 for(const a of samples){const ids=[a.i,parent[a.i]].filter(x=>x>=0);for(const id of ids){let x=id,L=norm(a.p);while(x>=0){lever[x]=Math.max(lever[x],L);L+=travel[x];x=parent[x];}}}
 return {N,F,parent,offsets,group,phases,bases,refs,samples,lever};
}
function pose(M,qs){
 let Q=[],P=[];for(let i=0;i<M.N;++i){let p=M.parent[i];Q[i]=p<0?qs[i]:unit(qm(Q[p],qs[i]));P[i]=p<0?M.offsets[i]:add(P[p],rot(Q[p],M.offsets[i]));}
 return M.samples.map(a=>{const ids=[a.i,M.parent[a.i]],w=ids[1]<0?[1,0]:[a.w,1-a.w];let p=[0,0,0],n=[0,0,0];for(let k=0;k<2;++k)if(ids[k]>=0){p=add(p,mul(add(P[ids[k]],rot(Q[ids[k]],a.p)),w[k]));n=add(n,mul(rot(Q[ids[k]],a.n),w[k]));}return {p,n};});
}
function run(seed,kind,N=24,F=120){
 const M=make(seed,kind,N,F),B=M.bases.map(b=>basisPack(...b)),Cg=M.phases.map(clockRange),Cj=M.refs.map((v,j)=>{let p=M.phases[M.group[j]][0];return clockRange(v.map(q=>p=phaseOf(B[j],q,p)));});
 const shared=B.map((b,j)=>Cg[M.group[j]].values.map(p=>fromPhase(b,p))),independent=B.map((b,j)=>Cj[j].values.map(p=>fromPhase(b,p))),compressed=M.refs.map(v=>v.map(sm3)),whole=M.refs.map(v=>v.map(q=>unit(q.map(Math.fround))));
 const CGR=M.phases.map(v=>reducedClock(v,2e-5)),CJR=M.refs.map((v,j)=>{let p=M.phases[M.group[j]][0];return reducedClock(v.map(q=>p=phaseOf(B[j],q,p)),2e-5);});
 const sharedReduced=B.map((b,j)=>CGR[M.group[j]].values.map(p=>fromPhase(b,p))),independentReduced=B.map((b,j)=>CJR[j].values.map(p=>fromPhase(b,p)));
 const R={kind,N,F,seed,models:{}};for(const [name,seq] of Object.entries({shared,independent,sharedReduced,independentReduced,compressed,whole})){
 let maxSkin=0,maxNormalRaw=0,maxNormalAngle=0,maxLocal=0,cert=0,normalCert=0,violations=0,refused=0,unsafeBaselineIntervals=0;
 const phases=name==='shared'?B.map((b,j)=>Cg[M.group[j]].values):name==='independent'?Cj.map(c=>c.values):name==='sharedReduced'?B.map((b,j)=>CGR[M.group[j]].values):name==='independentReduced'?CJR.map(c=>c.values):null;
 for(let k=0;k<F-1;++k){let lim=M.refs.map((v,j)=>phases?edgeCert(v[k],v[k+1],seq[j][k],seq[j][k+1],phases[j][k+1]-phases[j][k]):Infinity);
 let bound=lim.reduce((s,a,j)=>s+a*M.lever[j],0);if(!isFinite(bound))++refused;else {cert=Math.max(cert,bound);normalCert=Math.max(normalCert,lim.reduce((a,b)=>a+b,0));}
 if(!phases)for(let j=0;j<N;++j){let r0=M.refs[j][k],r1=M.refs[j][k+1];let c0=seq[j][k],c1=seq[j][k+1];if(dot(r0,c0)<0)r0=neg(r0);if(dot(r1,c1)<0)r1=neg(r1);if(dot(r0,r1)*dot(c0,c1)<=0)++unsafeBaselineIntervals;}
 for(const t of [0,.125,.25,.5,.75,.875,1]){
 const q0=M.refs.map(v=>slerp(v[k],v[k+1],t));
 const q1=seq.map((v,j)=>phases?fromPhase(B[j],phases[j][k]*(1-t)+phases[j][k+1]*t):slerp(v[k],v[k+1],t));
 const p0=pose(M,q0),p1=pose(M,q1);
 let skin=0;
 for(let j=0;j<N;++j){maxLocal=Math.max(maxLocal,dist(q0[j],q1[j]));skin=Math.max(skin,norm(sub(p0[j].p,p1[j].p)));maxNormalRaw=Math.max(maxNormalRaw,norm(sub(p0[j].n,p1[j].n)));if(norm(p0[j].n)>.1&&norm(p1[j].n)>.1)maxNormalAngle=Math.max(maxNormalAngle,Math.acos(clamp(dot(unit(p0[j].n),unit(p1[j].n)),-1,1)));}
 if(skin>bound+1e-9)++violations;maxSkin=Math.max(maxSkin,skin);
 }
 }
 R.models[name]={maxSkin,maxNormalRaw,maxNormalAngle,maxLocal,cert:phases?cert:null,normalCert:phases?normalCert:null,refused:phases?refused:null,violations,unsafeBaselineIntervals};
 }
 R.bytes={shared:32*N+N+5*(8+2*F),independent:32*N+N*(8+2*F),sharedReduced:32*N+N+CGR.reduce((s,c)=>s+c.bytes,0),independentReduced:32*N+CJR.reduce((s,c)=>s+c.bytes,0),smallestThree:7*N*F,full:16*N*F};return R;
}
if(typeof module!=='undefined')module.exports={run,edgeCert,make,pose,fromPhase,slerp,sphere};
