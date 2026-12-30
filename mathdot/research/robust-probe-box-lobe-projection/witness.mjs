const f=Math.fround,U=2**-24,MIN=2**-126,MAX=3.4028234663852886e38;
const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0),norm=a=>Math.hypot(...a),sub=(a,b)=>a.map((v,i)=>v-b[i]),add=(a,b)=>a.map((v,i)=>v+b[i]),mul=(a,s)=>a.map(v=>v*s),unit=a=>mul(a,1/norm(a));
const finite=a=>a.every(Number.isFinite),normalOrZero=x=>x===0||Math.abs(x)>=MIN;
function half(x){if(!x)return x;let sg=Math.sign(x),v=Math.abs(x),p=2**Math.max(-24,Math.floor(Math.log2(v))-10),q=v/p,n=Math.floor(q),r=q-n;return sg*(r===.5?(n%2===0?n:n+1):Math.round(q))*p;}
function oct(v){let s=v.reduce((a,x)=>a+Math.abs(x),0),a=v.map(x=>x/s);if(a[2]<0){let x=a[0],y=a[1];a[0]=(1-Math.abs(y))*(x>=0?1:-1);a[1]=(1-Math.abs(x))*(y>=0?1:-1);}return a.slice(0,2).map(x=>x*.5+.5);}
function original(p,e,d,o,minNum=false,stableNorm=false){let len=stableNorm?norm(d):f(Math.sqrt(f(f(f(d[0]*d[0])+f(d[1]*d[1]))+f(d[2]*d[2])))),w=d.map(v=>f(v/len)),a=w.map((v,i)=>f(f((v>0?e[i]:-e[i])-p[i])/v));let t=minNum?a.reduce((x,y)=>Number.isNaN(x)?y:Number.isNaN(y)?x:Math.min(x,y)):Math.min(...a),hit=p.map((v,i)=>f(v+f(w[i]*t))),q=hit.map((v,i)=>f(v-o[i]));return {hit,q,uv:oct(q),t,w};}
function ref(p,e,d,o){if(!finite([...p,...e,...d,...o])||e.some((x,i)=>x<=0||Math.abs(p[i])>x)||!d.some(x=>x!==0))return null;let M=Math.max(...d.map(Math.abs)),w=d.map(v=>v/M),ts=w.map((v,i)=>v===0?Infinity:(e[i]-(v>0?p[i]:-p[i]))/Math.abs(v)),k=ts.indexOf(Math.min(...ts)),t=ts[k],hit=p.map((v,i)=>v+w[i]*t);hit[k]=(w[k]>0?1:-1)*e[k];let q=sub(hit,o);return{hit,q,t,w,k};}
function safe(p,e,d,o,fused=false,target=1e-4){if(!finite([...p,...e,...d,...o])||e.some((x,i)=>x<=0||Math.abs(p[i])>x)||!d.some(x=>x!==0)||[...p,...e,...d,...o].some(v=>!normalOrZero(v)))return{ok:false,reason:'invalid-input'};
let M=Math.max(...d.map(Math.abs)),w=d.map(v=>f(v/M));if(w.some((v,i)=>d[i]!==0&&(v===0||!normalOrZero(v))))return{ok:false,reason:'underflow-scaled-direction'};
let qv=e.map((v,i)=>f(v-(w[i]>0?p[i]:-p[i])));if(qv.some((v,i)=>w[i]!==0&&(!Number.isFinite(v)||v<0||!normalOrZero(v))))return{ok:false,reason:'invalid-distance'};
let ts=w.map((v,i)=>v===0?Infinity:f(qv[i]/Math.abs(v))),k=ts.indexOf(Math.min(...ts)),t=ts[k];if(!Number.isFinite(t)||t<0||!normalOrZero(t))return{ok:false,reason:'invalid-exit'};
let prod=w.map(v=>f(v*t));if(prod.some((v,i)=>w[i]!==0&&t!==0&&(v===0||!normalOrZero(v)||!Number.isFinite(v))))return{ok:false,reason:'invalid-displacement'};
let hit=p.map((v,i)=>f(v+(fused?w[i]*t:prod[i])));hit[k]=(w[k]>0?1:-1)*e[k];let q=hit.map((v,i)=>f(v-o[i]));if(!finite([...hit,...q])||q.some(v=>!normalOrZero(v)))return{ok:false,reason:'invalid-projection'};
let err=e.map((v,i)=>32*U*Math.max(v,Math.abs(p[i]),Math.abs(o[i]))+16*MIN),eNorm=norm(err),qNorm=norm(q),uv=oct(q);let bound=qNorm>eNorm?2*eNorm/qNorm:Infinity;
if(!finite(uv)||bound>target)return{ok:false,reason:'uncertain-direction',q,hit,bound,err,k};
return{ok:true,hit,q,uv,bound,err,k,t};}
let seed=102193;function rng(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}
const u=(a,b)=>a+(b-a)*rng(),vec=()=>Array.from({length:3},()=>u(-1,1)),repr=a=>a.map(f);
function run(){let groups={};for(let type=0;type<7;type++){let s={n:0,origInvalid:0,origNumInvalid:0,stableOrigInvalid:0,origWrong:0,safeAccept:0,fmaAccept:0,coordViol:0,fmaCoordViol:0,chordViol:0,fmaChordViol:0,maxChord:0,maxFmaChord:0,maxOrigChord:0,axisMismatch:0,refDegenerate:0,reasons:{}};let N=type===0?2048:4096;for(let j=0;j<N;j++){let e=repr(Array.from({length:3},()=>10**u(-2,3))),p=repr(e.map(v=>v*u(-1,1))),d=repr(vec()),o=repr(e.map(v=>v*u(-.8,.8)));
if(type===0){d=[j&1?-0:0,j&2?-0:0,j&4?-0:0];d[j%3]=j&8?-1:1;}
if(type===1){d=repr([u(-1e-9,1e-9),u(-1,1),u(-1e-7,1e-7)].map(half));}
if(type===2){let k=j%3;p[k]=j&1?e[k]:-e[k];d[k]=j&2?0:d[k];}
if(type===3){e=repr(Array.from({length:3},()=>10**u(-12,20)));p=repr(e.map(v=>v*u(-1,1)));o=repr(e.map(v=>v*u(-.95,.95)));d=repr(Array.from({length:3},()=>Math.sign(u(-1,1))*10**u(-30,30)));}
if(type===4){let k=j%3;p[k]=j&1?f(e[k]*(1-1e-7)):f(-e[k]*(1-1e-7));let l=(k+1)%3;d[l]=f(u(-1e-7,1e-7));}
if(type===5){let r=ref(p,e,d,o);if(r)o=repr(r.hit.map((v,i)=>v+(i===j%3?u(-1e-5,1e-5)*e[i]:0)));}
if(type===6){if(j%4===0)e[j%3]=0;if(j%4===1)d=[0,0,0];if(j%4===2)p[j%3]=e[j%3]*3;if(j%4===3)d[j%3]=Infinity;}
let r=ref(p,e,d,o),a=original(p,e,d,o),b=original(p,e,d,o,true),c=original(p,e,d,o,true,true),s0=safe(p,e,d,o),s1=safe(p,e,d,o,true);s.n++;s.origInvalid+=!finite([...a.q,...a.uv]);s.origNumInvalid+=!finite([...b.q,...b.uv]);s.stableOrigInvalid+=!finite([...c.q,...c.uv]);s.safeAccept+=s0.ok;s.fmaAccept+=s1.ok;if(!s0.ok)s.reasons[s0.reason]=(s.reasons[s0.reason]??0)+1;if(!r||norm(r.q)===0){s.refDegenerate++;continue;}
if(finite(a.q)&&norm(a.q)>0){let err=norm(sub(unit(a.q),unit(r.q)));s.maxOrigChord=Math.max(s.maxOrigChord,err);s.origWrong+=err>1e-4;}
for(let [x,isFma] of [[s0,false],[s1,true]])if(x.ok){let err=norm(sub(unit(x.q),unit(r.q))),v=x.q.some((v,i)=>Math.abs(v-r.q[i])>x.err[i]*1.00001+1e-30);if(isFma){s.fmaCoordViol+=v;s.fmaChordViol+=err>x.bound+1e-12;s.maxFmaChord=Math.max(s.maxFmaChord,err);}else{s.coordViol+=v;s.chordViol+=err>x.bound+1e-12;s.maxChord=Math.max(s.maxChord,err);s.axisMismatch+=x.k!==r.k;}}}
groups[['axis-signed-zero','half-quantized','face-boundary','extreme-aspect','near-face-grazing','near-probe-origin','invalid-input'][type]]=s;}console.log(JSON.stringify({arithmetic:groups}));}
run();

