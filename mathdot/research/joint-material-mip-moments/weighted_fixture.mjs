// Exact V8-tested function body with a Node file-input wrapper.
// node this-file.mjs [dfg-rne-128x129.rg16f] > rerun.json
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
const path=process.argv[2]||new URL("../native-dfg-compact/dfg-rne-128x129.rg16f",import.meta.url);
const rawBytes=readFileSync(path), sha=b=>createHash("sha256").update(b).digest("hex");
if(rawBytes.length!==66048||sha(rawBytes)!=="6bfa6b24e8df2ec66c57effcd3550f4754bcdd6be0a470f09a52192b61067769"||sha(rawBytes.subarray(0,65536))!=="2a4295d0a511e9bf5f734d9c1d7d56a07def1b7493e9406e1712e5b0a7e5a9a1")throw Error("incorrect validated synthetic DFG");
function experiment(raw){

const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),mix=(a,b,t)=>a*(1-t)+b*t,
dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),unit=a=>{let l=Math.hypot(...a);return a.map(x=>x/l);},
add=(a,b)=>a.map((x,i)=>x+b[i]),scale=(a,s)=>a.map(x=>x*s),v3=x=>[x,x,x];
const half=x=>x<1024?x*2**-24:(1+(x%1024)/1024)*2**((x>>10)-15);
const T=[];for(let i=0;i<65536;i+=4)T.push([half(raw[i]+256*raw[i+1]),half(raw[i+2]+256*raw[i+3])]);
function sample(v,r){let x=clamp(128*v-.5,0,127),y=clamp(128*(1-r)-.5,0,127),i=Math.floor(x),j=Math.floor(y),u=x-i,t=y-j;let a=T[j*128+i],b=T[j*128+Math.min(i+1,127)],c=T[Math.min(j+1,127)*128+i],d=T[Math.min(j+1,127)*128+Math.min(i+1,127)];return [0,1].map(k=>mix(mix(a[k],b[k],u),mix(c[k],d[k],u),t));}
function params(t){let {a,m,s}=t,f=a.map(c=>mix(.16*s*s,c,m)),fd=clamp(16.5*(f[0]+f[1]+f[2]),m,1),fe=clamp(50*f[1],m,1);return {f,fd,fe,d:scale(a,1-m)};}
function kernel(n,l,v,r){let h=unit(add(l,v)),nl=Math.max(0,dot(n,l)),nv=Math.max(.0001,dot(n,v)),nh=clamp(dot(n,h)),lh=clamp(dot(l,h)),a=r*r,z=1-nh*nh+a*a*nh*nh,D=a*a/(Math.PI*z*z),G=.5/mix(2*nl*nv,nl+nv,a),t=(1-lh)**5,[A,B]=sample(nv,r),K=1/B-1;
return {q:nl*D*G,t,A,B,K,lam:nl/Math.PI};}
function shade(t,l,v){let {f,fd,fe,d}=params(t),{q,t:k,A,B,K,lam}=kernel(t.n,l,v,t.r);return {direct:f.map((x,i)=>q*(1+K*x)*(x*(1-k)+fd*k)+lam*d[i]),env:f.map((x,i)=>(1+K*x)*((B-A)*x+fe*A)+.25*d[i])};}
function moment(ts){let mean={a:[0,0,0],m:0,s:0,r:0,n:[0,0,0]},D=[0,0,0],M1=[0,0,0],M2=[0,0,0],fdMin=1,feMin=1,rmin=1,rmax=0,nmin=1;
for(let p of ts){let w=p.w,{f,fd,fe,d}=params(p);mean.a=add(mean.a,scale(p.a,w));mean.m+=w*p.m;mean.s+=w*p.s;mean.r+=w*p.r;mean.n=add(mean.n,scale(p.n,w));D=add(D,scale(d,w));M1=add(M1,scale(f,w));M2=add(M2,scale(f.map(x=>x*x),w));fdMin=Math.min(fdMin,fd);feMin=Math.min(feMin,fe);rmin=Math.min(rmin,p.r);rmax=Math.max(rmax,p.r);nmin=Math.min(nmin,dot(ts[0].n,p.n));}
mean.n=unit(mean.n);return {mean,D,M1,M2,ok:fdMin>=1&&feMin>=1&&rmax-rmin<1e-12&&nmin>1-1e-12};}
function hround(x){if(x===0)return 0;let step=Math.max(2**-24,2**(Math.floor(Math.log2(x))-10)),z=x/step,n=Math.floor(z),f=z-n;return (n+(f>.5||(f===.5&&n%2)?1:0))*step;}
function mshade(m,l,v,quant=false){let {D,M1,M2,mean}=m;if(quant){D=D.map(hround);M1=M1.map(hround);M2=M2.map(hround);}let {q,t,A,B,K,lam}=kernel(mean.n,l,v,mean.r);return {direct:M1.map((x,i)=>q*((1-t)*x+t+K*((1-t)*M2[i]+t*x))+lam*D[i]),env:M1.map((x,i)=>A+(B-A)*x+K*(A*x+(B-A)*M2[i])+.25*D[i])};}
function ref(ts,l,v){let y={direct:v3(0),env:v3(0)};for(let t of ts){let s=shade(t,l,v);for(let k of ['direct','env'])y[k]=add(y[k],scale(s[k],t.w));}return y;}
let state=0x180c7f41;function rnd(){state=(Math.imul(state,1664525)+1013904223)>>>0;return state/2**32;}
function range(a,b){return mix(a,b,rnd());}function dir(){let z=range(.08,1),p=range(0,2*Math.PI);return [Math.sqrt(1-z*z)*Math.cos(p),Math.sqrt(1-z*z)*Math.sin(p),z];}
const groups=['flat_color','binary_metal','mixed_metal','continuous_color_spec','variable_rough','variable_normal','dark_f90','mixed_rough_normal'];const stats={};let worst=[];
for(let g of groups){let s=stats[g]={n:0,guardAccepted:0};for(let c=0;c<256;c++){let N=32,rr=range(.08,.95),ts=[],sum=0,constant=[range(.05,1),range(.05,1),range(.05,1)],mc=rnd(),sc=range(.4,.8);for(let i=0;i<N;i++){let a=[range(.05,.95),range(.05,.95),range(.05,.95)],m=mc,r=rr,n=[0,0,1],spec=sc;
if(g==='flat_color'){a=constant;m=mc;}
if(g==='binary_metal'){m=rnd()<.35?1:0;a=m?[range(.4,1),range(.22,.8),range(.08,.3)]:[range(.05,.2),range(.05,.3),range(.05,.2)];spec=.5;}
if(g==='mixed_metal'){m=rnd();spec=.5;}
if(g==='continuous_color_spec'){m=rnd();spec=range(.4,.9);}
if(g==='variable_rough'||g==='mixed_rough_normal'){m=rnd();r=range(.06,.95);}
if(g==='variable_normal'||g==='mixed_rough_normal'){m=rnd();n=unit([range(-.38,.38),range(-.38,.38),1]);}
if(g==='dark_f90'){m=rnd();a=[range(0,.035),range(0,.035),range(0,.035)];spec=range(.02,.28);}
let w=range(.1,1);sum+=w;ts.push({a,m,s:spec,r,n,w});}ts.forEach(t=>t.w/=sum);let l=dir(),v=dir();if(c%8===0)l=[-v[0],-v[1],v[2]];let truth=ref(ts,l,v),mom=moment(ts),base=shade(mom.mean,l,v),raw=mshade(mom,l,v),quant=mshade(mom,l,v,true),hybrid=mom.ok?raw:base;s.n++;if(mom.ok)s.guardAccepted++;
for(let k of ['direct','env']){let e=x=>Math.max(...x[k].map((z,i)=>Math.abs(z-truth[k][i])))/(1+Math.max(...truth[k]));let e0=e(base),e1=e(raw),e2=e(quant),eh=e(hybrid);let row=s[k]??={sumBase:0,sumMoment:0,sumQuant:0,sumHybrid:0,maxBase:0,maxMoment:0,maxQuant:0,maxHybrid:0,rawWorse:0,quantWorse001:0,hybridWorse:0};row.sumBase+=e0;row.sumMoment+=e1;row.sumQuant+=e2;row.sumHybrid+=eh;row.maxBase=Math.max(row.maxBase,e0);row.maxMoment=Math.max(row.maxMoment,e1);row.maxQuant=Math.max(row.maxQuant,e2);row.maxHybrid=Math.max(row.maxHybrid,eh);if(e1>e0+1e-12)row.rawWorse++;if(e2>e0+.001)row.quantWorse001++;if(eh>e0+1e-12)row.hybridWorse++;if(e1-e0>.05)worst.push({g,k,c,delta:e1-e0,e0,e1,accepted:mom.ok});}
}for(let k of ['direct','env'])for(let x of ['sumBase','sumMoment','sumQuant','sumHybrid'])s[k][x]/=s.n;}
worst.sort((a,b)=>b.delta-a.delta);return {stats,worst:worst.slice(0,12)};

}
console.log(JSON.stringify(experiment(Array.from(rawBytes)),null,2));
