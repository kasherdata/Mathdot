"use strict";
// Integer angle units 2^-16 radians; local translation units 2^-12 world units. Bounded batches only.
let seed=typeof process!=="undefined"&&process.argv[2]==="heldout"?0x9c30c3a1:0x713be568;
const initialSeed=seed;const rnd=n=>Math.floor(((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296)*n);
const AS=65536,VS=4096;const abs=x=>x<0n?-x:x;
function make(f,n){let v=[];let heading=0;
for(let i=0;i<n;i++){let a=0,x=0,y=0;
if(f==="tiny_jitter"){a=rnd(101)-50;x=32+rnd(70);y=rnd(41)-20}
else if(f==="steady_turn"){a=60+rnd(801);x=40+rnd(120);y=rnd(41)-20}
else if(f==="oscillating"){a=(i%2?1:-1)*(1000+rnd(3501));x=50+rnd(80);y=rnd(81)-40}
else if(f==="large_cancel"){a=i<n/2?6000:-6000;x=100+rnd(80);y=rnd(81)-40}
else if(f==="alternating_large"){a=i%2?-65536:65536;x=100+rnd(80);y=rnd(81)-40}
else if(f==="stationary"){a=3000+rnd(5000);x=0;y=0}
else if(f==="constant_heading"){a=0;x=rnd(160)-80;y=rnd(160)-80}
else{a=rnd(201)-100;x=0;y=0;if(i===rnd(n)||i%17===0){x=rnd(1000)-500;y=rnd(1000)-500}}
v.push({a,dx:x,dy:y,p:heading});heading+=a}
return {v,heading}}
function exact(data){let x=0,y=0,seen=new Set,steps=0,nonzero=0;for(let t of data.v){if(!t.dx&&!t.dy)continue;nonzero++;if(t.p){steps++;seen.add(t.p)}let a=t.p/AS,c=t.p?Math.cos(a):1,s=t.p?Math.sin(a):0;x+=(c*t.dx-s*t.dy)/VS;y+=(s*t.dx+c*t.dy)/VS;}return {x,y,unique:seen.size,steps,nonzero}}
function recurrence(data){let c=1,s=0,x=0,y=0,cache=new Map;for(let i=0;i<data.v.length;i++){let t=data.v[i];if(t.dx||t.dy){x+=(c*t.dx-s*t.dy)/VS;y+=(s*t.dx+c*t.dy)/VS}if(i+1===data.v.length||!t.a)continue;let v=cache.get(t.a);if(!v){v=[Math.cos(t.a/AS),Math.sin(t.a/AS)];cache.set(t.a,v)}let nc=c*v[0]-s*v[1];s=s*v[0]+c*v[1];c=nc}return {x,y,trig:cache.size}}
function summary(data){let lo=Infinity,hi=-Infinity,W=0n,S=0n;for(let v of data.v){let w=BigInt(Math.abs(v.dx)+Math.abs(v.dy));if(!w)continue;lo=Math.min(lo,v.p);hi=Math.max(hi,v.p);W+=w;S+=w*BigInt(v.p)}return {lo,hi,W,S}}
function anchor(s,kind){if(!s.W)return 0;if(kind==="first")return 0;if(kind==="mid")return Math.floor((s.lo+s.hi)/2);
let q=s.S/s.W,r=s.S%s.W;if(2n*abs(r)>=s.W)q+=s.S<0n?-1n:1n;return Number(q)}
function bound(data,s,a,deg,mode){if(!s.W)return [0n,1n];let n=0n;
if(mode==="max"){let m=BigInt(Math.max(Math.abs(s.lo-a),Math.abs(s.hi-a)));n=s.W*m**BigInt(deg+1)}else for(let v of data.v){let w=BigInt(Math.abs(v.dx)+Math.abs(v.dy));n+=w*abs(BigInt(v.p-a))**BigInt(deg+1)}
const d=BigInt(VS)*BigInt(AS)**BigInt(deg+1)*(deg===1?2n:6n);return [n,d]}
function approx(data,a,deg){let x=0,y=0;for(let v of data.v){if(!v.dx&&!v.dy)continue;let d=(v.p-a)/AS,k=deg===1?1:1-d*d/2;x+=(k*v.dx-d*v.dy)/VS;y+=(d*v.dx+k*v.dy)/VS}let c=a?Math.cos(a/AS):1,s=a?Math.sin(a/AS):0;return {x:c*x-s*y,y:s*x+c*y}}
const specs=[["first",1,"max"],["mid",1,"max"],["mid",2,"max"],["mid",1,"moment"],["weighted",1,"moment"],["mid",2,"moment"],["weighted",2,"moment"]];
const results=[];let violations=0;
for(let family of ["tiny_jitter","steady_turn","oscillating","large_cancel","alternating_large","stationary","constant_heading","sparse_motion"]){let data=Array.from({length:128},()=>make(family,16+rnd(49)));let gp=new Set,gd=new Set,recTrig=0,recErr=0;for(let d of data){let r=recurrence(d),t=exact(d);recTrig+=r.trig;recErr=Math.max(recErr,Math.hypot(r.x-t.x,r.y-t.y));for(let v of d.v){if(v.p&&(v.dx||v.dy))gp.add(v.p);if(v.a)gd.add(v.a)}}const recurrenceBaseline={perBatchTrig:recTrig,globalPrefixTrig:gp.size,globalDeltaTrig:gd.size,maxError:recErr};
for(let tolDen of [1000,100]){let stats=specs.map(q=>({kind:q.join("-"),accept:0,violations:0,maxError:0,maxBound:0,exactTrig:0,cachedTrig:0,chosenTrig:0,approxSteps:0,unchanged:0})),hybrid={accept:0,chosenLinear:0,chosenQuadratic:0,chosenTrivial:0,exactTrig:0,cachedTrig:0,trig:0,approxSteps:0,refuse:0,violations:0};
for(let d of data){let tr=exact(d),s=summary(d);
for(let i=0;i<specs.length;i++){let [k,deg,mode]=specs[i],st=stats[i],a=anchor(s,k),[n,b]=bound(d,s,a,deg,mode);st.exactTrig+=tr.steps;st.cachedTrig+=tr.unique;
if(n*BigInt(tolDen)>b){st.chosenTrig+=tr.unique;continue}let p=approx(d,a,deg),err=Math.hypot(p.x-tr.x,p.y-tr.y),B=Number(n)/Number(b);st.accept++;st.maxError=Math.max(st.maxError,err);st.maxBound=Math.max(st.maxBound,B);if(err>B+1e-12){st.violations++;violations++}st.chosenTrig+=s.W&&a?1:0;st.approxSteps+=s.W?tr.nonzero:0;if(!n)st.unchanged++}
hybrid.exactTrig+=tr.steps;hybrid.cachedTrig+=tr.unique;if(!s.W||s.lo===s.hi){hybrid.accept++;hybrid.chosenTrivial++;hybrid.trig+=s.W&&s.lo?1:0;continue}
let a=anchor(s,"mid"),chosen=0;for(let deg of [1,2]){let [n,b]=bound(d,s,a,deg,"max");if(n*BigInt(tolDen)<=b){chosen=deg;let p=approx(d,a,deg),err=Math.hypot(p.x-tr.x,p.y-tr.y);if(err>Number(n)/Number(b)+1e-12)hybrid.violations++;break}}
if(chosen){hybrid.accept++;hybrid.trig+=a?1:0;hybrid.approxSteps+=tr.nonzero;if(chosen===1)hybrid.chosenLinear++;else hybrid.chosenQuadratic++}else{hybrid.refuse++;hybrid.trig+=tr.unique}
}
results.push({family,tol:1/tolDen,stats,hybrid,recurrenceBaseline})}}
// Deliberately mismatched endpoint-only classifier: net angle 0 but path turns halfway to pi-ish.
const adversarial={v:[{p:0,a:205888,dx:4096,dy:0},{p:205888,a:-205888,dx:4096,dy:0}],heading:0};
let tr=exact(adversarial),s=summary(adversarial),a=anchor(s,"mid"),[n,b]=bound(adversarial,s,a,2,"max");const negative={netHeading:0,exactTranslation:[tr.x,tr.y],endpointApproxTranslation:[2,0],endpointError:Math.hypot(2-tr.x,tr.y),safeRefusal:n*100n>b};
if(violations||results.some(r=>r.hybrid.violations)||!negative.safeRefusal)throw Error("bound mismatch");
console.log(JSON.stringify({initialSeed,results,violations,negative},null,2));
