// node dipole_competing_survival.js
// Dimensionless x = (d-z)/z; a = kappa*z; survival S=exp(-a*x)/(1+x).
const S=(x,a)=>Math.exp(-a*x-Math.log1p(x));
function competing(a,u,v){if(!(a>=0&&u>0&&u<1&&v>0&&v<1))return NaN;let L=v/(1-v);return a===0?L:Math.min(-Math.log1p(-u)/a,L)}
function bisect(a,u){let e=-Math.log1p(-u);if(a===0)return u/(1-u);let lo=0,hi=Math.min(e/a,u/(1-u));for(let i=0;i<70;i++){let m=(lo+hi)/2;if(a*m+Math.log1p(m)<e)lo=m;else hi=m}return (lo+hi)/2}
function newton(a,u){let e=-Math.log1p(-u);if(a===0)return {x:u/(1-u),n:0};let x=e/(a+1),hi=Math.min(e/a,u/(1-u)),lo=0,n=0;for(;n<30;n++){let f=a*x+Math.log1p(x)-e;if(Math.abs(f)<=2e-15*Math.max(1,e))break;if(f<0)lo=x;else hi=x;let y=x-f/(a+1/(1+x));x=y>lo&&y<hi?y:(lo+hi)/2}return {x,n:n+1}}
function radius(x,z=1){return z*Math.sqrt(x)*Math.sqrt(2+x)}
function halton(n,b){let f=1,r=0;while(n){f/=b;r+=f*(n%b);n=Math.floor(n/b)}return r}
let state=991743;function rand(){state=(Math.imul(state,1664525)+1013904223)>>>0;return (state+.5)/4294967296}
const params=[0,.00001,.001,.01,.1,.5,1,5,20,100];
let stats={newtonCases:0,newtonMaxRel:0,newtonMeanIter:0,newtonMaxIter:0,newtonFailures:0,empirical:[],qmc:[],mixture:[],guard:[],counterexamples:[]};
for(let a of params)for(let i=0;i<1200;i++){let u=i%20===0?1-10**(-2-12*rand()):i%20===1?10**(-2-12*rand()):rand(),r=bisect(a,u),q=newton(a,u),err=Math.abs(q.x-r)/Math.max(1e-300,r);stats.newtonCases++;stats.newtonMeanIter+=q.n;stats.newtonMaxIter=Math.max(stats.newtonMaxIter,q.n);stats.newtonMaxRel=Math.max(stats.newtonMaxRel,err);if(err>1e-7)stats.newtonFailures++}
stats.newtonMeanIter/=stats.newtonCases;
let probs=[.01,.1,.5,.9,.99],N=120000;
for(let a of params){
 let qs=probs.map(p=>bisect(a,p)),counts=probs.map(()=>0),base=probs.map(()=>0),same=probs.map(()=>0);
 for(let i=0;i<N;i++){let u=rand(),v=rand(),x=competing(a,u,v),y=newton(a,rand()).x,z=competing(a,u,u);for(let j=0;j<qs.length;j++){if(x<=qs[j])counts[j]++;if(y<=qs[j])base[j]++;if(z<=qs[j])same[j]++}}
 let max=a=>Math.max(...a.map((c,i)=>Math.abs(c/N-probs[i])));stats.empirical.push({a,minKS5:max(counts),inverseKS5:max(base),correlatedKS5:max(same)});
}
// independent adaptive integral of density in t=log(1+x), rather than either inverse or competing samples.
function reference(a,z,fn,t0=0){
 function f(t){let x=Math.expm1(t),p=a*x+t;if(p>745)return 0;return Math.exp(-p)*(1+a*Math.exp(t))*fn(radius(x,z))}
 function sim(a,b){let m=(a+b)/2;return (b-a)*(f(a)+4*f(m)+f(b))/6}
 function rec(a,b,v,l,k){let m=(a+b)/2,x=sim(a,m),y=sim(m,b),d=x+y-v;if(k===0||Math.abs(d)<15*l)return x+y+d/15;return rec(a,m,x,l/2,k-1)+rec(m,b,y,l/2,k-1)}
 let sum=0;for(let i=t0;i<40;i+=1){let b=Math.min(40,i+1);sum+=rec(i,b,sim(i,b),2e-13,22)}return sum;
}
const functions=[r=>Math.exp(-r*r/2),r=>Math.exp(-((r-2)**2)/.08),r=>.5+.5*Math.cos(9*r)*Math.exp(-r/3)];
for(let a of [.001,.01,.1,.5,1,5,20])for(let f of functions){let r=reference(a,1,f),x=0,y=0,nn=4096;for(let i=1;i<=nn;i++){let u=halton(i,2),v=halton(i,3);x+=f(radius(competing(a,u,v)));y+=f(radius(newton(a,u).x))}stats.qmc.push({a,ref:r,minError:Math.abs(x/nn-r),inverseError:Math.abs(y/nn-r)})}
// Full dipole mixture with authored positive depths z_r,z_v, physical alpha' factor.
function mat(ma,ms,A){let mt=ma+ms,alpha=ms/mt,k=Math.sqrt(3*ma*mt),zr=1/mt,zv=zr+4*A/(3*mt),wr=.5*alpha*Math.exp(-k*zr),wv=.5*alpha*Math.exp(-k*zv);return {k,zr,zv,wr,wv,mass:wr+wv}}
function offTail(m,R){let s=z=>{let x=(R/z)**2/(Math.sqrt(1+(R/z)**2)+1);return S(x,m.k*z)};return m.wr*s(m.zr)+m.wv*s(m.zv)}
for(let i=0;i<40;i++){let ma=.002+.08*rand(),ms=.7+3*rand(),A=1+3*rand(),m=mat(ma,ms,A),R=1+19*rand();let tail=offTail(m,R),rr=reference(m.k*m.zr,m.zr,functions[0])*m.wr+reference(m.k*m.zv,m.zv,functions[0])*m.wv;
 const start=z=>Math.log(Math.hypot(1,R/z));let tailRef=reference(m.k*m.zr,m.zr,()=>1,start(m.zr))*m.wr+reference(m.k*m.zv,m.zv,()=>1,start(m.zv))*m.wv,omittedRef=reference(m.k*m.zr,m.zr,functions[0],start(m.zr))*m.wr+reference(m.k*m.zv,m.zv,functions[0],start(m.zv))*m.wv;
 let b=0,c=0,N=32768;
 for(let j=0;j<N;j++){let z=rand()<m.wr/m.mass?m.zr:m.zv,u=rand(),v=rand(),r=radius(competing(m.k*z,u,v),z);b+=functions[0](r);if(r<=R)c+=functions[0](r)}
 let est=b/N*m.mass,truncated=c/N*m.mass;stats.mixture.push({ma,ms,A,R,mass:m.mass,tail,tailFraction:tail/m.mass,ref:rr,estimate:est,absError:Math.abs(rr-est),sameSampleTruncation:est-truncated,omittedUpper:tail,tailRef,omittedRef,inside1mmFraction:1-offTail(m,1)/m.mass});}
