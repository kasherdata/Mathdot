// node polarized_sky_reflection.js. Single-Rayleigh plus known unpolarized radiance; no GGX.
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const scale=(a,s)=>a.map(x=>x*s),add=(a,b)=>a.map((x,i)=>x+b[i]),norm=a=>Math.hypot(...a),unit=a=>scale(a,1/norm(a)),clamp=x=>Math.max(-1,Math.min(1,x));
function power(c,eta){let t=Math.sqrt(1-(1-c*c)/(eta*eta));let rs=(c-eta*t)/(c+eta*t),rp=(eta*c-t)/(eta*c+t);return [rs*rs,rp*rp]}
function amp(c,eta){let t=Math.sqrt(1-(1-c*c)/(eta*eta));return [(c-eta*t)/(c+eta*t),(eta*c-t)/(eta*c+t)]}
function exact(n,l,s,eta,f){let c=clamp(dot(n,l)),[Rs,Rp]=power(c,eta),F=(Rs+Rp)/2,u=clamp(dot(s,l));if(1-c*c<1e-14||f===0)return F;let es=unit(cross(n,l)),ep=cross(es,l),w=1+u*u;return (1-f)*F+f*(Rs*(1-dot(s,es)**2)+Rp*(1-dot(s,ep)**2))/w}
function robustQ(n,l,s,eta,f){let c=clamp(dot(n,l)),[Rs,Rp]=power(c,eta),F=(Rs+Rp)/2,u=clamp(dot(s,l));if(1-c*c<1e-14||f===0)return F;let a=dot(s,n)-u*c,Q=f*(2*a*a/(1-c*c)-(1-u*u))/(1+u*u);return F+.5*(Rs-Rp)*Q}
function reference(n,l,sun,eta,f){
 let c=clamp(dot(n,l)),[Rs,Rp]=power(c,eta),e=cross(n,l);
 if(norm(e)<1e-7)return (Rs+Rp)/2;
 e=unit(e);let p=cross(e,l),P=w=>w.map((x,i)=>w.map((y,j)=>(i===j?1:0)-x*y));
 let A=P(l),B=P(sun);
 // Independently form 3D coherency C=A B A, normalize by trace, mix unpolarized transverse projector A/2.
 function apply(M,x){return M.map(row=>dot(row,x))}
 let tr=0;for(let i=0;i<3;i++){let x=[0,0,0];x[i]=1;tr+=apply(A,apply(B,apply(A,x)))[i]}
 let intensity=x=>(1-f)*.5*dot(x,apply(A,x))+f*dot(x,apply(A,apply(B,apply(A,x))))/tr;
 return Rs*intensity(e)+Rp*intensity(p);
}
function dotRange(t,a){let ca=Math.cos(a),sa=Math.sin(a),s=Math.sqrt(Math.max(0,1-t*t));return [t<=-ca?-1:t*ca-s*sa,t>=ca?1:t*ca+s*sa]}
function differences(c0,c1,eta){let a=amp(c0,eta),b=amp(c1,eta),lo=[],hi=[];for(let i=0;i<2;i++){lo[i]=a[i]*b[i]<=0?0:Math.min(a[i]*a[i],b[i]*b[i]);hi[i]=Math.max(a[i]*a[i],b[i]*b[i])}return Math.max(Math.abs(hi[0]-lo[1]),Math.abs(hi[1]-lo[0]))}
function maxP(a,b){let u=a<=0&&b>=0?0:Math.min(Math.abs(a),Math.abs(b));return (1-u*u)/(1+u*u)}
const N=[0,0,1],EPS=.001;
function reflected(v,m){return add(scale(m,2*dot(v,m)),scale(v,-1))}
function gateMirror(n,l,s,eta,f){let c=clamp(dot(n,l)),[Rs,Rp]=power(c,eta),u=clamp(dot(s,l)),b=f*.5*Math.abs(Rs-Rp)*(1-u*u)/(1+u*u);return {skip:b<=EPS,b,F:(Rs+Rp)/2}}
function gateCone(v,s,beta,eta,f){
 let central=reflected(v,N),[c0,c1]=dotRange(v[2],beta),[z0]=dotRange(central[2],2*beta);
 if(c0<.02||z0<.02)return {kind:'domain'};
 let [a,b]=dotRange(clamp(dot(s,central)),2*beta),B=f*.5*differences(c0,c1,eta)*maxP(a,b);
 return {kind:B<=EPS?'skip':'full',B};
}
function GL(n){let pts=[];for(let i=0;i<n;i++){let x=Math.cos(Math.PI*(i+.75)/(n+.5));function pd(x){let p=1,q=x;for(let j=1;j<n;j++){let r=((2*j+1)*x*q-j*p)/(j+1);p=q;q=r}return [q,n*(x*q-p)/(x*x-1)]}for(let k=0;k<20;k++){let[p,d]=pd(x),y=x-p/d;if(Math.abs(y-x)<1e-15){x=y;break}x=y}let[,d]=pd(x);pts.push([(x+1)/2,1/((1-x*x)*d*d)])}return pts}
const grids={};for(let i of [4,16,32])grids[i]=GL(i);
function cone(v,s,beta,eta,f,n,m){let ca=Math.cos(beta),I=0,pol=0,ref=0,unp=0;
 for(let [t,w] of grids[n]){let c=ca+(1-ca)*t,r=Math.sqrt(Math.max(0,1-c*c));for(let j=0;j<m;j++){let p=2*Math.PI*(j+.5)/m,facet=[r*Math.cos(p),r*Math.sin(p),c],l=reflected(v,facet),u=dot(s,l),intensity=.3+.35*(1+u*u),weight=w/m*intensity;I+=weight;pol+=weight*robustQ(facet,l,s,eta,f);ref+=weight*reference(facet,l,s,eta,f);let[R1,R2]=power(dot(facet,l),eta);unp+=weight*(R1+R2)/2}}
 return {pol:pol/I,reference:ref/I,unp:unp/I};
}
let seed=886322;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return(seed+.5)/4294967296}
function dir(z,a){let r=Math.sqrt(1-z*z);return [r*Math.cos(a),r*Math.sin(a),z]}
let S={mirrorCases:0,mirrorSkip:0,mirrorFull:0,maxExactError:0,maxQError:0,skipWorst:0,mirrorBoundViolations:0,mirrorPassivityViolations:0,unpMeanError:0,unpMaxError:0,roughCases:0,roughDomain:0,roughSkip:0,roughFull:0,roughRefMax:0,roughSkipWorst:0,roughBoundViolations:0,roughConvergence:0,roughCenterWorst:null,roughUnpWorst:0};
for(let i=0;i<6000;i++){
 let l=dir(.001+.999*rand(),2*Math.PI*rand()),sun=dir(rand(),2*Math.PI*rand()),eta=1.3+.3*rand(),f=rand(),g=gateMirror(N,l,sun,eta,f),a=exact(N,l,sun,eta,f),q=robustQ(N,l,sun,eta,f),r=reference(N,l,sun,eta,f);
 S.mirrorCases++;S.maxExactError=Math.max(S.maxExactError,Math.abs(a-r));S.maxQError=Math.max(S.maxQError,Math.abs(q-r));S.unpMeanError+=Math.abs(g.F-r);S.unpMaxError=Math.max(S.unpMaxError,Math.abs(g.F-r));
 if(q< -1e-12||q>1+1e-12)S.mirrorPassivityViolations++;
 if(g.skip){S.mirrorSkip++;S.skipWorst=Math.max(S.skipWorst,Math.abs(g.F-r));if(Math.abs(g.F-r)>EPS+1e-12||Math.abs(g.F-r)>g.b+1e-12)S.mirrorBoundViolations++}else S.mirrorFull++;
}
S.unpMeanError/=S.mirrorCases;
for(let i=0;i<320;i++){
 let v=dir(.1+.9*rand(),2*Math.PI*rand()),sun=dir(rand(),2*Math.PI*rand()),beta=.002+.25*rand(),eta=1.3+.3*rand(),f=rand();
 let g=gateCone(v,sun,beta,eta,f);S.roughCases++;if(g.kind==='domain'){S.roughDomain++;continue}
 let r=cone(v,sun,beta,eta,f,16,64),q=cone(v,sun,beta,eta,f,32,128),centerL=reflected(v,N),centerPol=robustQ(N,centerL,sun,eta,f),[a,b]=power(v[2],eta),centerUnp=(a+b)/2,centerEstimate=q.unp+centerPol-centerUnp;
 S.roughRefMax=Math.max(S.roughRefMax,Math.abs(q.pol-q.reference));S.roughConvergence=Math.max(S.roughConvergence,Math.abs(q.reference-r.reference));S.roughUnpWorst=Math.max(S.roughUnpWorst,Math.abs(q.unp-q.reference));
 let e=Math.abs(centerEstimate-q.reference);if(!S.roughCenterWorst||e>S.roughCenterWorst.error)S.roughCenterWorst={v,sun,beta,eta,f,reference:q.reference,unpolarized:q.unp,centerCorrection:centerEstimate,error:e};
 if(g.kind==='skip'){S.roughSkip++;let e=Math.abs(q.unp-q.reference);S.roughSkipWorst=Math.max(S.roughSkipWorst,e);if(e>g.B+1e-12||e>EPS+1e-12)S.roughBoundViolations++}else S.roughFull++;
}
let eta=1.333,c=1/Math.sqrt(1+eta*eta),l=dir(c,0),sunDark=[0,1,0],sunBright=[-c,0,Math.sqrt(1-c*c)],[Rs,Rp]=power(c,eta);
let d=exact(N,l,sunDark,eta,1),b=exact(N,l,sunBright,eta,1);
S.brewsterControl={waterEta:eta,incidenceCos:c,unpolarized:(Rs+Rp)/2,dark:d,bright:b,partiallyPolarizedDark:exact(N,l,sunDark,eta,.75),partiallyPolarizedBright:exact(N,l,sunBright,eta,.75)};
// FP32 arithmetic emulation on mirror input (not actual shader/device).
function f32mirror(n,l,s,eta,f){
 const F=Math.fround,nmul=(a,b)=>F(a*b),nadd=(a,b)=>F(a+b),nsub=(a,b)=>F(a-b),ndiv=(a,b)=>F(a/b);
 function fd(a,b){return nadd(nadd(nmul(a[0],b[0]),nmul(a[1],b[1])),nmul(a[2],b[2]))}
 let c=clamp(fd(n,l)),u=clamp(fd(s,l)),e=F(eta),ff=F(f),den=nsub(1,nmul(c,c)),ct=F(Math.sqrt(Math.max(0,nsub(1,ndiv(den,nmul(e,e))))));
 let rs=ndiv(nsub(c,nmul(e,ct)),nadd(c,nmul(e,ct))),rp=ndiv(nsub(nmul(e,c),ct),nadd(nmul(e,c),ct)),Rs=nmul(rs,rs),Rp=nmul(rp,rp),avg=nmul(.5,nadd(Rs,Rp)),delta=nmul(.5,nsub(Rs,Rp)),one_u=nsub(1,nmul(u,u)),one_plus=nadd(1,nmul(u,u));
 let bound=nmul(nmul(ff,Math.abs(delta)),ndiv(one_u,one_plus));if(bound<=EPS-2e-6)return {value:avg,skip:true};
 if(den<1e-6)return null;let a=nsub(fd(s,n),nmul(u,c)),q=nmul(ff,ndiv(nsub(ndiv(nmul(2,nmul(a,a)),den),one_u),one_plus));q=Math.max(-ff,Math.min(ff,q));return {value:nadd(avg,nmul(delta,q)),skip:false};
}
S.fp32={cases:0,skip:0,refused:0,maxFullAbs:0,maxSkipAbs:0,skipViolations:0};
for(let i=0;i<12000;i++){
 let l=dir(i%2===0?.0001+.9999*rand():1-10**(-1-12*rand()),2*Math.PI*rand()),s=dir(rand(),2*Math.PI*rand()),eta=1.3+.3*rand(),f=rand(),a=f32mirror(N,l,s,eta,f),r=reference(N,l,s,eta,f);
 S.fp32.cases++;if(!a){S.fp32.refused++;continue}let e=Math.abs(a.value-r);if(a.skip){S.fp32.skip++;S.fp32.maxSkipAbs=Math.max(S.fp32.maxSkipAbs,e);if(e>EPS+1e-8)S.fp32.skipViolations++}else S.fp32.maxFullAbs=Math.max(S.fp32.maxFullAbs,e);
}
console.log(JSON.stringify(S,null,2));