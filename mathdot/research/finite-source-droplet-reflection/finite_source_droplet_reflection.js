// node finite_source_droplet_reflection.js
const clamp=(x,a=-1,b=1)=>Math.max(a,Math.min(b,x));
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const add=(a,b)=>a.map((v,i)=>v+b[i]),mul=(a,s)=>a.map(v=>v*s);
const norm=a=>Math.hypot(...a), unit=a=>mul(a,1/norm(a));
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
function amps(x,eta){let y=Math.sqrt(1-(1-x*x)/(eta*eta));return [(x-eta*y)/(x+eta*y),(eta*x-y)/(eta*x+y)]}
function fresnel(x,eta){let [s,p]=amps(x,eta);return .5*(s*s+p*p)}
function dotRange(t,ca,sa){let s=Math.sqrt(Math.max(0,1-t*t));return [t<=-ca?-1:t*ca-s*sa,t>=ca?1:t*ca+s*sa]}
function frRange(x0,x1,eta){let a=amps(x0,eta),b=amps(x1,eta),lo=0,hi=0;for(let i=0;i<2;i++){let a2=a[i]*a[i],b2=b[i]*b[i];lo+=a[i]*b[i]<=0?0:Math.min(a2,b2);hi+=Math.max(a2,b2)}return [lo/2,hi/2]}
function gate(c,v,l,alpha,eta,p){
 if(!(c>=-.99&&c<1&&eta>1&&eta<2&&alpha>=0&&alpha<Math.PI/2&&v[2]>=.05&&p>0))return {kind:'domain'};
 let ca=Math.cos(alpha),sa=Math.sin(alpha),dz=dotRange(l[2],ca,sa),dp=dotRange(dot(v,l),ca,sa);
 if(dz[0]<.05)return {kind:'horizon'};
 // reuse previous cap geometry separation proof for both view and all light directions.
 let d=c>=0?Math.sqrt(1-c*c):1;
 if(!(Math.min(v[2],dz[0])*p>2*d+1e-9))return {kind:'overlap'};
 let den0=Math.sqrt(Math.max(0,2+2*dp[0])),den1=Math.sqrt(2+2*dp[1]);
 if(den0<1e-8)return {kind:'domain'};
 // exact real interval for half-vector vertical coordinate.
 let h0=(v[2]+dz[0])/den1,h1=(v[2]+dz[1])/den0;
 if(h1<c-1e-12)return {kind:'zero',value:0};
 if(h0<c+1e-12)return {kind:'clipped'};
 let [lo,hi]=frRange(den0/2,den1/2,eta);
 if(lo<=0)return {kind:'fresnel'};
 // Guarded central direction; separately compare the first angular moment of the uniform cap.
 let value=fresnel(Math.sqrt((1+dot(v,l))/2),eta),bound=Math.max(value-lo,hi-value)/lo;
 if(bound>.01)return {kind:'fresnel'};
 return {kind:'accepted',value,lo,hi,bound,meanValue:fresnel(Math.sqrt((1+dot(v,l)*(1+ca)/2)/2),eta)};
}
function GL(n){let a=[];for(let i=0;i<n;i++){let x=Math.cos(Math.PI*(i+.75)/(n+.5));function pd(x){let p=1,q=x;for(let j=1;j<n;j++){let r=((2*j+1)*x*q-j*p)/(j+1);p=q;q=r}return [q,n*(x*q-p)/(x*x-1)]}for(let k=0;k<20;k++){let [p,d]=pd(x),y=x-p/d;if(Math.abs(y-x)<1e-15){x=y;break}x=y}let [,d]=pd(x);a.push([(x+1)/2,1/((1-x*x)*d*d)])}return a}
const gl={};for(let n of [4,8,32,64,128,256])gl[n]=GL(n);
function point(c,v,l,eta){let h=add(v,l),d=norm(h);return d>0&&h[2]/d>=c?fresnel(d/2,eta):0}
// Reference integrates the equivalent outgoing-to-incoming specular map over solid-angle source cap.
function quad(c,v,l,alpha,eta,n,m){
 const a=Math.cos(alpha),e=unit(cross(Math.abs(l[2])<.9?[0,0,1]:[1,0,0],l)),f=cross(l,e);
 let val=0;
 // dot products only: source point dz, and incident-view dot; same half mapping derived independently per sample.
 const vz=v[2],d0=dot(v,l),d1=dot(v,e),d2=dot(v,f);
 for(const [x,w] of gl[n]){
  let q=a+(1-a)*x,r=Math.sqrt(1-q*q);
  for(let j=0;j<m;j++){
   let phi=2*Math.PI*(j+.5)/m,P=Math.cos(phi),Q=Math.sin(phi),lz=q*l[2]+r*(P*e[2]+Q*f[2]),vl=q*d0+r*(P*d1+Q*d2),d=Math.sqrt(Math.max(0,2+2*vl));
   if(d>0&&(vz+lz)/d>=c)val+=w/m*fresnel(d/2,eta);
  }
 }return val;
}
// Numerical Jacobian of reflection map n -> 2(n·l)n-l: finite differences in orthonormal sphere tangent basis.
function jacobian(n,l){let a=unit(cross(Math.abs(n[2])<.9?[0,0,1]:[1,0,0],n)),b=cross(n,a),eps=1e-6;
 function ref(x){return add(mul(x,2*dot(x,l)),mul(l,-1))}
 function diff(t){return mul(add(ref(unit(add(n,mul(t,eps)))),mul(ref(unit(add(n,mul(t,-eps)))),-1)),.5/eps)}
 return norm(cross(diff(a),diff(b)));
}

