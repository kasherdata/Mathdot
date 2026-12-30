// Original finite signed S3 rotation-average study. No engine code.
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.hypot(...a),add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,s)=>a.map(x=>x*s),unit=a=>mul(a,1/norm(a)),I=[0,0,0,1],EPS=1e-5,clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const qm=(a,b)=>[a[3]*b[0]+a[0]*b[3]+a[1]*b[2]-a[2]*b[1],a[3]*b[1]-a[0]*b[2]+a[1]*b[3]+a[2]*b[0],a[3]*b[2]+a[0]*b[1]-a[1]*b[0]+a[2]*b[3],a[3]*b[3]-a[0]*b[0]-a[1]*b[1]-a[2]*b[2]];
const qc=q=>[-q[0],-q[1],-q[2],q[3]],rot=(q,v)=>qm(qm(q,[...v,0]),qc(q)).slice(0,3),axis=(u,h)=>[...mul(u,Math.sin(h)),Math.cos(h)];
const angular=(a,b)=>4*Math.asin(clamp(Math.min(norm(sub(a,b)),norm(add(a,b)))/2,0,1));
function logstep(q,inputs){let s=[0,0,0];for(const {q:p,w} of inputs){let d=qm(qc(q),p),v=d.slice(0,3),r=norm(v);if(r>0)s=add(s,mul(v,w*Math.atan2(r,d[3])/r));}return s;}
function advance(q,s){let l=norm(s);if(l===0)return q;return unit(qm(q,[...mul(s,Math.sin(l)/l),Math.cos(l)]));}
function chordal(inputs){const v=inputs.reduce((s,{q,w})=>add(s,mul(q,w)),[0,0,0,0]);return norm(v)<EPS?null:unit(v);}
function native(inputs,twoNoRest=false){let q=chordal(inputs),calls=0,steps=0;if(q===null)return {q:inputs[0].q,calls,steps};
 for(let i=0;i<4;i++){let s=logstep(q,inputs),h=norm(s);calls+=inputs.length;if(h<EPS)break;q=advance(q,s);steps++;if(h<.001||twoNoRest)break;}return {q,calls,steps};
}
function converged(inputs){let q=chordal(inputs);if(!q)return {q:inputs[0].q,res:Infinity,steps:0};let res=0,steps=0;for(;steps<200;steps++){let s=logstep(q,inputs);res=norm(s);if(res<1e-13)break;q=advance(q,s);}return {q,res,steps};}
function coeff(k){let a=1;for(let i=1;i<=k;i++)a*=i/(2*i+1);return a;}
function gate(inputs,tol,degree=2,twoNoRest=false,preferPoly=false){
 const W=inputs.reduce((s,x)=>s+x.w,0);
 if(inputs.some(x=>x.w<0||!Number.isFinite(x.w)||Math.abs(norm(x.q)-1)>1e-12)||!(W>.99&&W<1.01))return {kind:'fallback',why:'input'};
 const q=chordal(inputs);if(q===null)return {kind:'fallback',why:'undefined chordal'};
 const t=inputs.map(({q:p})=>dot(sub(q,p),sub(q,p))/2),T=Math.max(...t);
 if(!(T<.5))return {kind:'fallback',why:'spread'};
 const h=Math.sqrt(2*T),den=1-T/2,err=(d)=>h/den*coeff(d+1)*inputs.reduce((s,{w},i)=>s+w*t[i]**(d+1),0);
 const d0=err(0),rbar=h/Math.sqrt(den);
 function contract(d){const R=rbar+2*d,m=1-R*R/2,c=Math.max(Math.abs(1-W),Math.abs(1-W*m));if(!(m>=.5)||!(c<=.5))return null;const rest=twoNoRest?0:d*(c+c*c+c*c*c);return {m,rest,zeroBound:2*(d+rest)};}
 const coarse=contract(d0);if(!preferPoly&&coarse&&coarse.zeroBound<=tol)return {kind:'zero',q,bound:coarse.zeroBound,m:coarse.m,d0,T,calc:0};
 // positive series residual with common quaternion coordinate sum, one inverse product only.
 let v=[0,0,0,0];
 for(let i=0;i<inputs.length;i++){let p=0;for(let k=1;k<=degree;k++)p+=coeff(k)*t[i]**k;v=add(v,mul(inputs[i].q,inputs[i].w*p));}
 const s=qm(qc(q),v).slice(0,3),sn=norm(s),e=err(degree);
 if(sn+e<EPS)return {kind:'zero',q,bound:0,m:null,d0,T,calc:degree,provedNativeBreak:true};
 const refined=contract(sn+e);if(!refined)return {kind:'fallback',why:'curvature'};
 if(!preferPoly&&refined.zeroBound<=tol)return {kind:'zero',q,bound:refined.zeroBound,m:refined.m,d0,T,calc:degree,e};
 if(sn-e<=EPS){if(refined.zeroBound<=tol)return {kind:'zero',q,bound:refined.zeroBound,m:refined.m,d0,T,calc:degree,e};return {kind:'fallback',why:'native stop ambiguity'};}
 const bound=2*(e+refined.rest);
 if(bound<=tol)return {kind:'poly',q:advance(q,s),bound,m:refined.m,d0,T,calc:degree,e};
 if(refined.zeroBound<=tol)return {kind:'zero',q,bound:refined.zeroBound,m:refined.m,d0,T,calc:degree,e};
 return {kind:'fallback',why:'angular budget',bound,m:refined.m,d0,T};
}
function generate(seed,kind,N,spread){
 let s=seed;const rnd=()=>((s=(Math.imul(s,1664525)+1013904223)>>>0)/4294967296),v=()=>unit([rnd()-.5,rnd()-.5,rnd()-.5]);
 let center=axis(v(),kind==='rest'?.4:kind==='halfturn'?Math.PI/2-.002:.7*rnd()),u=v(),raw=[];
 for(let i=0;i<N;i++){
  let h=spread*(kind==='asymmetric'?(i===0?1:.15*rnd()):2*rnd()-1),a=kind==='aligned'?u:v(),q=qm(center,axis(a,h));
  if(kind==='wide')q=axis(v(),(Math.PI/2)*(rnd()*.6+.4));
  if(kind==='halfturn')q=axis(i%2?u:mul(u,-1),Math.PI/2-.00001*rnd());
  if(i%3===0)q=mul(q,-1);q=q[3]<0?mul(q,-1):q;
  raw.push({q:unit(q),w:kind==='asymmetric'?(i===0?.025:rnd()):.1+rnd()});
 }
 let total=raw.reduce((s,x)=>s+x.w,0),rest=kind==='rest'?.1+.5*rnd():0;raw.forEach(x=>x.w*=((1-rest)/total));if(rest)raw.push({q:I,w:rest});
 if(kind==='negative')raw[0].w=-raw[0].w;
 let point=mul(v(),.2+.8*rnd());
 return {inputs:raw,point,twoNoRest:N===2&&!rest};
}
function run(seed,count=1000,tol=.0002){
 const kinds=['close','asymmetric','aligned','rest','wide','halfturn','negative'],spread=[.005,.02,.05,.1,.2,.35,.5,.8],N=[2,3,4,8,16];
 const rows=[],S={};
 for(let i=0;i<count;i++){const k=kinds[i%kinds.length],sp=spread[Math.floor(i/kinds.length)%spread.length],n=N[Math.floor(i/(kinds.length*spread.length))%N.length],G=generate(seed+i*97,k,n,sp),{inputs,point,twoNoRest}=G;
 if(k==='negative'){let a=gate(inputs,tol,2,twoNoRest);rows.push({k,sp,n,kind:a.kind,why:a.why});continue;}
 const base=native(inputs,twoNoRest),trueMean=converged(inputs),q0=chordal(inputs),one=q0?advance(q0,logstep(q0,inputs)):base.q;
 for(const d of [1,2,3]){const a=gate(inputs,tol,d,twoNoRest),q=a.q||base.q,er=angular(q,base.q),erTrue=angular(q,trueMean.q),lever=norm(sub(rot(q,point),rot(base.q,point))),bound=a.bound;
  const key=k+'|'+sp+'|'+d+'|'+n;let v=S[key];if(!v)v=S[key]={k,sp,d,n,count:0,zero:0,poly:0,fallback:0,baseCalls:0,savedCalls:0,baseSteps:0,errMax:0,trueMax:0,baseTrueMax:0,zeroNativeMax:0,oneNativeMax:0,pointMax:0,certMax:0,viol:0,pointViol:0,nativeNoConverge:0};
  v.count++;v[a.kind]++;v.baseCalls+=base.calls;v.baseSteps+=base.steps;if(a.kind!=='fallback'){v.savedCalls+=base.calls;v.certMax=Math.max(v.certMax,bound);if(er>bound+1e-9)v.viol++;if(lever>bound*norm(point)+1e-9)v.pointViol++;}
  v.errMax=Math.max(v.errMax,er);v.trueMax=Math.max(v.trueMax,erTrue);v.baseTrueMax=Math.max(v.baseTrueMax,angular(base.q,trueMean.q));v.zeroNativeMax=Math.max(v.zeroNativeMax,q0?angular(q0,base.q):0);v.oneNativeMax=Math.max(v.oneNativeMax,angular(one,base.q));v.pointMax=Math.max(v.pointMax,lever);if(trueMean.res>1e-10)v.nativeNoConverge++;
 }
 }
 return {seed,count,tol,rows,summary:Object.values(S)};
}
if(typeof module!=='undefined')module.exports={run,generate,gate,native,converged,logstep,chordal,advance,angular,coeff};
