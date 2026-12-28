"use strict";
let seed=912378;
function rng(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
const gauss=(x,m,v)=>Math.exp(-.5*(x-m)**2/v)/Math.sqrt(2*Math.PI*v);
function squareWeight(x,L,duty){function F(t){let k=Math.floor(t);return k*duty+Math.min(t-k,duty)}return Math.max(0,Math.min(1,(F(x+L)-F(x))/L))}
function slopes(f,x,A,duty){let u=x-Math.floor(x);if(f<2)return u<duty?A:-A;if(f===2)return A*Math.sin(2*Math.PI*u);return A*(.72*Math.sin(2*Math.PI*u)+.28*Math.sin(6*Math.PI*u+.7))}
function oracle(f,x,L,A,duty,q,r){
 if(f<2){let p=squareWeight(x,L,duty);return {mean:A*(2*p-1),var:4*A*A*p*(1-p),density:p*gauss(q,A,r*r)+(1-p)*gauss(q,-A,r*r)}}
 let m=0,s=0,g=0,N=512;for(let i=0;i<N;i++){let v=slopes(f,x+L*(i+.5)/N,A,duty);m+=v;s+=v*v;g+=gauss(q,v,r*r)}
 m/=N;return {mean:m,var:Math.max(0,s/N-m*m),density:g/N}
}
function run(stress){seed=stress?88711:912378;let out=[];
for(let f=0;f<4;f++){let err=[0,0,0,0],tem=[0,0,0,0],worst=[0,0,0,0],n=0,tn=0,route=0;
for(let shot=0;shot<100;shot++){let A=.08+.62*rng(),duty=f===0?.5:f===1?.15+.3*rng():.5,r=.045+.25*rng(),L=stress?.15+2*rng():2+8*rng(),x=rng()*4,q0=(rng()-.5)*3*A,speed=.015+.2*rng(),angle=rng()*Math.PI;let prev=null;
for(let t=0;t<32;t++){let q=q0+.16*A*Math.sin(t*.18+angle),o=oracle(f,x+t*speed,L,A,duty,q,r),truth=o.density,base=gauss(q,o.mean,o.var+r*r),a=Math.sqrt(o.var),dual=.5*(gauss(q,o.mean-a,r*r)+gauss(q,o.mean+a,r*r));let amplitude=Math.sqrt(o.mean**2+o.var),p=amplitude>1e-12?Math.max(0,Math.min(1,.5*(1+o.mean/amplitude))):.5;let moments=p*gauss(q,amplitude,r*r)+(1-p)*gauss(q,-amplitude,r*r);let chosen=f<2;route+=chosen;
let e=[base-truth,dual-truth,moments-truth,(chosen?moments:base)-truth].map(y=>y*r*Math.sqrt(2*Math.PI)); // dimensionless peak relative to unfiltered lobe.
for(let j=0;j<4;j++){err[j]+=e[j]**2;worst[j]=Math.max(worst[j],Math.abs(e[j]));if(prev)tem[j]+=(e[j]-prev[j])**2}
n++;if(prev)tn++;prev=e;}
}
out.push({family:f,n,tn,route,rmse:err.map(x=>Math.sqrt(x/n)),temporal:tem.map(x=>Math.sqrt(x/tn)),worst});
}return out}
function quantization(){seed=887319;let st={8:{sq:0,max:0},16:{sq:0,max:0}},n=0;
for(let i=0;i<20000;i++){let A=.005+.695*rng(),p=rng(),r=.03+.25*rng(),q=(rng()-.5)*2*A;let m=A*(2*p-1),s=A*A,truth=p*gauss(q,A,r*r)+(1-p)*gauss(q,-A,r*r);
for(let bits of [8,16]){let levels=2**bits-1,M=2*Math.round((m+1)*levels/2)/levels-1,S=Math.round(s*levels)/levels,a=Math.sqrt(S),prob=a>1e-12?Math.max(0,Math.min(1,.5*(1+M/a))):.5;
let err=(prob*gauss(q,a,r*r)+(1-prob)*gauss(q,-a,r*r)-truth)*r*Math.sqrt(2*Math.PI);st[bits].sq+=err*err;st[bits].max=Math.max(st[bits].max,Math.abs(err))}
n++}for(let v of Object.values(st))v.rmse=Math.sqrt(v.sq/n);return {n,st}}
console.log(JSON.stringify({quantization:quantization(),methods:["gaussian_moments","symmetric_two_modes","two_fixed_slope_moments","authored_guarded_hybrid"],normal:run(false),stress:run(true)},null,2))
