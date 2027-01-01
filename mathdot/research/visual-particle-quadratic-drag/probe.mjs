"use strict";
// Visual particle drag, not rigid-body or collision solver. Normalized synthetic units.
let seed=typeof process!=="undefined"&&process.argv[2]==="heldout"?0x7983cea1:0x7b164b8f;
const initialSeed=seed;const rnd=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
const EPS=.001,len=u=>Math.hypot(...u),add=(a,b)=>a.map((v,i)=>v+b[i]),scale=(a,b)=>a.map(x=>x*b),dif=(a,b)=>len(a.map((v,i)=>v-b[i]));
function stepLegacy(v,k,h,cut=true){let s=len(v);if(!s||cut&&s<=EPS)return v.slice();return scale(v,Math.max(0,s-k*s*s*h)/s)}
function stepExact(v,k,h,cut=true){let s=len(v);if(!s||cut&&s<=EPS)return v.slice();let q=s/(1+k*s*h);return scale(v,(cut?Math.max(EPS,q):q)/s)}
function analytic(v,K,cut){let s=len(v);if(!s||cut&&s<=EPS)return v.slice();let q=s/(1+s*K);return scale(v,(cut?Math.max(EPS,q):q)/s)}
function purePosition(v,k,t,cut){let s=len(v);if(!s)return [0,0,0];if(k===0||cut&&s<=EPS)return scale(v,t);if(cut){let cross=(1/EPS-1/s)/k;if(cross<t)return scale(v,(Math.log1p(k*s*cross)/k+EPS*(t-cross))/s)}
return scale(v,Math.log1p(k*s*t)/(k*s))}
function rk4(state,g,k,h,n){let x=state.slice(),dt=h/n;function fun(y){let v=y.slice(3),s=len(v);return [...v,...g.map((a,i)=>a-k*s*v[i])]}for(let j=0;j<n;j++){let a=fun(x),b=fun(add(x,scale(a,dt/2))),c=fun(add(x,scale(b,dt/2))),d=fun(add(x,scale(c,dt)));x=add(x,a.map((v,i)=>dt*(v+2*b[i]+2*c[i]+d[i])/6))}return x}
function integrate(v,g,k,h,frames,kind,cut){let u=v.slice(),p=[0,0,0],max=0,stopped=false;for(let j=0;j<frames;j++){let q=k[j]??k[0];
if(kind==="strang"){u=add(u,scale(g,h/2));u=stepExact(u,q,h,cut);u=add(u,scale(g,h/2))}
else if(kind==="sub4"){for(let l=0;l<4;l++){u=add(u,scale(g,h/4));u=stepLegacy(u,q,h/4,cut);p=add(p,scale(u,h/4))}continue}
else{u=add(u,scale(g,h));u=kind==="exact"?stepExact(u,q,h,cut):stepLegacy(u,q,h,cut)}
p=add(p,scale(u,h));if(len(u)===0)stopped=true;
}
return{u,p,stopped}}
function mk(f){let h=[1/120,1/60,1/30,1/15][Math.floor(rnd()*4)],frames=8+Math.floor(rnd()*25),s,k,g=[0,0,0],cut=true;
if(f==="pure_mild"){s=.2+10*rnd();k=.02+.5*rnd()}
else if(f==="pure_stiff"){s=5+75*rnd();k=.5+4.5*rnd()}
else if(f==="pure_threshold"){s=.0002+.002*rnd();k=.5+4.5*rnd();frames=64+Math.floor(rnd()*64)}
else if(f==="curve_drag"){s=1+20*rnd();k=.2+3*rnd()}
else{cut=false;s=.1+18*rnd();k=f==="forced_stiff"?.5+4.5*rnd():.01+.5*rnd();g=f==="forced_collinear"?[0,-(2+15*rnd()),0]:[(rnd()-.5)*18,-(1+12*rnd()),(rnd()-.5)*8]}
let a=f==="forced_collinear"?-Math.PI/2:rnd()*2*Math.PI,v=[s*Math.cos(a),s*Math.sin(a),0];let ks=Array.from({length:frames},(_,j)=>f==="curve_drag"?k*(.2+(.8*j/frames)**2):k);
return {v,g,k,ks,h,frames,cut}}
const results=[];let pureViolations=0,referenceBad=0;
for(let f of ["pure_mild","pure_stiff","pure_threshold","curve_drag","forced_collinear","forced_crosswind","forced_stiff"]){let st={family:f,cases:128,referenceMaxDiff:0,methods:Object.fromEntries(["legacy","exact","sub4","strang"].map(k=>[k,{speedRMSE:0,velocityRMSE:0,positionRMSE:0,maxVelocity:0,maxPosition:0,stopped:0,strictWins:0,strictLosses:0}]))};
for(let q=0;q<128;q++){let d=mk(f),{v,g,k,ks,h,frames,cut}=d;let pure=f.startsWith("pure")||f==="curve_drag",ref;
if(pure){let time=h*frames,u=analytic(v,h*ks.reduce((a,b)=>a+b,0),cut),p;
if(f==="curve_drag"){let p0=[0,0,0],u0=v.slice();for(let j=0;j<frames;j++){p0=add(p0,purePosition(u0,ks[j],h,cut));u0=analytic(u0,ks[j]*h,cut)}p=p0}else p=purePosition(v,k,time,cut);
ref={u,p}}
else{let a=[0,0,0,...v],b=a.slice();for(let j=0;j<frames;j++){a=rk4(a,g,ks[j],h,64);b=rk4(b,g,ks[j],h,128)}let E=dif(a,b);st.referenceMaxDiff=Math.max(st.referenceMaxDiff,E);if(E>1e-4)referenceBad++;ref={u:b.slice(3),p:b.slice(0,3)}}
let methods={};for(let key in st.methods){let r=integrate(v,g,ks,h,frames,key,cut),speed=Math.abs(len(r.u)-len(ref.u)),vel=dif(r.u,ref.u),pos=dif(r.p,ref.p);methods[key]={vel,pos};let z=st.methods[key];z.speedRMSE+=speed*speed;z.velocityRMSE+=vel*vel;z.positionRMSE+=pos*pos;z.maxVelocity=Math.max(z.maxVelocity,vel);z.maxPosition=Math.max(z.maxPosition,pos);if(r.stopped)z.stopped++;if(pure&&key==="exact"&&vel>1e-10)pureViolations++}
for(let key of ["exact","sub4","strang"]){if(methods[key].vel<methods.legacy.vel-1e-12)st.methods[key].strictWins++;if(methods[key].vel>methods.legacy.vel+1e-12)st.methods[key].strictLosses++}
}
for(let z of Object.values(st.methods))for(let key of ["speedRMSE","velocityRMSE","positionRMSE"])z[key]=Math.sqrt(z[key]/128);results.push(st)}
const negative={legacyStop:stepLegacy([20,0,0],5,.1),exactNonstop:stepExact([20,0,0],5,.1),thresholdLegacy:stepLegacy([.0010001,0,0],5,.1),thresholdExact:stepExact([.0010001,0,0],5,.1),zeroExact:stepExact([0,0,0],5,.1)};
if(pureViolations||referenceBad)throw Error("oracle failed "+pureViolations+" "+referenceBad);
const F=Math.fround;
function fq(v,k,h){if(!(v.every(x=>Number.isFinite(x)&&Math.abs(x)<=4096)&&k>=0&&k<=5&&h>=0&&h<=.25))return null;
let s=F(Math.sqrt(F(F(F(v[0]*v[0])+F(v[1]*v[1]))+F(v[2]*v[2]))));if(s<=F(EPS))return v.slice();let a=F(F(k*s)*h),den=F(1+a),ratio=Math.max(F(1/den),F(F(EPS)/s));return v.map(x=>F(x*ratio))}
let f32={cases:10000,maxRelative:0,maxPartition:0,aboveThresholdViolations:0,nonfinite:0};
for(let i=0;i<f32.cases;i++){let a=2**(-12+24*rnd()),v=[F((rnd()-.5)*a),F((rnd()-.5)*a),F((rnd()-.5)*a)],k=F(5*rnd()),h=F(.25*rnd()),q=fq(v,k,h);if(!q||!q.every(Number.isFinite)){f32.nonfinite++;continue}let ref=analytic(v,k*h,true),err=dif(q,ref)/Math.max(len(ref),1e-30);f32.maxRelative=Math.max(f32.maxRelative,err);let sub=v;for(let j=0;j<4;j++)sub=fq(sub,k,F(h/4));f32.maxPartition=Math.max(f32.maxPartition,dif(q,sub)/Math.max(len(ref),1e-30));if(len(v)>.00101&&len(q)<.0009999)f32.aboveThresholdViolations++}
const corners=[[4096,4096,4096],[-4096,4096,-4096],[0,0,0],[F(.001),0,0],[F(.0010001),0,0],[F(.0009999),0,0]];f32.cornerCases=corners.length*4;f32.cornerBad=0;for(let v of corners)for(let k of [0,5])for(let h of [0,.25]){let q=fq(v,k,h),r=analytic(v,k*h,true);if(!q||!q.every(Number.isFinite)||dif(q,r)>2e-6*Math.max(len(r),1e-30))f32.cornerBad++}
f32.refusals=[fq([Infinity,0,0],1,.1),fq([8192,0,0],1,.1),fq([1,0,0],-1,.1),fq([1,0,0],1,.5)].every(x=>x===null);
if(f32.cornerBad||f32.nonfinite||f32.aboveThresholdViolations||!f32.refusals)throw Error("f32 guard test failed");
console.log(JSON.stringify({initialSeed,results,pureViolations,referenceBad,negative,f32},null,2));