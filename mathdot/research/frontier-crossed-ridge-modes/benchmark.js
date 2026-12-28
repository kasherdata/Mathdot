"use strict";
let seed=432801;const rng=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32};
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const Q=(x,b)=>Math.round(clamp(x,0,1)*(2**b-1))/(2**b-1);
const modes=[[0,0],[0,1],[1,0],[1,1]];
function weights(x,y,j){j=clamp(j,Math.max(0,x+y-1),Math.min(x,y));return [1-x-y+j,y-j,x-j,j]}
function moments(w){return [w[2]+w[3],w[1]+w[3],w[3]]}
function normalized(q){let sum=q.reduce((s,x)=>s+x,0);return sum?q.map(x=>x/sum):[.25,.25,.25,.25]}
function gaussian(x,m,r){return Math.exp(-.5*((x-m)/r)**2)}
function density(w,A,B,r,x,y,orthogonal=false){let sum=0;for(let k=0;k<4;k++){
 let [a,b]=modes[k];let X=orthogonal?(k===0?-A:k===1?A:0):(2*a-1)*A;
 let Y=orthogonal?(k===2?-B:k===3?B:0):(2*b-1)*B;
 sum+=w[k]*gaussian(x,X,r)*gaussian(y,Y,r)}return sum}
function covGauss(w,A,B,r,x,y,orthogonal=false){let mx=0,my=0,xx=0,yy=0,xy=0;for(let k=0;k<4;k++){
 let [a,b]=modes[k];let X=orthogonal?(k===0?-A:k===1?A:0):(2*a-1)*A,Y=orthogonal?(k===2?-B:k===3?B:0):(2*b-1)*B;
 mx+=w[k]*X;my+=w[k]*Y;xx+=w[k]*X*X;yy+=w[k]*Y*Y;xy+=w[k]*X*Y}
 let u=xx-mx*mx+r*r,v=yy-my*my+r*r,z=xy-mx*my,d=u*v-z*z,dx=x-mx,dy=y-my;
 return r*r/Math.sqrt(d)*Math.exp(-.5*(v*dx*dx-2*z*dx*dy+u*dy*dy)/d)}
function axisMom(w){return [w[0]+w[1],w[1]-w[0],w[3]-w[2]]}
function axisWeights(g,dx,dy){dx=clamp(dx,-g,g);dy=clamp(dy,-(1-g),1-g);return [(g-dx)/2,(g+dx)/2,(1-g-dy)/2,(1-g+dy)/2]}
function axisQuant(m,b){return [Q(m[0],b),2*Q((m[1]+1)/2,b)-1,2*Q((m[2]+1)/2,b)-1]}
function randomWeights(type){
 let x=rng(),y=rng(),lo=Math.max(0,x+y-1),hi=Math.min(x,y),j;
 if(type==="independent")j=x*y;else if(type==="correlated")j=rng()<.5?lo:hi;else j=lo+(hi-lo)*rng();return weights(x,y,j)}
