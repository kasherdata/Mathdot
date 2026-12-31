"use strict";
const A=(c,m)=>{if(!c)throw Error(m)},abs=x=>x<0n?-x:x;
const C3=[1n,3n,3n,1n],C6=[1n,6n,15n,20n,15n,6n,1n];
function domain(x,y){return x.length===4&&y.length===4&&x[0]===0&&x[3]>0&&x.every((z,i)=>Number.isInteger(z)&&z>=0&&z<=65536&&(i===0||z>=x[i-1]))&&y.every(z=>Number.isInteger(z)&&Math.abs(z)<=65536)}
function classify(x,y,eps,more=true){if(!domain(x,y)||!Number.isSafeInteger(eps*256)||eps<0||eps>65536)return{kind:"UNKNOWN"};
 const d=BigInt(x[3]),dy=BigInt(y[3]-y[0]),X=x.map(BigInt),Y=y.map(BigInt),e=BigInt(eps*256),r1=d*(Y[1]-Y[0])-dy*X[1],r2=d*(Y[2]-Y[0])-dy*X[2];
 if(X[1]*3n===d&&X[2]*3n===d*2n)return {kind:"cubic"};
 if(768n*abs(r1)<=4n*d*e&&768n*abs(r2)<=4n*d*e)return {kind:"line"};
 if(!more||r1*r2<=0n||abs(r1)>4n*abs(r2)||abs(r2)>4n*abs(r1))return{kind:"fallback",tested:0};
 const sx=X.reduce((a,v,i)=>a+v*C3[i],0n),sy=Y.reduce((a,v,i)=>a+v*C3[i],0n),p=(d*sy-8n*d*Y[0]-dy*sx)*8n*d,q=sx*(8n*d-sx);
 if(q<=0n)return{kind:"fallback",tested:0};
 let r=[];for(let i=0;i<=6;i++){let ex=0n,ey=0n,xx=0n;for(let j=Math.max(0,i-3);j<=Math.min(3,i);j++){let w=C3[j]*C3[i-j];ex+=w*X[j];ey+=w*Y[j];xx+=w*X[j]*X[i-j]}
 let n=q*d*d*(ey-Y[0]*C6[i])-(q*d*dy+p*d)*ex+p*xx;r.push(n*(60n/C6[i]))}
 const den=60n*q*d*d;
 function pass(z,b){return z.every(v=>abs(v)*256n<=e*b)}
 function split(z){let a=z.slice(),l=[a[0]*64n],r=[a[6]*64n];for(let j=1;j<=6;j++){a=a.slice(0,-1).map((v,i)=>v+a[i+1]);l.push(a[0]*(1n<<BigInt(6-j)));r.push(a[a.length-1]*(1n<<BigInt(6-j)))}return[l,r.reverse()]}
 if(pass(r,den))return{kind:"quad",p,q,tested:1,depth:0};
 const [l,h]=split(r);if(pass(l,den*64n)&&pass(h,den*64n))return{kind:"quad",p,q,tested:1,depth:1};
 const z=[...split(l),...split(h)];if(z.every(a=>pass(a,den*4096n)))return{kind:"quad",p,q,tested:1,depth:2};
 return{kind:"fallback",tested:1}
}
function bez(a,u){const t=1-u;return t*t*t*a[0]+3*t*t*u*a[1]+3*t*u*u*a[2]+u*u*u*a[3]}
function deriv(a,u){let t=1-u;return 3*(t*t*(a[1]-a[0])+2*t*u*(a[2]-a[1])+u*u*(a[3]-a[2]))}
function godot(x,y,t){let l=0,h=1;for(let i=0;i<10;i++){let m=(l+h)/2;if(bez(x,m)<t)l=m;else h=m}let a=bez(x,l),b=bez(x,h),s=(t-a)/(b-a);return {v:bez(y,l)*(1-s)+bez(y,h)*s,evals:14}}
function guardedNewton(x,y,t,eps){if(t===0)return{v:y[0],evals:0};if(t===x[3])return{v:y[3],evals:0};let l=0,h=1,u=t/x[3],n=0;const Ly=3*Math.max(...y.slice(1).map((z,i)=>Math.abs(z-y[i]))),mx=3*Math.min(...x.slice(1).map((z,i)=>z-x[i]));for(let i=0;i<60;i++){let f=bez(x,u)-t;n++;if(mx>0&&Ly*Math.abs(f)/mx<eps*.25)return{v:bez(y,u),evals:n+1};if(f<0)l=u;else h=u;if(Ly*(h-l)<eps*.25)return{v:bez(y,(l+h)/2),evals:n+1};const d=deriv(x,u);n++;let v=u-f/d;u=Number.isFinite(v)&&v>l&&v<h?v:(l+h)/2}return{v:bez(y,(l+h)/2),evals:n+1}}
function exactOracle(x,y,t){const D=1n<<45n,den=D**3n,X=x.map(BigInt),Y=y.map(BigInt),T=BigInt(t)*den;const f=(a,k)=>{const m=D-k;return a[0]*m**3n+3n*a[1]*m*m*k+3n*a[2]*m*k*k+a[3]*k**3n};let l=0n,h=D;while(h-l>1n){let m=(l+h)>>1n;if(f(X,m)<T)l=m;else h=m}let vl=f(Y,l),vh=f(Y,h),L=3n*Y.slice(1).reduce((a,z,i)=>abs(z-Y[i])>a?abs(z-Y[i]):a,0n),pad=L*D*D;return {lower:vl-pad,upper:vl+pad,den,mid:Number(vl)/Number(den)}}
function value(x,y,t,m){const d=x[3];if(m.kind==="cubic")return bez(y,t/d);if(m.kind==="line")return y[0]+(y[3]-y[0])*t/d;if(m.kind==="quad")return y[0]+(y[3]-y[0])*t/d+Number(m.p)/Number(m.q)*t*(d-t)/(d*d);throw Error("not spec")}
function exactValue(x,y,t,m){let d=BigInt(x[3]),k=BigInt(t),Y=y.map(BigInt);if(m.kind==="cubic"){const a=d-k;return [Y[0]*a**3n+3n*Y[1]*a*a*k+3n*Y[2]*a*k*k+Y[3]*k**3n,d**3n]};const line=Y[0]*d+(Y[3]-Y[0])*k;if(m.kind==="line")return[line,d];return[line*m.q*d+m.p*k*(d-k),m.q*d*d]}
function prove(x,y,t,m,eps){const z=exactOracle(x,y,t),[p,q]=exactValue(x,y,t,m),e=BigInt(eps*256)*q*z.den;return abs(p*z.den-z.lower*q)*256n<=e&&abs(p*z.den-z.upper*q)*256n<=e}
function rng(seed){return()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}}
function make(kind,r){let d=3072,xa=Math.round(r()*d),xb=Math.round(r()*d),x=[0,Math.min(xa,xb),Math.max(xa,xb),d],y0=Math.round((r()-.5)*3000),dy=Math.round((r()-.5)*4000),a=Math.round((r()-.5)*5000),y=[y0,Math.round((r()-.5)*7000),Math.round((r()-.5)*7000),y0+dy];
 function line(){y=[y0,Math.round(y0+dy*x[1]/d),Math.round(y0+dy*x[2]/d),y0+dy]}
 switch(kind){
 case "linear_time":x=[0,1024,2048,d];break;
 case "line_warp":line();break;
 case "exact_line_warp":{dy=d*(r()<.5?1:-1);line();break}
 case "near_line":line();y[1]+=Math.round((r()-.5)*5);y[2]+=Math.round((r()-.5)*5);break;
 case "exact_quad_warp":{x=[0,1024,2048,d];y=[y0,y0+Math.round(dy/3+a/3),y0+Math.round(2*dy/3+a/3),y0+dy];break}
 case "near_quadratic":x=[0,1024+Math.round((r()-.5)*4),2048+Math.round((r()-.5)*4),d];y=[y0,Math.round(y0+dy/3+a/3),Math.round(y0+2*dy/3+a/3),y0+dy];break;
 case "larger_quad_warp":x=[0,1024+Math.round((r()-.5)*120),2048+Math.round((r()-.5)*120),d];y=[y0,Math.round(y0+dy/3+a/3),Math.round(y0+2*dy/3+a/3),y0+dy];break;
 case "flat_end":x=[0,0,0,d];break;
 case "flat_start":x=[0,d,d,d];break;
 case "cusp":x=[0,0,d,d];break;
 case "opposite":line();y[1]+=1000;y[2]-=1000;break;
 case "random":break;
 default:throw Error(kind)}
 return{x,y,d}}
