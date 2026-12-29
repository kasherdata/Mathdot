// Native benchmark offset constants from Mathdot existing MIT SSAO shader:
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
// CPU synthetic orthographic SSAO-tap estimator. No native image or performance claim.
const old=[[.78488064,.56661671,1.5],[.26022232,-.29575172,1.5],[.10459357,.08372527,1.11],[-.682868,.04963045,1.09],[-.13570161,-.64190155,1.25]];
const ring=(n)=>Array.from({length:n},(_,i)=>[Math.cos(Math.PI*i/n)/Math.sqrt(2),Math.sin(Math.PI*i/n)/Math.sqrt(2),1]);
const strat=(n)=>Array.from({length:n},(_,i)=>{let r=Math.sqrt((i+.5)/n),a=i*Math.PI*(Math.sqrt(5)-1)/2;return[r*Math.cos(a),r*Math.sin(a),1]});
const two=(n)=>{let a=2,b=n-a,wa=a/n,wb=b/n,l=.5-Math.sqrt(wb/(12*wa)),h=.5+Math.sqrt(wa/(12*wb));return [[a,l,0],[b,h,Math.PI/12]].flatMap(([m,s,phi])=>Array.from({length:m},(_,i)=>[Math.sqrt(s)*Math.cos(i*Math.PI/m+phi),Math.sqrt(s)*Math.sin(i*Math.PI/m+phi),1]))};
const depth=(type,x,y,p,phase)=> {
 const a=p.a+phase, c=Math.cos(a),s=Math.sin(a),u=x*c+y*s,v=-x*s+y*c;
 switch(type){
 case 'smooth':return p.h*(u*u+.05*v*v+.3*u*v);
 case 'smoothRadial':return p.h*(x*x+y*y);
 case 'slope':return p.h*u;
 case 'step':return u>p.offset?p.h:0;
 case 'strip':return Math.abs(u-p.offset)<(.03+.25*Math.abs(p.offset))?p.h:0;
 case 'island':return (u-p.offset)**2+(v-.21)**2<(.04+.25*Math.abs(p.offset))**2?p.h:0;
 case 'noise':return p.h*Math.max(0,Math.cos(21*u+7*v+phase)*Math.sin(8*u-14*v));
 }
};
const kernel=(x,y,z)=>{let l=x*x+y*y+z*z;return l?Math.max(0,z/Math.sqrt(l)-.05)*Math.max(0,1-l):0};
const estimate=(pat,type,p,phase,rot,px)=>{let sum=0,w=0;for(const [u,v,wi] of pat){const x0=.85*(u*Math.cos(rot)-v*Math.sin(rot)),y0=.85*(v*Math.cos(rot)+u*Math.sin(rot));for(const sign of [-1,1]){let x=sign*Math.round(x0*px)/px,y=sign*Math.round(y0*px)/px;let z=depth(type,x,y,p,phase);sum+=wi*kernel(x,y,z);w+=wi}}return sum/w};
const ref=(type,p,phase)=>{let sum=0,count=0;for(let j=0;j<96;j++){let r=.85*Math.sqrt((j+.5)/96);for(let k=0;k<192;k++){let a=2*Math.PI*(k+.5)/192,x=r*Math.cos(a),y=r*Math.sin(a);sum+=kernel(x,y,depth(type,x,y,p,phase));count++}}return sum/count};
const result={};const seed=(i)=>((Math.imul(i+1001,2246822519)>>>0)/2**32);
for(const n of [3,5]){
 const patterns={native:old.slice(0,n),equalRadius:ring(n),stratified:strat(n)};if(n===5)patterns.twoRings=two(n);
 for(const type of ['smooth','smoothRadial','slope','step','strip','island','noise']){
 const stats=Object.fromEntries(Object.keys(patterns).map(k=>[k,{mae:0,sq:0,max:0,delta:0}]));
 let count=0;
 for(let i=0;i<72;i++){let p={a:6.28*seed(i),h:.02+.8*seed(i+17),offset:.9*seed(i+33)-.45},rot=6.28*seed(i+91),px=[8,24,61][i%3];let prior={};
 for(let f=0;f<4;f++){let phase=f*.075,base=ref(type,p,phase);
 for(const [k,pat] of Object.entries(patterns)){let e=estimate(pat,type,p,phase,rot,px)-base,a=Math.abs(e),s=stats[k];s.mae+=a;s.sq+=e*e;s.max=Math.max(s.max,a);if(f)s.delta+=Math.abs(e-prior[k]);prior[k]=e}
 count++;
 }}
 for(const s of Object.values(stats)){s.mae/=count;s.rmse=Math.sqrt(s.sq/count);delete s.sq;s.delta/=count*3/4}
 result[n+'-'+type]=stats;
 }
}
console.log(JSON.stringify(result,null,2));