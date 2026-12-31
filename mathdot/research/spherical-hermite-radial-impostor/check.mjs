// Independent scalar radial impostor comparison. No third-party code.
"use strict";
const TAU=2*Math.PI, dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0), add=(a,b)=>a.map((x,i)=>x+b[i]), mul=(a,s)=>a.map(x=>x*s), norm=a=>Math.hypot(...a), unit=a=>mul(a,1/norm(a)), cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]], clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const faces=[[0,1,2,1],[0,1,2,-1],[1,2,0,1],[1,2,0,-1],[2,0,1,1],[2,0,1,-1]];
function frame(f,u,v){const [a,b,c,k]=faces[f],p=[0,0,0],e=[0,0,0],g=[0,0,0]; p[a]=u;p[b]=v;p[c]=k;e[a]=1;g[b]=1;const s=norm(p),n=mul(p,1/s),nu=mul(add(e,mul(n,-n[a])),1/s),nv=mul(add(g,mul(n,-n[b])),1/s),nuv=mul(add(add(mul(nu,-n[b]),mul(nv,-n[a])),mul(n,-((a===b?1:0)-n[a]*n[b])/s)),1/s);return {a,b,c,k,s,n,nu,nv,nuv}}
function basis(d){let c=d.map(Math.abs).indexOf(Math.max(...d.map(Math.abs)));let f=faces.findIndex(z=>z[2]===c&&z[3]===Math.sign(d[c]));let [a,b]=faces[f];return [f,d[a]/Math.abs(d[c]),d[b]/Math.abs(d[c])]}
const axes=[[.8,.3,.5],[-.4,.9,.1],[.2,-.5,.84]].map(unit);
const shapes=[
 {name:"smooth",waves:[[.17,2.1,0],[.07,4.3,.7],[.04,5.5,1]]},
 {name:"medium",waves:[[.10,5.5,0],[.055,9.2,.7],[.025,14,1]]},
 {name:"rough",waves:[[.09,17,0],[.045,30,.7],[.025,49,1]]},
 {name:"narrowCrater",waves:[],cap:true}
];
function signal(sh,n,nu=[0,0,0],nv=[0,0,0],nuv=[0,0,0]){
 let r=1,ru=0,rv=0,ruv=0;
 sh.waves.forEach(([A,w,phase],i)=>{let k=axes[i],t=w*dot(k,n)+phase,p=w*dot(k,nu),q=w*dot(k,nv),c=w*dot(k,nuv);r+=A*Math.sin(t);ru+=A*Math.cos(t)*p;rv+=A*Math.cos(t)*q;ruv+=A*(Math.cos(t)*c-Math.sin(t)*p*q)});
 if(sh.cap){const k=axes[0],w=100,A=-.16,t=dot(k,n),p=dot(k,nu),q=dot(k,nv),c=dot(k,nuv),E=A*Math.exp(w*(t-1));r+=E;ru+=E*w*p;rv+=E*w*q;ruv+=E*(w*w*p*q+w*c)}
 return [r,ru,rv,ruv];
}
function truth(sh,f,u,v){const t=frame(f,u,v);return signal(sh,t.n,t.nu,t.nv,t.nuv)}
function normals(f,u,v,r,ru,rv){const {a,b,c,k,s,n,nu,nv}=frame(f,u,v), G=[0,0,0];G[a]=s*ru;G[b]=s*rv;G[c]=-k*s*(u*ru+v*rv);
 const aa=dot(nu,nu),bb=dot(nu,nv),cc=dot(nv,nv),det=aa*cc-bb*bb;const metric=add(mul(nu,(cc*ru-bb*rv)/det),mul(nv,(aa*rv-bb*ru)/det));
 return {n:unit(add(mul(n,r),mul(G,-1))),delta:norm(add(G,mul(metric,-1))),det}}