function cross(a,b){return[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];}
function tangent(d){let t=unit(cross(Math.abs(d[2])<.9?[0,0,1]:[0,1,0],d)),b=cross(d,t);return[t,b];}
function disk(k,N){let a=k,rad=Math.sqrt((k+.5)/N),v=0,base=.5;while(a){v+=base*(a&1);a>>=1;base*=.5;}let phi=2*Math.PI*v;return [rad*Math.cos(phi),rad*Math.sin(phi)];}
function perturb(d,t,b,k,u,v){return add(d,mul(add(mul(t,u),mul(b,v)),k));}
function sameFace(p,e,d,r,k){let s=Math.sign(d[k]);if(s===0)return false;let q=e[k]-s*p[k],projNorm=a=>Math.sqrt(Math.max(0,dot(a,a)-dot(a,d)**2));if(s*d[k]-r*Math.sqrt(Math.max(0,1-d[k]*d[k]))<=1e-12)return false;
for(let i=0;i<3;i++)if(i!==k)for(let z of [-1,1]){let qi=e[i]-z*p[i],a=[0,0,0];a[i]=q*z;a[k]=-qi*s;if(dot(a,d)+r*projNorm(a)>-1e-10*Math.max(...e))return false;}return true;}
function transform(p,e,d,o,k,sgn){let q=e[k]-sgn*p[k];return add(mul(d,q),mul(sub(p,o),sgn*d[k]));}
function wallRadiance(hit,e,k){let u=(hit[(k+1)%3]/e[(k+1)%3]+1)/2,v=(hit[(k+2)%3]/e[(k+2)%3]+1)/2,checker=(Math.floor(u*12)+Math.floor(v*9)+k)%2===0?1:.15;
let high=9*Math.exp(-((u-.63)**2+(v-.38)**2)/.0008),high2=4*Math.exp(-((u-.25)**2+(v-.7)**2)/.0017);return [.06+checker*(.3+.25*k)+high,.1+checker*.5+high*.56+high2*.21,.1+checker*.19+high*.14+high2];}
function lookup(o,e,d){let h=ref(o,e,d,[0,0,0]);return wallRadiance(h.hit,e,h.k);}
function stat(){return{n:0,mean:0,max:0};}function observe(s,a,b){for(let i=0;i<3;i++){let e=Math.abs(a[i]-b[i]);s.n++;s.mean+=e;s.max=Math.max(s.max,e);}}function done(s){return{...s,mean:s.mean/s.n};}
function lobeStudy(){let rows=[];for(let spread of [.02,.1,.25,.5,1]){let s={spread,n:0,grazing:0,guard:0,grazingGuard:0,guardFailures:0,dirMax:0,homogRadianceMax:0,center:stat(),centerGrazing:stat(),samples16:stat(),samples32:stat(),samples64:stat(),centerG:stat(),samples32G:stat(),centerBetter:0,multiBetter:0};
for(let j=0;j<288;j++){let e=[5,3,7],p,o=[.4,-.3,.8],d;let k=j%3,sgn=j&1?-1:1,near=j%4!==0;p=e.map(v=>u(-.75,.75)*v);if(near){p[k]=sgn*e[k]*(1-10**u(-3,-.6));d=vec();d[k]=sgn*10**u(-3,-.2);}else d=vec();d=unit(d);let h=ref(p,e,d,o),a=h.k,ns=unit(h.q),[t,b]=tangent(d),[ct,cb]=tangent(ns),guard=sameFace(p,e,d,spread,a);let grazing=Math.abs(d[a])<.25;s.n++;s.grazing+=grazing;s.guard+=guard;s.grazingGuard+=guard&&grazing;
let exact=[0,0,0],center=[0,0,0],gs=[16,32,64].map(()=>[0,0,0]);for(let i=0;i<1024;i++){let [x,y]=disk(i,1024),D=perturb(d,t,b,spread,x,y),H=ref(p,e,D,o),c=wallRadiance(H.hit,e,H.k),cc=lookup(o,e,perturb(ns,ct,cb,spread,x,y));for(let k=0;k<3;k++){exact[k]+=c[k]/1024;center[k]+=cc[k]/1024;}if(guard){let B=transform(p,e,D,o,a,Math.sign(d[a]));s.guardFailures+=H.k!==a;s.dirMax=Math.max(s.dirMax,norm(sub(unit(B),unit(H.q))));let q=lookup(o,e,B);s.homogRadianceMax=Math.max(s.homogRadianceMax,maxRGB(q,c));}}
for(let z=0;z<gs.length;z++){let N=[16,32,64][z];for(let i=0;i<N;i++){let [x,y]=disk(i,N),D=perturb(d,t,b,spread,x,y),c;if(guard)c=lookup(o,e,transform(p,e,D,o,a,Math.sign(d[a])));else{let h=ref(p,e,D,o);c=wallRadiance(h.hit,e,h.k);}for(let k=0;k<3;k++)gs[z][k]+=c[k]/N;}}
observe(s.center,center,exact);observe(s.samples16,gs[0],exact);observe(s.samples32,gs[1],exact);observe(s.samples64,gs[2],exact);if(grazing){observe(s.centerGrazing,center,exact);observe(s.samples32G,gs[1],exact);}let ce=maxRGB(center,exact),me=maxRGB(gs[1],exact);s.centerBetter+=ce<me;s.multiBetter+=me<ce;}
rows.push({...s,center:done(s.center),centerGrazing:done(s.centerGrazing),samples16:done(s.samples16),samples32:done(s.samples32),samples64:done(s.samples64),samples32G:done(s.samples32G),centerG:undefined});}
console.log(JSON.stringify({lobe:rows}));}
function maxRGB(a,b){return Math.max(...a.map((v,i)=>Math.abs(v-b[i])));}
lobeStudy();

