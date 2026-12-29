// node periodic_prism_jones.js
const Z=[0,0],O=[1,0],C=(a,b=0)=>[a,b];
const add=(a,b)=>[a[0]+b[0],a[1]+b[1]], mul=(a,b)=>[a[0]*b[0]-a[1]*b[1],a[0]*b[1]+a[1]*b[0]], scale=(a,t)=>[a[0]*t,a[1]*t], abs2=a=>a[0]*a[0]+a[1]*a[1];
function div(a,b){let d=abs2(b);return [(a[0]*b[0]+a[1]*b[1])/d,(a[1]*b[0]-a[0]*b[1])/d]}
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0), cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]], norm=a=>Math.hypot(...a), unit=a=>a.map(x=>x/norm(a));
const axisN=i=>[i===0?1:0,i===1?1:0,i===2?1:0], cdot=(a,b)=>a.reduce((s,x,i)=>add(s,scale(b[i],x)),Z);
function amps(ci,eta){let t=eta*eta*(1-ci*ci),ct=t<=1?C(Math.sqrt(1-t)):C(0,Math.sqrt(t-1));let a=eta*ci,b=ci;return [div(add(C(a),scale(ct,-1)),add(C(a),ct)),div(add(C(b),scale(ct,-eta)),add(C(b),scale(ct,eta)))]}
function pack(m,log=0){let n=Math.sqrt(m.reduce((s,x)=>s+abs2(x),0));return n===0?{m:[Z,Z,Z,Z],log:-Infinity}:{m:m.map(x=>scale(x,1/n)),log:log+Math.log(n)}}
const I=()=>pack([O,Z,Z,O]);
function mm(a,b,ops){if(ops)ops.n++;let m=[];for(let i=0;i<2;i++)for(let j=0;j<2;j++)m.push(add(mul(a.m[2*i],b.m[j]),mul(a.m[2*i+1],b.m[2+j])));return pack(m,a.log+b.log)}
function pow(a,n,ops){let p=I();while(n>0){if(n%2===1)p=mm(a,p,ops);n=Math.floor(n/2);if(n)a=mm(a,a,ops)}return p}
function jones(i,d,basis,eta,ignorePhase=false){
 let s=unit(cross(axisN(i),d)),p=cross(s,d),[rs,rp]=amps(Math.abs(d[i]),eta);
 if(ignorePhase&&eta*eta*(1-d[i]*d[i])>1)return I();
 let v=basis.map(a=>dot(a,s)),w=basis.map(a=>dot(a,p)),J=[];
 for(let a=0;a<2;a++)for(let b=0;b<2;b++)J.push(add(scale(rs,v[a]*v[b]),scale(rp,-w[a]*w[b])));
 return pack(J);
}
function energy(J,d,basis,eta,length,sigma){let s=unit(cross(axisN(2),d)),p=cross(s,d),[rs,rp]=amps(d[2],eta),Ts=1-abs2(rs),Tp=1-abs2(rp),v=basis.map(a=>dot(a,s)),w=basis.map(a=>dot(a,p)),val=0;for(let j=0;j<2;j++)val+=.5*(Ts*abs2(cdot(v,[J.m[j],J.m[2+j]]))+Tp*abs2(cdot(w,[J.m[j],J.m[2+j]])));return 2*J.log+Math.log(val)-sigma*length}
function makeWord(g){
 let {ax,ay,Q,mx,my,K,r}=g;
 if(![ax,ay,Q,mx,my,K,r].every(Number.isSafeInteger)||Q<2||Q>65536||ax<=0||ay<=0||ax>=Q||ay>=Q||!mx||!my||Math.abs(mx)+Math.abs(my)>32||K<0||K>1000000||r<0||r>=Q)return {kind:'domain'};
 let events=[];for(let [i,a,m] of [[0,ax,mx],[1,ay,my]])for(let j=0;j<Math.abs(m);j++)events.push({i,num:m>0?(j+1)*Q-a:a+j*Q,den:Math.abs(m)*Q});
 events.sort((a,b)=>a.num*b.den-b.num*a.den);
 for(let j=1;j<events.length;j++)if(events[j].num*events[j-1].den===events[j-1].num*events[j].den)return {kind:'corner'};
 if(events.some(a=>a.num*Q===a.den*r))return {kind:'end_edge'};
 let word=events.map(a=>a.i),tail=events.filter(a=>a.num*Q<a.den*r).map(a=>a.i),counts=[Math.abs(mx)*K+tail.filter(a=>a===0).length,Math.abs(my)*K+tail.filter(a=>a===1).length];
 return {kind:'word',word,tail,counts};
}
function fast(g,ignorePhase=false,wrongOrder=false){
 let w=makeWord(g);if(w.kind!=='word')return w;let {W,H,P,mx,my,K,r,Q,eta,sigma}=g;
 if(!(W>0&&H>0&&P>0&&eta>1&&eta<3&&sigma>=0))return {kind:'domain'};
 let d=unit([mx*W/P,my*H/P,1]),L=P*(K+r/Q)/d[2],basis=[unit(cross(axisN(2),d)),null];basis[1]=cross(d,basis[0]);
 let t=d.map(x=>eta*eta*(1-x*x));if(t[2]>=1-1e-12)return {kind:'end_tir'};if(t.slice(0,2).some(x=>Math.abs(x-1)<1e-12))return {kind:'critical'};
 if(t[0]>1&&t[1]>1)return {kind:'previous_tir'};
 let J=[jones(0,d,basis,eta,ignorePhase),jones(1,d,basis,eta,ignorePhase)],ops={n:0};
 let total=w.counts[0]+w.counts[1],logBound=-sigma*L;
 for(let i=0;i<2;i++){let a=amps(Math.abs(d[i]),eta);logBound+=w.counts[i]*Math.log(Math.min(1,Math.max(...a.map(abs2))))}
 let product=I();
 if(wrongOrder)product=mm(pow(J[1],w.counts[1],ops),pow(J[0],w.counts[0],ops),ops);
 else{
  let block=I();for(let i of w.word)block=mm(J[i],block,ops);
  product=pow(block,K,ops);for(let i of w.tail)product=mm(J[i],product,ops);
 }
 let logE=energy(product,d,basis,eta,L,sigma);
 return {...w,kind:'accepted',logE,logBound,total,ops:ops.n,L,d};
}
// independent sequential geometry and physical 3D complex electric fields, rescaled at each event.
function direct(g){
 let {W,H,P,mx,my,K,r,Q,ax,ay,eta,sigma}=g,D=P*(K+r/Q),sx=mx*W/P,sy=my*H/P,x=ax*W/Q,y=ay*H/Q,z=0,d=unit([sx,sy,1]),d0=d.slice(),e0=unit(cross(axisN(2),d)),e1=cross(d,e0),E=[e0.map(x=>C(x)),e1.map(x=>C(x))],logScale=0,counts=[0,0],word=[];
 let cap=(Math.abs(mx)+Math.abs(my))*(K+1)+3;
 for(let j=0;j<cap;j++){
  let a=sx>0?(W-x)/sx:sx<0?-x/sx:Infinity,b=sy>0?(H-y)/sy:sy<0?-y/sy:Infinity,t=D-z;
  if(t<=a&&t<=b){
   let s=unit(cross(axisN(2),d)),p=cross(s,d),[rs,rp]=amps(d[2],eta);
   let out=E.reduce((a,e)=>a+.5*((1-abs2(rs))*abs2(cdot(s,e))+(1-abs2(rp))*abs2(cdot(p,e))),0);
   return {logE:2*logScale+Math.log(out)-sigma*D/d0[2],counts,word};
  }
  let i=a<b?0:1,tmin=Math.min(a,b);if(!(tmin>=0&&Number.isFinite(tmin)))return null;
  x+=sx*tmin;y+=sy*tmin;z+=tmin;
  let N=axisN(i).map(q=>q*Math.sign(d[i])),s=unit(cross(N,d)),pi=cross(s,d),dnext=d.slice();dnext[i]*=-1;let pr=cross(s,dnext),[rs,rp]=amps(Math.abs(d[i]),eta);
  E=E.map(e=>{let es=mul(rs,cdot(s,e)),ep=mul(rp,cdot(pi,e));return s.map((a,k)=>add(scale(es,a),scale(ep,pr[k])))});
  let f=Math.sqrt(E.reduce((s,e)=>s+e.reduce((v,x)=>v+abs2(x),0),0));if(f===0)return {logE:-Infinity,counts,word};E=E.map(e=>e.map(v=>scale(v,1/f)));logScale+=Math.log(f);d=dnext;
  if(i===0){x=sx>0?W:0;sx=-sx}else{y=sy>0?H:0;sy=-sy}counts[i]++;if(word.length<80)word.push(i);
 }
 return null;
}
let seed=681223;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
let S={cases:0,kinds:{},accepted:0,directFailed:0,countMismatch:0,maxLogError:0,maxEnergyAbs:0,maxRelVisible:0,energyBoundViolation:0,totalEvents:0,totalMatrixProducts:0,maxEvents:0,beneficial:0,shortFallback:0,darkBoundEligible:0,nonDarkBeneficial:0,nonDarkShort:0,visible:0,visibleCounterStrong:null,scalarCounter:null,orderCounter:null,phaseCounter:null};
function trial(g){let a=fast(g);S.cases++;S.kinds[a.kind]=(S.kinds[a.kind]||0)+1;if(a.kind!=='accepted')return;
 S.accepted++;let b=direct(g);if(!b){S.directFailed++;return}if(b.counts.some((x,i)=>x!==a.counts[i]))S.countMismatch++;
 let err=Math.abs(a.logE-b.logE),E=Math.exp(a.logE),R=Math.exp(b.logE);S.maxLogError=Math.max(S.maxLogError,err);S.maxEnergyAbs=Math.max(S.maxEnergyAbs,Math.abs(E-R));if(R>1e-8){S.visible++;S.maxRelVisible=Math.max(S.maxRelVisible,Math.abs(E-R)/R)}if(a.logE>a.logBound+1e-9)S.energyBoundViolation++;
 S.totalEvents+=a.total;S.totalMatrixProducts+=a.ops;S.maxEvents=Math.max(S.maxEvents,a.total);if(a.total>a.ops)S.beneficial++;else S.shortFallback++;
 if(a.logBound<Math.log(1e-8))S.darkBoundEligible++;else if(a.total>a.ops)S.nonDarkBeneficial++;else S.nonDarkShort++;
 if(E>1e-8){
  let [r0,r1,r2]=a.d.map(x=>amps(Math.abs(x),g.eta).map(abs2)),wrong=(.5*(r0[0]+r0[1]))**a.counts[0]*(.5*(r1[0]+r1[1]))**a.counts[1]*(1-.5*(r2[0]+r2[1]))*Math.exp(-g.sigma*a.L);
  let W=Math.exp(fast(g,false,true).logE),F=Math.exp(fast(g,true,false).logE);
  for(let [name,x] of [['scalarCounter',wrong],['orderCounter',W],['phaseCounter',F]]){let e=Math.abs(x-E)/E;let q={g,word:a.word,tail:a.tail,events:a.total,exact:E,wrong:x,err:e};if(!S[name]||e>S[name].err)S[name]=q;if(E>1e-4&&(!S.visibleCounterStrong||e>S.visibleCounterStrong.err))S.visibleCounterStrong={...q,method:name}}
 }
}
for(let i=0;i<900;i++){
 let Q=1024,ax=1+Math.floor(rnd()*1022),ay=1+Math.floor(rnd()*1022),mx=(rnd()<.5?-1:1)*(1+Math.floor(rnd()*6)),my=(rnd()<.5?-1:1)*(1+Math.floor(rnd()*6)),P=1,sx=.45+.95*rnd(),sy=.03+.55*rnd(),K=i<700?Math.floor(rnd()*10):30+Math.floor(rnd()*150),r=Math.floor(rnd()*Q),eta=1.02+.5*rnd();
 trial({Q,ax,ay,mx,my,P,W:sx/Math.abs(mx),H:sy/Math.abs(my),K,r,eta,sigma:.001*rnd()})
}
for(let i=0;i<60;i++){let Q=1024,mx=1,my=2,ax=100+3*i,ay=503-2*i;trial({Q,ax,ay,mx,my,P:1,W:.88,H:.12,K:1000+20*i,r:300,eta:1.19,sigma:.0001})}
S.cornerControl=makeWord({Q:1024,ax:512,ay:512,mx:1,my:1,K:4,r:1});
S.endControl=makeWord({Q:1024,ax:512,ay:200,mx:1,my:1,K:4,r:512});
console.log(JSON.stringify(S,null,2));