function half(x){if(!x)return 0;const a=Math.abs(x);let e=Math.floor(Math.log2(a));let step=2**Math.max(-24,e-10);let z=a/step,k=Math.floor(z),f=z-k;return Math.sign(x)*step*(k+(f>.5||(f===.5&&k%2)?1:0))}
const H=t=>[2*t**3-3*t*t+1,-2*t**3+3*t*t,t**3-2*t*t+t,t**3-t*t],HD=t=>[6*t*t-6*t,6*t-6*t*t,3*t*t-4*t+1,3*t*t-2*t];
function C(t){return [-.5*t+t*t-.5*t**3,1-2.5*t*t+1.5*t**3,.5*t+2*t*t-1.5*t**3,-.5*t*t+.5*t**3]}
function CD(t){return [-.5+2*t-1.5*t*t,-5*t+4.5*t*t,.5+4*t-4.5*t*t,-t+1.5*t*t]}
function B(t){return [(1-t)**3/6,(3*t**3-6*t*t+4)/6,(-3*t**3+3*t*t+3*t+1)/6,t**3/6]}
function BD(t){return [-((1-t)**2)/2,(9*t*t-12*t)/6,(-9*t*t+6*t+3)/6,t*t/2]}
function bake(sh,N,method,bits=16){
 let scalar=method!=="hermite", pad=scalar&&method!=="bilinear"?2:1,dim=N+pad*2,h=2/N, q=bits===16?half:Math.fround, data=faces.map((_,f)=>Array.from({length:dim*dim},(_,idx)=>{let u=-1+(idx%dim-pad+.5)*h,v=-1+(Math.floor(idx/dim)-pad+.5)*h;let a=truth(sh,f,u,v);return scalar?[method==="bspline"?a[0]:q(a[0])]:[q(a[0]),q(h*a[1]),q(h*a[2]),q(h*h*a[3])]}));
 if(method==="bspline"){ // Prefilter scalar samples to interpolate cubic B-spline knots. Clamped outer endpoints.
  function line(z){let n=z.length,a=new Array(n).fill(1),b=new Array(n).fill(4),c=new Array(n).fill(1),r=z.map(x=>6*x);b[0]=5;b[n-1]=5;for(let i=1;i<n;i++){let m=a[i]/b[i-1];b[i]-=m*c[i-1];r[i]-=m*r[i-1]}r[n-1]/=b[n-1];for(let i=n-2;i>=0;i--)r[i]=(r[i]-c[i]*r[i+1])/b[i];return r;}
  for(const D of data){for(let j=0;j<dim;j++){let r=line(Array.from({length:dim},(_,i)=>D[j*dim+i][0]));for(let i=0;i<dim;i++)D[j*dim+i][0]=r[i]}for(let i=0;i<dim;i++){let r=line(Array.from({length:dim},(_,j)=>D[j*dim+i][0]));for(let j=0;j<dim;j++)D[j*dim+i][0]=q(r[j]);}}
 }
 const tex=(f,i,j)=>data[f][(j+pad)*dim+i+pad];
 function evalF(f,u,v){let X=(u+1)/h-.5,Y=(v+1)/h-.5,i=Math.floor(X),j=Math.floor(Y),x=X-i,y=Y-j,s=[0,0,0];
 if(!scalar){let a=H(x),b=H(y),da=HD(x),db=HD(y);for(let l=0;l<2;l++)for(let k=0;k<2;k++){const t=tex(f,i+k,j+l);for(let m=0;m<4;m++){const p=k+(m&1?2:0),q=l+(m&2?2:0);s[0]+=a[p]*b[q]*t[m];s[1]+=da[p]*b[q]*t[m]/h;s[2]+=a[p]*db[q]*t[m]/h}}}
 else {let lin=method==="bilinear";let fast=method==="bspline";let a=lin?[1-x,x]:fast?B(x):C(x),b=lin?[1-y,y]:fast?B(y):C(y),da=lin?[-1,1]:fast?BD(x):CD(x),db=lin?[-1,1]:fast?BD(y):CD(y),off=lin?0:-1;for(let l=0;l<b.length;l++)for(let k=0;k<a.length;k++){let t=tex(f,i+k+off,j+l+off)[0];s[0]+=a[k]*b[l]*t;s[1]+=da[k]*b[l]*t/h;s[2]+=a[k]*db[l]*t/h}}
 return s;}
 return {method,N,bits,bytes:6*dim*dim*(scalar?1:4)*bits/8,evalF};
}
let seed=983413;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}function randDir(){let z=rand()*2-1,a=rand()*TAU,k=Math.sqrt(1-z*z);return [Math.cos(a)*k,Math.sin(a)*k,z]}
const angle=(a,b)=>Math.acos(clamp(dot(a,b),-1,1))*180/Math.PI;
function evaluate(sh,M,dirs){let sr=0,sn=0,mr=0,mn=0,md=0,det=Infinity,seamR=0,seamN=0,edgeCount=0;for(const d of dirs){let [f,u,v]=basis(d),a=truth(sh,f,u,v),b=M.evalF(f,u,v),na=normals(f,u,v,...a),nb=normals(f,u,v,...b),e=a[0]-b[0],en=angle(na.n,nb.n);sr+=e*e;sn+=en*en;mr=Math.max(mr,Math.abs(e));mn=Math.max(mn,en);md=Math.max(md,na.delta,nb.delta);det=Math.min(det,na.det)}
 for(let f=0;f<6;f++)for(let t=-1;t<=1;t+=.025)for(let j=0;j<4;j++){const u=j<2?(j===0?-1:1):t,v=j>=2?(j===2?-1:1):t,F=frame(f,u,v),g=faces.findIndex(z=>z[2]=== (j<2?F.a:F.b)&&z[3]=== (j<2?u:v));let [a,b,c]=faces[g],uu=F.n[a]/Math.abs(F.n[c]),vv=F.n[b]/Math.abs(F.n[c]);const x=M.evalF(f,u,v),y=M.evalF(g,uu,vv);seamR=Math.max(seamR,Math.abs(x[0]-y[0]));seamN=Math.max(seamN,angle(normals(f,u,v,...x).n,normals(g,uu,vv,...y).n));edgeCount++}
 return {rmsRadius:Math.sqrt(sr/dirs.length),rmseNormal:Math.sqrt(sn/dirs.length),maxRadius:mr,maxNormal:mn,metricDelta:md,metricMinDet:det,seamRadius:seamR,seamAngle:seamN,edgeCount}}