// Optional bound-refinement research fallback, not cheap in worst case.
// For each equal-solid-angle polar rectangle, bound all directions by a containing spherical cap.
function intervalFallback(c,v,l,alpha,eta,budget=50000){
 let ca=Math.cos(alpha),e=unit(cross(Math.abs(l[2])<.9?[0,0,1]:[1,0,0],l)),f=cross(l,e);
 let globz=dotRange(l[2],ca,Math.sin(alpha)),globp=dotRange(dot(v,l),ca,Math.sin(alpha));
 let heap=[],sumlo=0,sumhi=0,used=0;
 function push(a){let i=heap.length;heap.push(a);while(i){let j=(i-1)>>1;if(heap[j].gap>=a.gap)break;heap[i]=heap[j];i=j;heap[i]=a}}
 function pop(){let a=heap[0],b=heap.pop();if(heap.length){let i=0;heap[0]=b;while(true){let j=2*i+1;if(j>=heap.length)break;if(j+1<heap.length&&heap[j+1].gap>heap[j].gap)j++;if(heap[j].gap<=b.gap)break;heap[i]=heap[j];i=j;heap[i]=b}}return a}
 function make(u0,u1,p0,p1){
  let t0=Math.acos(ca+(1-ca)*u1),t1=Math.acos(ca+(1-ca)*u0),t=(t0+t1)/2,p=(p0+p1)/2;
  let mid=add(mul(l,Math.cos(t)),mul(add(mul(e,Math.cos(p)),mul(f,Math.sin(p))),Math.sin(t)));
  let radial=(t1-t0)/2,az=Math.sin(t1)*(p1-p0)/2,rad=radial+az;
  let z=dotRange(mid[2],Math.cos(rad),Math.sin(rad)),d=dotRange(dot(v,mid),Math.cos(rad),Math.sin(rad));
  z=[Math.max(z[0],globz[0]),Math.min(z[1],globz[1])];d=[Math.max(d[0],globp[0]),Math.min(d[1],globp[1])];
  let d0=Math.sqrt(2+2*d[0]),d1=Math.sqrt(2+2*d[1]),h0=(v[2]+z[0])/d1,h1=(v[2]+z[1])/d0;
  let [lo,hi]=h1<c?[0,0]:frRange(d0/2,d1/2,eta);if(h0<c)lo=0;
  let w=(u1-u0)*(p1-p0)/(2*Math.PI);lo*=w;hi*=w;
  return {u0,u1,p0,p1,lo,hi,gap:hi-lo,radial,az}
 }
 function insert(a){used++;sumlo+=a.lo;sumhi+=a.hi;if(a.gap>0)push(a)}
 for(let j=0;j<8;j++)insert(make(0,1,j*Math.PI/4,(j+1)*Math.PI/4));
 while(heap.length&&used+2<=budget&&(sumhi-sumlo)>.02*sumlo&&sumhi-sumlo>1e-10){
  let a=pop();sumlo-=a.lo;sumhi-=a.hi;
  if(a.radial>a.az){let m=(a.u0+a.u1)/2;insert(make(a.u0,m,a.p0,a.p1));insert(make(m,a.u1,a.p0,a.p1))}
  else{let m=(a.p0+a.p1)/2;insert(make(a.u0,a.u1,a.p0,m));insert(make(a.u0,a.u1,m,a.p1))}
 }
 return {lo:sumlo,hi:sumhi,used,certifiedRelative:sumlo>0&&(sumhi-sumlo)<=.02*sumlo,relativeWidth:(sumhi-sumlo)/Math.max(sumlo,1e-30)}
}