function homogeneousSafe(p,e,d,o){if(!finite([...p,...e,...d,...o])||e.some((v,i)=>v<=0||Math.abs(p[i])>v)||!d.some(v=>v!==0)||[...p,...e,...d,...o].some(v=>!normalOrZero(v)))return{ok:false,reason:'input'};
let M=Math.max(...d.map(Math.abs)),E=Math.max(...e,...p.map(Math.abs),...o.map(Math.abs)),w=d.map(v=>f(v/M)),rawq=e.map((v,i)=>f(v-(w[i]>0?p[i]:-p[i]))),rawb=p.map((v,i)=>f(v-o[i]));if(w.some((v,i)=>d[i]!==0&&(v===0||!normalOrZero(v)))||rawq.some((v,i)=>w[i]!==0&&(!Number.isFinite(v)||v<0||!normalOrZero(v)))||rawb.some(v=>!Number.isFinite(v)||!normalOrZero(v)))return{ok:false,reason:'range'};
let q=rawq.map(v=>f(v/E)),b=rawb.map(v=>f(v/E));if(q.some((v,i)=>w[i]!==0&&rawq[i]!==0&&(v===0||!normalOrZero(v)))||b.some((v,i)=>rawb[i]!==0&&(v===0||!normalOrZero(v))))return{ok:false,reason:'scale-range'};
let k=-1;for(let i=0;i<3;i++)if(w[i]!==0){if(k<0){k=i;continue;}let a=f(q[i]*Math.abs(w[k])),z=f(q[k]*Math.abs(w[i]));if((q[i]!==0&&a===0)||(q[k]!==0&&z===0)||!normalOrZero(a)||!normalOrZero(z)||Math.abs(a-z)<=16*U*(Math.abs(a)+Math.abs(z)))return{ok:false,reason:'ambiguous-face'};if(a<z)k=i;}
let z=w.map((v,i)=>f(f(q[k]*v)+f(b[i]*Math.abs(w[k])))),err=z.map((v,i)=>32*U*(Math.abs(q[k]*w[i])+Math.abs(b[i]*Math.abs(w[k])))+32*MIN),en=norm(err),zn=norm(z),bound=zn>en?2*en/zn:Infinity;
if(!finite(z)||bound>1e-4)return{ok:false,reason:'uncertain-vector'};return{ok:true,k,z,bound};}
function homogeneousStudy(){let result=[];for(let type=0;type<5;type++){let s={type,n:0,accepted:0,wrongFace:0,viol:0,maxChord:0,reasons:{}};for(let j=0;j<4096;j++){let e=repr(Array.from({length:3},()=>10**u(-2,3))),p=repr(e.map(v=>v*u(-1,1))),o=repr(e.map(v=>v*u(-.8,.8))),d=repr(vec());if(type===1){d=[0,-0,0];d[j%3]=j&1?-1:1;}if(type===2){let k=j%3;p[k]=j&1?e[k]:-e[k];d[k]=j&2?0:d[k];}if(type===3){e=repr(Array.from({length:3},()=>10**u(-12,20)));p=repr(e.map(v=>v*u(-1,1)));o=repr(e.map(v=>v*u(-.95,.95)));d=repr(Array.from({length:3},()=>Math.sign(u(-1,1))*10**u(-30,30)));}if(type===4){e=[1,1,1];p=[0,0,0];d=repr([1,1+u(-1e-6,1e-6),u(-1,1)]);}
let r=ref(p,e,d,o),a=homogeneousSafe(p,e,d,o);s.n++;s.accepted+=a.ok;if(!a.ok){s.reasons[a.reason]=(s.reasons[a.reason]??0)+1;continue;}let err=norm(sub(unit(a.z),unit(r.q)));s.maxChord=Math.max(s.maxChord,err);s.viol+=err>a.bound+1e-12;s.wrongFace+=a.k!==r.k;}result.push(s);}console.log(JSON.stringify({homogeneous:result}));}
homogeneousStudy();