function hit(sh,M,o,d,steps){const fun=t=>{let p=add(o,mul(d,t)),l=norm(p);if(l<1e-7)return -1;let [f,u,v]=basis(p);return l-(M?M.evalF(f,u,v)[0]:truth(sh,f,u,v)[0])};let last=0,prev=fun(0);for(let i=1;i<=steps;i++){let t=i*4/steps,v=fun(t);if(prev>0&&v<=0){let lo=last,hi=t;for(let j=0;j<20;j++){let m=(lo+hi)/2;if(fun(m)<=0)hi=m;else lo=m;}let p=add(o,mul(d,hi)),[f,u,w]=basis(p),v0=M?M.evalF(f,u,w):truth(sh,f,u,w);return {t:hi,n:normals(f,u,w,...v0).n};}last=t;prev=v}return null}
function rays(sh,M,views=3,grid=19){
 let mismatch=0,n=0,ts=0,nes=0,flicker=0,valid=0,last=new Map();
 for(let i=0;i<views;i++){let a=.033*i+.23,k=unit([Math.sin(a),.15,Math.cos(a)]),right=unit(cross([0,1,0],k)),up=cross(k,right),d=mul(k,-1);for(let y=0;y<grid;y++)for(let x=0;x<grid;x++){let o=add(mul(k,2),add(mul(right,2.6*(x/(grid-1)-.5)),mul(up,2.6*(y/(grid-1)-.5)))),A=hit(sh,null,o,d,96),B=hit(sh,M,o,d,96),key=x+y*grid;n++;if(!A||!B){if(!!A!==!!B)mismatch++;last.delete(key);continue;}valid++;let e=B.t-A.t;ts+=e*e;nes+=angle(A.n,B.n)**2;let p=last.get(key);if(p!==undefined)flicker+=Math.abs(e-p);last.set(key,e)}}
 return {rays:n,silhouetteMismatch:mismatch,bothHit:valid,hitRms:Math.sqrt(ts/valid),hitNormalRms:Math.sqrt(nes/valid),meanMotionErrorDiff:flicker/valid}}
function run(){const dirs=Array.from({length:2600},randDir),result=[];for(const sh of shapes){for(const M of [bake(sh,16,"hermite"),bake(sh,16,"catmull"),bake(sh,32,"bilinear"),bake(sh,32,"catmull"),bake(sh,32,"bspline"),bake(sh,16,"hermite",32),bake(sh,32,"catmull",32)]){const r=evaluate(sh,M,dirs);Object.assign(r,{shape:sh.name,method:M.method,N:M.N,bits:M.bits,bytes:M.bytes});if(M.bits===16&&(M.method==="hermite"||M.N===32))Object.assign(r,rays(sh,M));result.push(r)}}return result}
if(typeof process!=="undefined"&&process.stdout) console.log(JSON.stringify(run(),null,2));