let seed=927154;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
function dir(z,phi){let r=Math.sqrt(1-z*z);return [r*Math.cos(phi),r*Math.sin(phi),z]}
let S={cases:0,kinds:{},smallCases:0,smallSolved:0,maxAcceptedRel:0,meanAcceptedRel:0,positiveAccepted:0,maxBoundExcess:0,zeroViolations:0,numericConvergenceAccepted:0,maxGL4:0,maxGL8:0,maxPointAccepted:0,meanPointAccepted:0,maxMomentAccepted:0,meanMomentAccepted:0,clippedCounter:null,clippedSmallCounter:null,pointOverestimate:null,acceptedFailures:0,jacobianMaxRelative:0};
function trial(c,v,l,a,eta,p){
 S.cases++;let g=gate(c,v,l,a,eta,p);S.kinds[g.kind]=(S.kinds[g.kind]||0)+1;
 if(a<=.01){S.smallCases++;if(g.kind==='accepted'||g.kind==='zero')S.smallSolved++}
 if(['domain','horizon','overlap'].includes(g.kind))return;
 let r=quad(c,v,l,a,eta,64,128),r2=quad(c,v,l,a,eta,128,256);
 if(g.kind==='zero'){if(r2!==0)S.zeroViolations++;return}
 if(g.kind==='accepted'){
  let e=Math.abs(g.value-r2)/r2;S.positiveAccepted++;S.maxAcceptedRel=Math.max(S.maxAcceptedRel,e);S.meanAcceptedRel+=e;S.maxBoundExcess=Math.max(S.maxBoundExcess,e-g.bound);S.numericConvergenceAccepted=Math.max(S.numericConvergenceAccepted,Math.abs(r-r2)/r2);
  S.maxGL4=Math.max(S.maxGL4,Math.abs(quad(c,v,l,a,eta,4,8)-r2)/r2);
  S.maxGL8=Math.max(S.maxGL8,Math.abs(quad(c,v,l,a,eta,8,16)-r2)/r2);
  let ep=Math.abs(point(c,v,l,eta)-r2)/r2;S.maxPointAccepted=Math.max(S.maxPointAccepted,ep);S.meanPointAccepted+=ep;let em=Math.abs(g.meanValue-r2)/r2;S.maxMomentAccepted=Math.max(S.maxMomentAccepted,em);S.meanMomentAccepted+=em;
  if(e>g.bound+1e-10||e>.010000001)S.acceptedFailures++;
 }
 if(g.kind==='clipped'&&r2>.005){let baseline=point(c,v,l,eta),err=Math.abs(baseline-r2)/r2;if(!S.clippedCounter||err>S.clippedCounter.err)S.clippedCounter={c,v,l,a,eta,p,reference:r2,coarse:r,baseline,err};let item={c,v,l,a,eta,p,reference:r2,coarse:r,baseline,err};if(a<=.01&&(!S.clippedSmallCounter||err>S.clippedSmallCounter.err))S.clippedSmallCounter=item;if(baseline>r2&&(!S.pointOverestimate||err>S.pointOverestimate.err))S.pointOverestimate=item}
}
for(let i=0;i<640;i++){
 let v=dir(.06+.94*rnd(),2*Math.PI*rnd()),l=dir(.06+.94*rnd(),2*Math.PI*rnd()),a=i%3===0?.00465:i%3===1?.015*rnd():.03+.35*rnd(),p=2+28*rnd(),eta=1.3+.25*rnd();
 let c=i%4===0?clamp(unit(add(v,l))[2]+(.5-rnd())*a*.8,-.9,.999):-.8+1.79*rnd();
 trial(c,v,l,a,eta,p)
}
for(let i=0;i<128;i++){let n=dir(rnd(),rnd()*2*Math.PI),l=dir(rnd(),rnd()*2*Math.PI);if(dot(n,l)>.03){let exact=4*dot(n,l),j=jacobian(n,l);S.jacobianMaxRelative=Math.max(S.jacobianMaxRelative,Math.abs(j-exact)/exact)}}
S.meanAcceptedRel/=S.positiveAccepted;S.meanPointAccepted/=S.positiveAccepted;S.meanMomentAccepted/=S.positiveAccepted;
for(let key of ['clippedCounter','clippedSmallCounter','pointOverestimate'])if(S[key]){let q=S[key];q.refined=quad(q.c,q.v,q.l,q.a,q.eta,256,1024);q.interval=intervalFallback(q.c,q.v,q.l,q.a,q.eta)}
console.log(JSON.stringify(S,null,2));