for(let a of [.00001,.001,.01,.1,.5,1,5,20]){let z=1,x=bisect(a,.5),s=S(x,a),expOnly=Math.exp(-a*x),lomaxOnly=1/(1+x),same=Math.min(expOnly,lomaxOnly);stats.counterexamples.push({a,medianX:x,trueSurvival:s,expOnly,lomaxOnly,sameURandom: same})}
stats.qmcSummary={minMean:stats.qmc.reduce((s,x)=>s+x.minError,0)/stats.qmc.length,inverseMean:stats.qmc.reduce((s,x)=>s+x.inverseError,0)/stats.qmc.length,minWorst:Math.max(...stats.qmc.map(x=>x.minError)),inverseWorst:Math.max(...stats.qmc.map(x=>x.inverseError)),minWins:stats.qmc.filter(x=>x.minError<x.inverseError).length};
stats.mixSummary={maxAbsError:Math.max(...stats.mixture.map(x=>x.absError)),meanAbsError:stats.mixture.reduce((s,x)=>s+x.absError,0)/stats.mixture.length,tailGuardPasses:stats.mixture.filter(x=>x.tailFraction<=.001).length,tailGuardRefuses:stats.mixture.filter(x=>x.tailFraction>.001).length,maxTail:Math.max(...stats.mixture.map(x=>x.tailFraction)),massMax:Math.max(...stats.mixture.map(x=>x.mass)),maxTailRefError:Math.max(...stats.mixture.map(x=>Math.abs(x.tail-x.tailRef))),tailBoundViolations:stats.mixture.filter(x=>x.omittedRef>x.tail+1e-10).length,inside1mmRange:[Math.min(...stats.mixture.map(x=>x.inside1mmFraction)),Math.max(...stats.mixture.map(x=>x.inside1mmFraction))]};
console.log(JSON.stringify(stats,null,2));