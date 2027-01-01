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
function preflight(data){
 const {a,b}=data;let state=0x48a213e9,n=256,ok=0;
 for(let j=0;j<n;j++){state=(Math.imul(state,1664525)+1013904223)>>>0;let idx=Math.floor(state/4294967296*N*N),x=idx%N,y=Math.floor(idx/N),wa=weights[a[idx]],wb=weights[b[idx]],bh=0,bv=0;
 for(let k=0;k<K;k++){bh+=wb[k]*TV[a[idx]][a[yidx[y][k]+x]];bv+=wa[k]*TV[b[idx]][b[y*N+xidx[x][k]]];}
 if(Math.min(bh,bv)<=eps)ok++;}
 return ok/n;
}
function selected(d){return preflight(d)>=.72?routed(d).out:bank(d);}
const reports=[];
for(let f of ['constant','axis_compatible','slow','blocks','noise','mix25','mix50','mix75']){
 let data=make(f.startsWith('mix')?'slow':f,0xb5ea1);if(f.startsWith('mix')){let d=make('noise',0x987654);let cut=Number(f.slice(3))/100;for(let y=0;y<N;y++)for(let x=0;x<N;x++)if(x/N<cut){let i=x+y*N;data.a[i]=d.a[i];data.b[i]=d.b[i]}}
 const selection=preflight(data),r=routed(data),actual=1-r.fallback/(N*N),target=bank(data),chosen=selected(data);let e=0;for(let i=0;i<chosen.length;i++)e=Math.max(e,Math.abs(target[i]-chosen[i]));if(e>eps+1e-12)throw Error('error gate');
 let times={};for(let rep=0;rep<6;rep++)for(let k=0;k<3;k++){let name=['bank','routed','selected'][(k+rep)%3],t=performance.now();let out=name==='bank'?bank(data):name==='routed'?routed(data).out:selected(data);if(!Number.isFinite(out[17]))throw Error('nonfinite');if(rep>0)(times[name]??=[]).push(performance.now()-t)}
 reports.push({f,selection,actual,route:selection>=.72?'routed':'bank',peak:e,times:Object.fromEntries(Object.entries(times).map(([k,t])=>[k,t.sort((a,b)=>a-b)[2]]))});
}
return reports;
}
const r=run();console.log(JSON.stringify(r,null,2));