function sphereHit(p,d,c,r){let w=unit(d),q=sub(p,c),z=dot(w,q),disc=z*z-dot(q,q)+r*r;if(disc<0)return false;return -z+Math.sqrt(disc)>0&&-z-Math.sqrt(disc)>0;}
function wrongProxy(){let e=[5,3,7],o=[.4,-.3,.8],center=[1.5,.2,2.2],r=.75,n=4096,miss=0,falseHit=0,bad=0,guardN=0,guardBad=0,max=0;for(let i=0;i<n;i++){let p=e.map(v=>u(-.85,.85)*v);if(norm(sub(p,center))<r+.1){i--;continue;}let d=i%2?unit(add(sub(center,p),mul(vec(),.35))):unit(vec()),h=ref(p,e,d,o),actual=sphereHit(p,d,center,r),probe=sphereHit(o,h.q,center,r);miss+=actual&&!probe;falseHit+=!actual&&probe;let t=actual?[6,.1,.2]:wallRadiance(h.hit,e,h.k),z=probe?[6,.1,.2]:lookup(o,e,h.q),er=maxRGB(t,z);bad+=er>1e-5;max=Math.max(max,er);if(sameFace(p,e,d,.02,h.k)){guardN++;guardBad+=er>1e-5;}}
console.log(JSON.stringify({wrongProxy:{n,miss,falseHit,bad,guardN,guardBad,max}}));}
wrongProxy();
