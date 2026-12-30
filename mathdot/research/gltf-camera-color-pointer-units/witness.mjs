// Binary64 source model. No native renderer or GPU.
const e=x=>x<=.0031308?12.92*x:1.055*x**(1/2.4)-.055;
const d=x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4;
const lerp=(a,b,t)=>a+(b-a)*t;
function maxsegment(a,b) {
 let s0=e(a),s1=e(b),ds=s1-s0,dl=b-a;
 if(ds===0)return {err:Math.abs(a-d(s0)),at:.5};
 const cand=[0,1,(.04045-s0)/ds];
 if(dl/ds>0){let u=1.055*(dl/ds*1.055/2.4)**(1/1.4)-.055;cand.push((u-s0)/ds)}
 let err=0,at=.5;for(let t of cand)if(t>=0&&t<=1){let v=Math.abs(lerp(a,b,t)-d(lerp(s0,s1,t)));if(v>err){err=v;at=t}}
 // Standard rounded transfer thresholds have tiny discontinuity. Add conservative cushion.
 return {err:err+1e-8,at};
}
function adaptive(A,B,tol){
 let ts=[0],bounds=[];function bisect(lo,hi,depth){let bound=0;for(let c=0;c<3;c++)bound=Math.max(bound,maxsegment(lerp(A[c],B[c],lo),lerp(A[c],B[c],hi)).err);if(bound<=tol){ts.push(hi);bounds.push(bound);return;}if(depth>20)throw Error("refused");let m=(lo+hi)/2;bisect(lo,m,depth+1);bisect(m,hi,depth+1)}bisect(0,1,0);return {ts,bounds};
}
let s=0xc0ffee;function rand(){s=(Math.imul(s,1664525)+1013904223)>>>0;return s/2**32}
let pairs=[[[0,0,0,.2],[1,1,1,.8]],[[.25,.04,.5,.6],[.25,.04,.5,.6]],[[.001,.003,.004,0],[.005,.004,.002,1]]];for(let i=0;i<1024;i++)pairs.push([Array.from({length:4},rand),Array.from({length:4},rand)]);
let rows=[],worst={raw:0,endpoints:0,adaptive:0,alpha:0},sum={raw:0,endpoints:0,adaptive:0},n=0,violations=0,keyTotal=0,maxKeys=0;
for(let [A,B] of pairs){let fit=adaptive(A,B,1/1024),idx=0;keyTotal+=fit.ts.length;maxKeys=Math.max(maxKeys,fit.ts.length);
 for(let j=0;j<=256;j++){let t=j/256;while(idx+1<fit.ts.length-1&&t>fit.ts[idx+1])idx++;let lo=fit.ts[idx],hi=fit.ts[idx+1],q=(t-lo)/(hi-lo);
 for(let c=0;c<3;c++){let target=lerp(A[c],B[c],t),raw=d(target),endpoint=d(lerp(e(A[c]),e(B[c]),t)),adapt=d(lerp(e(lerp(A[c],B[c],lo)),e(lerp(A[c],B[c],hi)),q));for(let [k,v] of [["raw",raw],["endpoints",endpoint],["adaptive",adapt]]){let error=Math.abs(target-v);worst[k]=Math.max(worst[k],error);sum[k]+=error*error;}if(Math.abs(target-adapt)>fit.bounds[idx]+1e-12)violations++;n++}
 worst.alpha=Math.max(worst.alpha,Math.abs(lerp(A[3],B[3],t)-lerp(lerp(A[3],B[3],lo),lerp(A[3],B[3],hi),q)));
 }
 if(rows.length<3)rows.push({A,B,keys:fit.ts.length,bound:Math.max(...fit.bounds)})
}
const cam=[];for(let y of [.25,1,2,10,100])for(let aspect of [1,4/3,16/9,2]){cam.push({y,aspect,staticSize:2*y,legacyYKeySize:y,strictYKeySize:2*y,legacyNdcYScale:2/y,referenceNdcYScale:1/y,nativeXmag:y*aspect,nativeExportLegacyXmag:y});}
console.log(JSON.stringify({color:{pairs:pairs.length,queries:n,worst,rms:Object.fromEntries(Object.entries(sum).map(([k,v])=>[k,Math.sqrt(v/n)])),meanKeys:keyTotal/pairs.length,maxKeys,violations,rows},camera:cam},null,2));