"use strict";
let seed=2309811;
function rng(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const q01=(x,b)=>Math.round(clamp(x,0,1)*(2**b-1))/(2**b-1);
const qSigned=(x,b)=>2*q01(.5*(x+1),b)-1;
const gaussian=(q,a,r)=>Math.exp(-.5*((q-a)/r)**2); // peak-normalized density
const two=(q,a,p,r)=>p*gaussian(q,a,r)+(1-p)*gaussian(q,-a,r);
function raw(q,m,s,r){let a=Math.sqrt(Math.max(0,s));let p=a>1e-14?clamp(.5*(1+m/a),0,1):.5;return two(q,a,p,r)}
function median(x){return x.sort((a,b)=>a-b)[Math.floor(x.length/2)]}
function test(mode){
 seed=mode==="constant"?7412781:mode==="varyingAmplitude"?9742211:840111;
 const results={};
 const keys=["raw_float","raw8","raw16","scaled_raw8","scaled_raw16","occ_float","occ8","occ16","occ8_final","occ16_final","occ8_metadata16","occ16_metadata16"];
 for(let k of keys)results[k]={sum:0,worst:0,temporal:0,threshold:0};
 let n=0,tn=0,filterError=0,maxGrouping=0,occ8SlopeError=0;
 for(let shot=0;shot<400;shot++){
  const A=.002*Math.pow(.72/.002,rng()),r=.025+.2*rng(),q0=(rng()-.5)*2.8*A;
  const grid=Array.from({length:32},()=>{let p=rng();if(mode==="binary")p=+(p>.5);return {p,a:mode==="varyingAmplitude"?A*(.65+.7*rng()):A}});
  let prev=null;
  for(let tick=0;tick<24;tick++){
    let start=.3+tick*.17,span=2.3+7.4*(.5+.5*Math.sin(tick*.19+shot)),end=start+span,q=q0+.18*A*Math.sin(tick*.25);
    let truth=0,m=0,S=0,p=0,m8=0,s8=0,m16=0,s16=0,mScaled8=0,sScaled8=0,mScaled16=0,sScaled16=0,p8=0,p16=0;
    let split=[{p:0,w:0},{p:0,w:0}];
    for(let i=Math.floor(start);i<Math.ceil(end);i++){
      let w=Math.max(0,Math.min(i+1,end)-Math.max(i,start))/span,z=grid[i],mi=z.a*(2*z.p-1),si=z.a*z.a;
      truth+=w*two(q,z.a,z.p,r);m+=w*mi;S+=w*si;p+=w*z.p;
      m8+=w*qSigned(mi,8);s8+=w*q01(si,8);m16+=w*qSigned(mi,16);s16+=w*q01(si,16);mScaled8+=w*A*qSigned(mi/A,8);sScaled8+=w*A*A*q01(si/(A*A),8);mScaled16+=w*A*qSigned(mi/A,16);sScaled16+=w*A*A*q01(si/(A*A),16);p8+=w*q01(z.p,8);p16+=w*q01(z.p,16);
      let g=split[i%2];g.p+=w*z.p;g.w+=w
    }
    let grouped=split.reduce((s,g)=>s+(g.w?g.w*(g.p/g.w):0),0);
    maxGrouping=Math.max(maxGrouping,Math.abs(grouped-p));
    filterError=Math.max(filterError,Math.abs(two(q,A,p,r)-two(q,A,grouped,r)));
    occ8SlopeError=Math.max(occ8SlopeError,Math.abs(p8-p));
    const A16=q01(A,16);
    let v={raw_float:raw(q,m,S,r),raw8:raw(q,m8,s8,r),raw16:raw(q,m16,s16,r),scaled_raw8:raw(q,mScaled8,sScaled8,r),scaled_raw16:raw(q,mScaled16,sScaled16,r),occ_float:two(q,A,p,r),occ8:two(q,A,p8,r),occ16:two(q,A,p16,r),occ8_final:two(q,A,q01(p,8),r),occ16_final:two(q,A,q01(p,16),r),occ8_metadata16:two(q,A16,p8,r),occ16_metadata16:two(q,A16,p16,r)};
    let errs={};for(let k of keys){let e=v[k]-truth,st=results[k];st.sum+=e*e;st.worst=Math.max(st.worst,Math.abs(e));if(Math.abs(e)>.01)st.threshold++;if(prev)st.temporal+=(e-prev[k])**2;errs[k]=e}
    n++;if(prev)tn++;prev=errs
  }
 }
 for(let st of Object.values(results)){st.rmse=Math.sqrt(st.sum/n);st.temporalRMSE=Math.sqrt(st.temporal/tn)}
 return {mode,n,tn,filterError,maxGrouping,occ8SlopeError,results}
}
function mipStress(){seed=151091;let out={};
for(let b of [8,16]){let max=[0,0,0,0,0],sq=[0,0,0,0,0],n=[0,0,0,0,0];for(let s=0;s<2000;s++){let v=Array.from({length:32},()=>rng()<.34?1:0),trueV=v.slice(),quantV=v.slice();for(let l=0;l<5;l++){let t=[],q=[];for(let i=0;i<trueV.length;i+=2){t.push((trueV[i]+trueV[i+1])/2);q.push(q01((quantV[i]+quantV[i+1])/2,b))}for(let i=0;i<t.length;i++){let e=q[i]-t[i];max[l]=Math.max(max[l],Math.abs(e));sq[l]+=e*e;n[l]++}trueV=t;quantV=q;}}out[b]={max,rms:sq.map((x,i)=>Math.sqrt(x/n[i])),n}}
return out}
console.log(JSON.stringify({constant:test("constant"),binary:test("binary"),varyingAmplitude:test("varyingAmplitude"),mipStress:mipStress()},null,2));