function run(type){
 seed={correlated:711913,independent:782311,binary:981233,cross:114173,misclassified:981723}[type];
 const names=["gaussian5","independent2","complete3","full4","compact8","full8","compact16","full16","final8","final16"];
 let st=Object.fromEntries(names.map(k=>[k,{sq:0,diff:0,worst:0}]));
 let n=0,tn=0,violations=0,grouping=0,invalidRaw8=0;
 for(let shot=0;shot<240;shot++){
  const A=.015+.6*rng(),B=.015+.6*rng(),r=.045+.21*rng(),qx=(rng()-.5)*3*A,qy=(rng()-.5)*3*B;
  const grid=Array.from({length:24},()=>{let w;if(type==="binary"){let k=Math.floor(rng()*4);w=modes.map((_,j)=>+(j===k))}else w=randomWeights(type);return {w,a:type==="misclassified"?A*(.7+.6*rng()):A,b:type==="misclassified"?B*(.7+.6*rng()):B}});
  let prev=null;
  for(let frame=0;frame<30;frame++){
   const x=qx+.2*A*Math.sin(frame*.14),y=qy+.2*B*Math.cos(frame*.12),lo=.3+.27*frame,L=1.2+7.4*(.5+.5*Math.sin(shot+frame*.17)),hi=lo+L,orth=type==="cross";
   let truth=0,w=[0,0,0,0],w8=w.slice(),w16=w.slice(),m=[0,0,0],m8=m.slice(),m16=m.slice();
   let split=[[0,0,0],[0,0,0]],ws=[0,0];
   for(let i=Math.floor(lo);i<Math.ceil(hi);i++){
    let t=Math.max(0,Math.min(i+1,hi)-Math.max(i,lo))/L,z=grid[i],b=orth?axisMom(z.w):moments(z.w);
    truth+=t*density(z.w,z.a,z.b,r,x,y,orth);let q8=normalized(z.w.map(v=>Q(v,8))),q16=normalized(z.w.map(v=>Q(v,16))),p8=orth?axisQuant(b,8):b.map(v=>Q(v,8)),p16=orth?axisQuant(b,16):b.map(v=>Q(v,16));
    for(let j=0;j<4;j++){w[j]+=t*z.w[j];w8[j]+=t*q8[j];w16[j]+=t*q16[j]}
    for(let j=0;j<3;j++){m[j]+=t*b[j];m8[j]+=t*p8[j];m16[j]+=t*p16[j];split[i%2][j]+=t*b[j]}ws[i%2]+=t;
   }
   let grouped=Array.from({length:3},(_,j)=>split.reduce((s,z,i)=>s+(ws[i]?ws[i]*(z[j]/ws[i]):0),0));
   grouping=Math.max(grouping,...m.map((z,i)=>Math.abs(z-grouped[i])));
   let restore=orth?axisWeights:weights;
   let wM=restore(...m),w8M=restore(...m8),w16M=restore(...m16);
   if(orth){if(Math.abs(m8[1])>m8[0]+1e-12||Math.abs(m8[2])>1-m8[0]+1e-12)invalidRaw8++}
   else if(m8[2]<Math.max(0,m8[0]+m8[1]-1)-1e-12||m8[2]>Math.min(m8[0],m8[1])+1e-12)invalidRaw8++;
   if([...wM,...w8M,...w16M].some(v=>v< -1e-12)||Math.abs(w8M.reduce((s,v)=>s+v,0)-1)>1e-12)violations++;
   let independence=orth?axisWeights(clamp(.5,Math.abs(m[1]),1-Math.abs(m[2])),m[1],m[2]):weights(m[0],m[1],m[0]*m[1]);
   const D=w=>density(w,A,B,r,x,y,orth);
   let v={gaussian5:covGauss(w,A,B,r,x,y,orth),independent2:D(independence),complete3:D(wM),full4:D(w),compact8:D(w8M),full8:D(w8),compact16:D(w16M),full16:D(w16),final8:D(restore(...(orth?axisQuant(m,8):m.map(z=>Q(z,8))))),final16:D(restore(...(orth?axisQuant(m,16):m.map(z=>Q(z,16)))))};
   let es={};for(let k of names){let e=v[k]-truth,s=st[k];s.sq+=e*e;s.worst=Math.max(s.worst,Math.abs(e));if(prev)s.diff+=(e-prev[k])**2;es[k]=e}
   n++;if(prev)tn++;prev=es;
  }
 }
 for(let s of Object.values(st)){s.rmse=Math.sqrt(s.sq/n);s.temporal=Math.sqrt(s.diff/tn)}
 return {type,n,tn,grouping,violations,invalidRaw8,st}
}
// Exact non-identifiability of marginal-only representation: full positive/negative correlation.
const wPos=[.5,0,0,.5],wNeg=[0,.5,.5,0],mP=moments(wPos),mN=moments(wNeg),x=.35,y=.5,A=x,B=y,r=.06;
const ambiguity={mP,mN,positive:density(wPos,A,B,r,x,y),negative:density(wNeg,A,B,r,x,y),independent:density(weights(.5,.5,.25),A,B,r,x,y)};
console.log(JSON.stringify({families:["correlated","independent","binary","cross","misclassified"].map(run),ambiguity},null,2));