function test(seeds,per,eps){const kinds=["linear_time","exact_line_warp","line_warp","near_line","near_quadratic","larger_quad_warp","flat_end","flat_start","cusp","opposite","random"];let rows=[];for(const seed of seeds){let r=rng(seed);for(const kind of kinds){let count={line:0,cubic:0,quad:0,fallback:0},depth=[0,0,0],records={base:0,newton:0,hybrid:0,maxBase:0,maxNewton:0,maxHybrid:0,violBase:0,violNewton:0,violHybrid:0,proof:0,proofUnknown:0,quadTest:0,queries:0,dispatchGodot:0,maxDispatchGodot:0,violDispatchGodot:0,specialistHigherThanGodot:0,strongGodot:0,strongNewton:0,exactTrivial:0};for(let i=0;i<per;i++){const {x,y,d}=make(kind,r),m=dispatch(x,y,eps,64);count[m.kind]++;const trivial=3*x[1]===d&&3*x[2]===2*d||d*(y[1]-y[0])===(y[3]-y[0])*x[1]&&d*(y[2]-y[0])===(y[3]-y[0])*x[2];if(trivial)records.exactTrivial++;records.quadTest+=m.tested||0;if(m.kind==="quad")depth[m.depth]++;for(let j=0;j<64;j++){const t=j===0?1:j===1?d-1:Math.floor(r()*d);const a=godot(x,y,t),b=guardedNewton(x,y,t,eps),z=exactOracle(x,y,t).mid,v=m.kind==="fallback"?b.v:value(x,y,t,m);if(m.kind!=="fallback"){if(prove(x,y,t,m,eps))records.proof++;else records.proofUnknown++}records.base+=a.evals;records.newton+=b.evals;records.strongGodot+=trivial?1:a.evals;records.strongNewton+=trivial?1:b.evals;records.hybrid+=m.kind==="fallback"?b.evals:m.kind==="cubic"?1:0;const g=m.kind==="fallback"?a.v:v;records.dispatchGodot+=m.kind==="fallback"?a.evals:m.kind==="cubic"?1:0;records.maxDispatchGodot=Math.max(records.maxDispatchGodot,Math.abs(g-z));records.violDispatchGodot+=Math.abs(g-z)>eps;records.specialistHigherThanGodot+=m.kind!=="fallback"&&Math.abs(v-z)>Math.abs(a.v-z)+1e-9;records.maxBase=Math.max(records.maxBase,Math.abs(a.v-z));records.maxNewton=Math.max(records.maxNewton,Math.abs(b.v-z));records.maxHybrid=Math.max(records.maxHybrid,Math.abs(v-z));records.violBase+=Math.abs(a.v-z)>eps;records.violNewton+=Math.abs(b.v-z)>eps;records.violHybrid+=Math.abs(v-z)>eps;records.queries++}}rows.push({kind,seed,eps,count,depth,records})}}return rows}
function dispatch(x,y,eps,planned){if(!domain(x,y)||!Number.isSafeInteger(eps*256)||eps<0||eps>65536)return{kind:"UNKNOWN"};let d=x[3],dy=y[3]-y[0],a=d*(y[1]-y[0])-dy*x[1],b=d*(y[2]-y[0])-dy*x[2];if(3*x[1]===d&&3*x[2]===2*d)return{kind:"cubic"};if(a===0&&b===0)return{kind:"line"};if(planned<64)return{kind:"fallback"};if(768*Math.abs(a)<=4*d*eps*256&&768*Math.abs(b)<=4*d*eps*256)return{kind:"line"};if((a<=0&&b>=0||a>=0&&b<=0)||Math.abs(a)>4*Math.abs(b)||Math.abs(b)>4*Math.abs(a))return{kind:"fallback"};return classify(x,y,eps)}
function timeCheck(){let rows=[];const kinds=["linear_time","exact_line_warp","line_warp","near_line","near_quadratic","larger_quad_warp","flat_end","flat_start","cusp","opposite","random"];for(let q of [4,24,64,256])for(let seed of [7053,12204,17191]){let r=rng(seed),cases=[];for(const kind of kinds)for(let i=0;i<80;i++){let x=make(kind,r);x.ts=Array.from({length:q},()=>Math.floor(r()*x.d));cases.push(x)}let times={},cs={};for(const mode of seed%2?["strong","hybrid"]:["hybrid","strong"]){let t=Date.now(),sum=0,counts={line:0,cubic:0,quad:0,fallback:0};for(const {x,y,ts} of cases){const m=dispatch(x,y,1,mode==="strong"?0:q);counts[m.kind]++;for(const u of ts){sum+=m.kind==="fallback"?godot(x,y,u).v:value(x,y,u,m)}}times[mode]=Date.now()-t;cs[mode]={sum,counts}}rows.push({q,seed,times,cs})}return rows}
function negatives(){const bad=[[0,3000,-100,3072],[0,-1,1024,3072],[0,4000,4500,3072],[0,0,0,0],[0,NaN,1,3072],[0,1.5,100,3072]];for(const x of bad)A(dispatch(x,[0,1,2,3],1,100).kind==="UNKNOWN","unsupported");
 const fp=[[0,1200,2400,3072],[0,1,3071,3072],[0,0,0,3072]];let checked=0;for(const x of fp){let y=[-65536,65536,-65536,65536],m=dispatch(x,y,0.0625,100);A(m.kind==="fallback","steep unsupported specialization");for(const t of [1,2,1536,3070,3071]){let a=godot(x,y,t);let z=exactOracle(x,y,t).mid;checked++;if(!Number.isFinite(a.v)||!Number.isFinite(z))throw Error("nonfinite")}}return{unsupported:bad.length,steep:checked}}

console.log(JSON.stringify({gated:[...test([77131,52637],50,1),...test([93881,42649],50,.0625)],timing:timeCheck(),negative:negatives()},null,2));
