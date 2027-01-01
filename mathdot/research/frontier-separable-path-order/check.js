"use strict";
function run() {
const N=96,R=6,K=2*R+1,B=8, sig=[.45,.65,.9,1.25,1.7,2.3,3.1,4.2],eps=.01;
const weights=sig.map(s=>{let w=Array.from({length:K},(_,i)=>Math.exp(-.5*((i-R)/s)**2));let t=w.reduce((a,b)=>a+b);return w.map(x=>x/t)});
const TV=weights.map(a=>weights.map(b=>.5*a.reduce((s,v,i)=>s+Math.abs(v-b[i]),0)));
let rng=0;function random(){rng=(Math.imul(rng,1664525)+1013904223)>>>0;return rng/4294967296}
const xidx=Array.from({length:N},(_,x)=>Array.from({length:K},(_,i)=>(x+i-R+N)%N));
const yidx=xidx.map(a=>a.map(y=>y*N));
function make(f,s){
 rng=s;let I=new Float64Array(N*N),a=new Uint8Array(N*N),b=new Uint8Array(N*N);
 for(let y=0;y<N;y++)for(let x=0;x<N;x++){
 let i=x+y*N, u=x/N,v=y/N;
 let z=.5+.18*Math.sin(19*u+4*Math.sin(6*v))+.13*Math.cos(27*v-8*u)+.12*(random()-.5)+.07*Math.sign(Math.sin(31*u)*Math.sin(28*v));
 I[i]=Math.max(0,Math.min(1,z));
 const q=t=>Math.max(0,Math.min(B-1,Math.floor(t)));
 if(f==='constant'){a[i]=3;b[i]=4;}
 else if(f==='axis_compatible'){a[i]=q(4+3.5*Math.sin(2*Math.PI*u));b[i]=q(4+3.5*Math.cos(2*Math.PI*v));}
 else if(f==='h_only_safe'){a[i]=q(4+3*Math.sin(2*Math.PI*u));b[i]=q(4+3*Math.sin(8*Math.PI*u+5*Math.PI*v));}
 else if(f==='v_only_safe'){a[i]=q(4+3*Math.sin(5*Math.PI*u+8*Math.PI*v));b[i]=q(4+3*Math.cos(2*Math.PI*v));}
 else if(f==='slow'){a[i]=q(4+3*Math.sin(2*Math.PI*(u+.4*v)));b[i]=q(4+3*Math.cos(2*Math.PI*(v-.35*u)));}
 else if(f==='blocks'){a[i]=q(4+3*Math.sin((x>>4)+2*(y>>4)));b[i]=q(4+3*Math.cos(2*(x>>4)+(y>>4)));}
 else if(f==='noise'){a[i]=Math.floor(B*random());b[i]=Math.floor(B*random());}
 else throw Error(f);
 }
 return {I,a,b};
}
function exactAt(I,wa,wb,x,y){
 let s=0;const xx=xidx[x],yy=yidx[y];
 for(let j=0;j<K;j++){let row=0,off=yy[j];for(let k=0;k<K;k++)row+=wa[k]*I[off+xx[k]];s+=wb[j]*row;}
 return s;
}
function direct({I,a,b}){let out=new Float64Array(N*N);
 for(let y=0;y<N;y++)for(let x=0;x<N;x++){let i=x+y*N;out[i]=exactAt(I,weights[a[i]],weights[b[i]],x,y)}
 return out;
}
function bank({I,a,b}){let H=Array.from({length:B},()=>new Float64Array(N*N)),out=new Float64Array(N*N);
 for(let t=0;t<B;t++){const w=weights[t];for(let y=0;y<N;y++)for(let x=0;x<N;x++){let s=0,off=y*N;for(let k=0;k<K;k++)s+=w[k]*I[off+xidx[x][k]];H[t][off+x]=s;}}
 for(let y=0;y<N;y++)for(let x=0;x<N;x++){let i=x+y*N,z=0,h=H[a[i]],w=weights[b[i]];for(let k=0;k<K;k++)z+=w[k]*h[yidx[y][k]+x];out[i]=z;}
 return out;
}
function routed(data,diagnostic=false){const {I,a,b}=data,H=new Float64Array(N*N),V=new Float64Array(N*N),out=new Float64Array(N*N);
 let hCount=0,vCount=0,fallback=0;
 const bounds=diagnostic?new Array(N*N):null,raw=diagnostic?new Array(N*N):null;
 for(let y=0;y<N;y++)for(let x=0;x<N;x++){let i=x+y*N,h=0,v=0,wa=weights[a[i]],wb=weights[b[i]];
 for(let k=0;k<K;k++){h+=wa[k]*I[y*N+xidx[x][k]];v+=wb[k]*I[yidx[y][k]+x];}
 H[i]=h;V[i]=v;}
 for(let y=0;y<N;y++)for(let x=0;x<N;x++){let i=x+y*N,wa=weights[a[i]],wb=weights[b[i]],ha=TV[a[i]],vb=TV[b[i]],bh=0,bv=0,h=0,v=0;
 for(let k=0;k<K;k++){let j=yidx[y][k]+x,l=y*N+xidx[x][k];bh+=wb[k]*ha[a[j]];bv+=wa[k]*vb[b[l]];}
 if(diagnostic){for(let k=0;k<K;k++){h+=wb[k]*H[yidx[y][k]+x];v+=wa[k]*V[y*N+xidx[x][k]];}bounds[i]=[bh,bv];raw[i]=[h,v];}
 if(bh<=eps&&bh<=bv){if(!diagnostic)for(let k=0;k<K;k++)h+=wb[k]*H[yidx[y][k]+x];out[i]=h;hCount++;}
 else if(bv<=eps){if(!diagnostic)for(let k=0;k<K;k++)v+=wa[k]*V[y*N+xidx[x][k]];out[i]=v;vCount++;}
 else {out[i]=exactAt(I,wa,wb,x,y);fallback++;}
 }
 return {out,hCount,vCount,fallback,bounds,raw};
}
const families=['constant','axis_compatible','h_only_safe','v_only_safe','slow','blocks','noise'];
const rows=[];let violations=0,routeViolations=0,bankError=0,ambiguous=0;
for(const f of families){
 const scores={f,n:0,h:0,v:0,reject:0,rms:0,peak:0,hRms:0,vRms:0,agreementWrong:0};
 for(let j=0;j<3;j++){
   const d=make(f,0x48ff00+131*j),ex=direct(d),ba=bank(d),rv=routed(d,true);
   scores.h+=rv.hCount;scores.v+=rv.vCount;scores.reject+=rv.fallback;
   for(let i=0;i<ex.length;i++){
     let e=Math.abs(rv.out[i]-ex[i]),eh=Math.abs(rv.raw[i][0]-ex[i]),ev=Math.abs(rv.raw[i][1]-ex[i]);scores.n++;scores.rms+=e*e;scores.peak=Math.max(scores.peak,e);scores.hRms+=eh*eh;scores.vRms+=ev*ev;
     if(e>eps+1e-12)routeViolations++;
     if(eh>rv.bounds[i][0]+1e-12||ev>rv.bounds[i][1]+1e-12)violations++;
     bankError=Math.max(bankError,Math.abs(ba[i]-ex[i]));
     if(Math.abs(rv.raw[i][0]-rv.raw[i][1])<.001&&Math.min(eh,ev)>eps){scores.agreementWrong++;ambiguous++;}
   }
 }
 scores.rms=Math.sqrt(scores.rms/scores.n);scores.hRms=Math.sqrt(scores.hRms/scores.n);scores.vRms=Math.sqrt(scores.vRms/scores.n);
 // Rough weight operations, not FLOP count, setup or memory.
 scores.fmaPerOutput=(2*K+2*K)+((scores.h+scores.v)*K+scores.reject*(K*K+K))/scores.n;
 rows.push(scores);
}
let d=make('constant',1);d.I.fill(0);d.a.fill(7);d.b.fill(7);
let x=48,y=48,i=x+y*N;d.a[i]=2;d.b[i]=2;d.I[(x+1)+(y+1)*N]=1;
let ex=direct(d),rv=routed(d,true);
let negative={ref:ex[i],HV:rv.raw[i][0],VH:rv.raw[i][1],boundHV:rv.bounds[i][0],boundVH:rv.bounds[i][1],routed:rv.out[i]};
let timings={};for(let f of ['constant','axis_compatible','slow','noise']){let d=make(f,0x77aa);let r={};let checks=0;for(let rep=0;rep<7;rep++)for(let k=0;k<3;k++){let name=['direct','bank','routed'][(k+rep)%3],t=performance.now();const a=name==='direct'?direct(d):name==='bank'?bank(d):routed(d).out;checks+=a[rep+2];let dt=performance.now()-t;if(rep>1)(r[name]??=[]).push(dt);}timings[f]=Object.fromEntries(Object.entries(r).map(([name,t])=>[name,t.sort((a,b)=>a-b)[2]]));timings[f].checksum=checks;}
return {N,K,B,eps,rows,violations,routeViolations,bankError,ambiguous,negative,timings};
}
const results=run();if(results.violations||results.routeViolations||results.bankError>1e-12||Math.abs(results.negative.HV-results.negative.VH)>1e-12||Math.abs(results.negative.HV-results.negative.ref)<=results.eps)throw Error(JSON.stringify(results));console.log(JSON.stringify(results,null,2));

