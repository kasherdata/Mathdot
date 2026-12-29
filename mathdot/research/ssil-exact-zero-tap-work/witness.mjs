// Numeric source baseline constants from Intel SSIL-derived shader:
// Copyright (c) 2016, Intel Corporation.
// Permission is hereby granted, free of charge, to any person obtaining a copy
// of this software and associated documentation files (the "Software"), to deal
// in the Software without restriction, including without limitation the rights
// to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies
// of the Software, and to permit persons to whom the Software is furnished to
// do so, subject to the following conditions:
// The above copyright notice and this permission notice shall be included in
// all copies or substantial portions of the Software.
// THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
// IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
// FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
// AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
// LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
// OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
// THE SOFTWARE.
// Source-shaped SSIL finite-input zero-work witness (CPU only).
const PAT=[[0.78488064,0.56661671,1.5],[0.26022232,-0.29575172,1.5],[0.10459357,0.08372527,1.11],[-0.682868,0.04963045,1.09],[-0.13570161,-0.64190155,1.25],[-0.26193795,-0.08205118,0.67],[-0.61177456,0.66664219,0.71],[0.43675563,0.25119025,0.61],[0.07884444,0.86618668,0.64],[-0.12790935,-0.29869005,0.6],[-0.04031125,0.02413622,0.6],[0.16201244,-0.52851415,0.79]],W=32,H=16,f=Math.fround;
const plus=(a,b)=>f(f(a)+f(b)),mul=(a,b)=>f(f(a)*f(b)),div=(a,b)=>f(f(a)/f(b));
const dot=(a,b)=>plus(plus(mul(a[0],b[0]),mul(a[1],b[1])),mul(a[2],b[2]));
const norm=a=>{let l=f(Math.sqrt(dot(a,a)));return a.map(v=>div(v,l))};const sat=x=>f(Math.max(0,Math.min(1,x)));
const ss=a=>{let t=sat(div(a,.1));return mul(mul(t,t),plus(3,-mul(2,t)))};
function sample(type,x,y,scale,held){
 let u=x/scale,v=y/scale,z=4,n=[0,0,-1],gx=0,gy=0;
 switch(type){
 case 'flat':break;
 case 'slope':z+=.15*u+.09*v;gx=.15;gy=.09;break;
 case 'bowl':z+=.06*(u*u+.5*v*v);gx=.12*u;gy=.06*v;break;
 case 'steps':{let i=Math.floor((x+(held?5:0))/11),j=Math.floor((y+3)/17);z+= ((i+2*j)%4)*.23;if((x+(held?5:0))%11===0)n=[-1,0,0];}break;
 case 'columns':if((x+(held?7:0))%17<6){z-=.65;if(x%17===1)n=[1,0,0];}break;
 case 'clutter':z+=.43*Math.sin(.27*x+.21*y)+.28*Math.sin(x*.89-y*.71);n=[Math.sin(.43*x),Math.cos(.51*y),-.4];break;
 case 'foliage':z+=.8*Math.sin(.29*x+.31*y)*Math.cos(.79*x-.28*y);n=[Math.sin(x*.71+y*.31),Math.cos(y*.52-x*.19),-.14];break;
 }
 if(gx||gy)n=[gx,gy,-1];n=norm(n);
 let c=[.2+Math.abs(Math.sin(x*.21))*3, .35+Math.abs(Math.cos(y*.32))*7, .1+Math.abs(Math.sin(y*.34+x*.28))*15].map(v=>f(v*(held?65:2)));
 return {p:[f((x-W/2)/scale),f((y-H/2)/scale),f(z)],n,c};
}
function pre(center,hit,pw,q){
 let d=hit.p.map((v,i)=>plus(v,-mul(center.p[i],.99))), ls=dot(d,d),nd=div(dot(center.n,d),f(Math.sqrt(ls)));
 let obs=mul(f(Math.max(0,plus(nd,-.05))),f(Math.max(0,plus(1,-ls))));
 let w=1;if(q>=1)w=plus(mul(.8,sat(plus(2,-f(Math.max(0,-d[2]))))),.2);
 w=mul(w,pw);return {d,obs,w};
}
function factor(a,hit,reject){let t=ss(-dot(hit.n,norm(a.d)));return plus(mul(1,plus(1,-reject)),mul(t,reject))}
function color(a,hit,nf){let den=plus(1,dot(hit.c,[.299,.587,.114]));return hit.c.map(c=>mul(mul(mul(div(c,den),a.obs),a.w),nf))}
const accum=(a,b,alpha,w)=>[plus(a[0],b[0]),plus(a[1],b[1]),plus(a[2],b[2]),plus(a[3],alpha),plus(a[4],w)];
const same=(a,b)=>a===b||(Number.isNaN(a)&&Number.isNaN(b));
const report={};
for(let held of [false,true])for(let type of ['flat','slope','bowl','steps','columns','clutter','foliage'])for(let quality of [0,1,2])for(let reject of [0,.5,1]){
 let count=quality===0?3:quality===1?5:12,stats={pixels:0,taps:0,skipN:0,skipC:0,diff:0,allSkipWaveN:0,allSkipWaveC:0,waves:0,allZeroPixels:0,badFinite:0};
 for(let scale of (held?[5,23]:[8,16])){
 let pixels=Array.from({length:W*H},(_,i)=>sample(type,i%W,i/W|0,scale,held));
 for(let pass=0;pass<4;pass++){
  let N=new Uint8Array(W*H/32*count*2),C=N.slice(),K=N.slice();
  for(let y=0;y<H;y++)for(let x=0;x<W;x++){
   let b=[0,1,4,3,2][(y*2+x)%5],angle=(pass+b/5)*Math.PI/2,s=1+(pass-1.5+(b-2)/5)*.07,ca=Math.cos(angle)*s,sa=Math.sin(angle)*s;
   let c=pixels[y*W+x],sum=[0,0,0,0,0],alt=sum.slice(),nzero=true,idx=(y>>2)*(W>>3)+(x>>3);
   for(let t=0;t<count;t++)for(let sign of [-1,1]){
    const [px,py,w]=PAT[t],dx=sign*Math.round((px*ca-py*sa)*scale*.85),dy=sign*Math.round((-px*sa-py*ca)*scale*.85),hit=pixels[Math.max(0,Math.min(H-1,y+dy))*W+Math.max(0,Math.min(W-1,x+dx))];
    let a=pre(c,hit,w,quality),nf=factor(a,hit,reject),base=color(a,hit,nf),alpha=mul(a.obs,a.w);
    let sn=(a.obs===0&&Number.isFinite(a.w))||(a.w===0&&Number.isFinite(a.obs)),sc=sn||(nf===0&&Number.isFinite(a.obs)&&Number.isFinite(a.w)),z=sc?[0,0,0]:color(a,hit,factor(a,hit,reject));
    if(![...base,alpha,a.w].every(Number.isFinite))stats.badFinite++;
    sum=accum(sum,base,alpha,a.w);alt=accum(alt,z,alpha,a.w);stats.taps++;stats.skipN+=sn?1:0;stats.skipC+=sc?1:0;nzero=nzero&&sc;
    let k=idx*count*2+t*2+(sign===1?1:0);K[k]++;N[k]+=sn?1:0;C[k]+=sc?1:0;
   }
   stats.pixels++;stats.allZeroPixels+=nzero?1:0;if(!sum.every((v,i)=>same(v,alt[i])))stats.diff++;
  }
  for(let k=0;k<K.length;k++)if(K[k]===32){stats.waves++;stats.allSkipWaveN+=N[k]===32?1:0;stats.allSkipWaveC+=C[k]===32?1:0}
 }}
 report[(held?'holdout':'initial')+'-'+type+'-q'+quality+'-r'+reject]=stats;
}
// Explicit pathological negative-radiance pole: early-out changes undefined/NaN path.
let center={p:[0,0,4],n:[0,0,-1]},hit={p:[.5,0,4],n:[0,0,-1],c:[f(-1/.299),0,0]},a=pre(center,hit,1,0),b=color(a,hit,factor(a,hit,1));
console.log(JSON.stringify({report,bad:{obs:a.obs,base:b.map(String),early:['0','0','0']}},null,2));