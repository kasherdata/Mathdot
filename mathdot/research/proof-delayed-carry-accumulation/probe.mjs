"use strict";
// Solely positive authored dyadic inputs (integer multiples of 2^-24).
// Each candidate uses exact BigInt reference semantics for two bounded uint32 atomic lanes.
const SCALE=1n<<24n,MAX=(1n<<32n)-1n,F=Math.fround;
let seed=0x68b1a401;const rng=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
const randint=n=>Math.floor(rng()*n);
function exactUnits(x){let v=x*2**24;if(!(Number.isSafeInteger(v)&&x>=0))throw Error("unsupported dyadic");return BigInt(v)}
function plan(N,cap,tol){if(!(Number.isSafeInteger(N)&&N>0&&N<=8192&&Number.isFinite(cap)&&cap>=0&&Number.isFinite(tol)&&tol>=0))return null;
let C=exactUnits(cap),n=BigInt(N);
for(let limbs=1;limbs<=2;limbs++)for(let p=24;p>=0;p--){let step=1n<<BigInt(24-p),qmax=(C+step-1n)/step;
// p=24 is exact for admitted dyadic input, otherwise half step per term.
let err=p===24?0:N*2**(-p-1);if(err>tol)continue;
if(limbs===1&&n*qmax<=MAX)return {N,cap,p,b:0,limbs,err,qmax};
if(limbs===2)for(let b=31;b>=1;b--){let B=1n<<BigInt(b);if(n*(B-1n)<=MAX&&n*(qmax/B)<=MAX)return {N,cap,p,b,limbs,err,qmax}}
}return null}
function accumulate(xs,a){if(!a||xs.length>a.N)return null;let lo=0n,hi=0n,B=1n<<BigInt(a.b),step=1n<<BigInt(24-a.p);for(let x of xs){if(!Number.isFinite(x)||x<0||x>a.cap)return null;let U;try{U=exactUnits(x)}catch{return null}let q=(U+(step>>1n))/step;if(q>a.qmax)return null;
if(a.limbs===1)lo+=q;else{lo+=q%B;hi+=q/B}
if(lo>MAX||hi>MAX)throw Error("certified lane overflow")}
return {units:(lo+hi*B)*step,lo,hi}}
function finalUnits(U){if(U===0n)return U;let bits=U.toString(2).length;if(bits<=24)return U;let step=1n<<BigInt(bits-24),q=U/step,r=U%step;if(r*2n>step||(r*2n===step&&(q&1n)))q++;return q*step}
const errUnits=(U,V)=>Number(U>=V?U-V:V-U)/2**24;
const floatUnits=x=>BigInt(x*2**24); // normal exact power-of-two scaling even beyond safe integer range
function serial(xs){let s=0;for(let x of xs)s=F(s+x);return s}
function kahan(xs){let s=0,c=0;for(let x of xs){let y=F(x-c),t=F(s+y);c=F(F(t-s)-y);s=t}return s}
function pairwise(xs){let a=xs.slice();while(a.length>1){let b=[];for(let i=0;i<a.length;i+=2)b.push(i+1<a.length?F(a[i]+a[i+1]):a[i]);a=b}return a[0]}
function shuffled(xs){let a=xs.slice();for(let i=a.length-1;i>0;i--){let j=randint(i+1);[a[i],a[j]]=[a[j],a[i]]}return a}
const results=[];const families=[
 ["uniform_ldr",512,1,2**-12],
 ["bright_faint",1024,2**16,2**-12],
 ["dense_hdr",2048,64,2**-10],
 ["tiny_only",4096,2**-12,2**-18],
 ["extreme_hdr",4096,2**20,2**-18],
 ["overwide",8192,2**27,2**-24]];
for(let [family,N,cap,tol] of families){let st={family,N,cap,tol,fixtures:128,one:0,two:0,refused:0,guardViolations:0,orderMismatches:0,maxFixed:0,maxCandidate:0,maxErr:{forward:0,reverse:0,random:0,pairwise:0,kahan:0},sumErr:{forward:0,reverse:0,random:0,pairwise:0,kahan:0},meanFixed:0,meanCandidate:0,fixedWinsKahan:0,fixedTiesKahan:0};let P=plan(N,cap,tol);
for(let j=0;j<128;j++){let n=N/2+randint(N/2+1),xs=[];
for(let i=0;i<n;i++){let x=0;
if(family==="uniform_ldr")x=randint(2**24+1)/2**24;
else if(family==="bright_faint")x=i===0?cap:randint(2**9+1)/2**24;
else if(family==="dense_hdr")x=randint(2**20+1)/2**14;
else if(family==="tiny_only")x=randint(4097)/2**24;
else if(family==="extreme_hdr")x=i===0?cap:randint(2**12+1)/2**24;
else x=(i%17===0)?cap:randint(129)/2**24;
xs.push(F(x))}
let rev=xs.slice().reverse(),rnd=shuffled(xs),exact=xs.reduce((s,x)=>s+exactUnits(x),0n),truth=Number(exact)/2**24;
for(let [key,val] of Object.entries({forward:serial(xs),reverse:serial(rev),random:serial(rnd),pairwise:pairwise(xs),kahan:kahan(xs)})){let er=errUnits(floatUnits(val),exact);st.maxErr[key]=Math.max(st.maxErr[key],er);st.sumErr[key]+=er}
if(!P){st.refused++;continue}st[P.limbs===1?"one":"two"]++;
let q=accumulate(xs,P),qr=accumulate(rev,P),qs=accumulate(rnd,P);if(q.units!==qr.units||q.units!==qs.units)st.orderMismatches++;
let delta=q.units-exact;if(delta<0n)delta=-delta;let error=Number(delta)/2**24;
if(error>P.err)st.guardViolations++;
let final=finalUnits(q.units),errFinal=errUnits(final,exact),ke=errUnits(floatUnits(kahan(xs)),exact);st.maxFixed=Math.max(st.maxFixed,error);st.maxCandidate=Math.max(st.maxCandidate,errFinal);st.meanFixed+=error;st.meanCandidate+=errFinal;if(errFinal<ke)st.fixedWinsKahan++;if(errFinal===ke)st.fixedTiesKahan++;
}
st.plan=P?{p:P.p,b:P.b,limbs:P.limbs,worst:P.err}:null;for(let k in st.sumErr)st.sumErr[k]/=128;st.meanFixed/=Math.max(1,128-st.refused);st.meanCandidate/=Math.max(1,128-st.refused);results.push(st)}
// Negative cases: signed inputs, excess count and metadata, unsupported sub-grid value.
const p=plan(4,1,2**-12);
const negatives={signed:accumulate([-1],p)===null,tooMany:accumulate([0,0,0,0,0],p)===null,excess:accumulate([2],p)===null,unsupported:accumulate([2**-25],p)===null,overflowDenied:plan(8192,2**27,2**-24)===null};
const tiny=Array(512).fill(2**-24),tinyPlan=plan(512,1,2**-12),tinyQ=accumulate(tiny,tinyPlan);const negativeRelative={truth:512*2**-24,candidate:Number(tinyQ.units)/2**24,withinAbsolute:512*2**-24<=tinyPlan.err};
if(results.some(r=>r.guardViolations||r.orderMismatches)||Object.values(negatives).some(x=>!x))throw Error("guard failure");
console.log(JSON.stringify({results,negatives,negativeRelative},null,2));
