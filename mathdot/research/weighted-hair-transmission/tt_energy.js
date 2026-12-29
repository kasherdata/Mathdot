// node tt_energy.js ; dimensionless first-pass (TT) power through smooth circular fibers.
// Uniform ray impact u in [0,1] (symmetry), z=abs(axial incident direction), eta=index ratio.
function geom(u,z,eta){
 const ci=Math.sqrt(Math.max(0,(1-z*z)*(1-u*u))),ct=Math.sqrt(1-(1-ci*ci)/(eta*eta));
 const rs=(ci-eta*ct)/(ci+eta*ct),rp=(eta*ci-ct)/(eta*ci+ct);
 // Unpolarized incoherent transmission, no depolarization: average squared s/p power transmission.
 return {L:ct/(1-z*z/(eta*eta)), w:((1-rs*rs)**2+(1-rp*rp)**2)/2};
}
function GL(n){
 let points=[];for(let i=0;i<n;i++){let x=Math.cos(Math.PI*(i+.75)/(n+.5));function pd(x){let a=1,b=x;for(let j=1;j<n;j++){let c=((2*j+1)*x*b-j*a)/(j+1);a=b;b=c}return [b,n*(x*b-a)/(x*x-1)]}
 for(let k=0;k<20;k++){let [p,d]=pd(x),y=x-p/d;if(Math.abs(y-x)<2e-16){x=y;break}x=y}
 let [,d]=pd(x);points.push([(x+1)*Math.PI/4,Math.PI/2/((1-x*x)*d*d)]);}
 return points;
}
const grids={};for(let n of [2,4,8,16,64,128])grids[n]=GL(n);
function integrand(theta,z,eta,tau){let {L,w}=geom(Math.sin(theta),z,eta);return Math.cos(theta)*w*Math.exp(-tau*L)}
function oracle(z,eta,tau,n=128){return grids[n].reduce((s,[theta,h])=>s+h*integrand(theta,z,eta,tau),0)}
// Independent composite Simpson reference on the transformed impact variable.
function simpson(z,eta,tau,n=4096){let s=0,h=Math.PI/2/n;for(let j=0;j<=n;j++)s+=(j===0||j===n?1:j%2?4:2)*integrand(j*h,z,eta,tau);return h*s/3}
function prepare(z,eta){
 if(!(eta>1&&eta<=2&&z>=0&&z<.9999))return null;
 const lo=geom(1,z,eta).L,hi=geom(0,z,eta).L,d=hi-lo;if(!(d>1e-8))return null;
 let m=[0,0,0,0];for(let [theta,h] of grids[64]){let {L,w}=geom(Math.sin(theta),z,eta),a=(L-lo)/d,b=h*Math.cos(theta)*w;for(let i=0;i<4;i++,b*=a)m[i]+=b}
 let W=m[0];m=m.map(x=>x/W);let mu=m[1],var0=m[2]-mu*mu;if(!(W>0&&var0>1e-10))return null;
 let a1=(m[3]-2*mu*m[2]+mu*mu*mu)/var0;
 let disc=Math.hypot(mu-a1,2*Math.sqrt(var0)),q0=(mu+a1-disc)/2,q1=(mu+a1+disc)/2,w0=(q1-mu)/(q1-q0);
 if(!(q0>=0&&q0<q1&&q1<=1&&w0>=0&&w0<=1))return null;
 return {lo,hi,d,W,mu,q0,q1,w0};
}
function eval2(p,tau,eps=.001){if(!p||!(tau>=0&&Number.isFinite(tau)))return null;let t=tau*p.d; // guard cost one multiply & comparison on a precomputed root
 // For two-node Gaussian quadrature, relative bound <= (t^4 * exp(t))/1536.
 // root at eps=0.001 approximated conservatively by .88, see test of threshold below.
 if(eps!==.001||t>.88)return null;
 const v=p.W*(p.w0*Math.exp(-tau*(p.lo+p.d*p.q0))+(1-p.w0)*Math.exp(-tau*(p.lo+p.d*p.q1)));
 return {v,b:t**4*Math.exp(t)/1536};
}
console.log('guard at .88:',.88**4*Math.exp(.88)/1536);
let seed=551217;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
let s={cases:0,accepted:0,rejected:0,refMax:0,maxError:0,meanError:0,meanOne:0,maxOne:0,meanGL2:0,maxGL2:0,meanGL4:0,maxGL4:0,maxGL8:0,maxGL16:0,violations:0,boundExcess:0,rejectedMaxUnguarded:0,counter:null,visibleRejectedMax:0,visibleCounter:null,realisticRejectedMax:0,realisticCounter:null,realisticCases:0,realisticAccepted:0};
function trial(z,eta,tau){let p=prepare(z,eta),q=eval2(p,tau),r=oracle(z,eta,tau),ref=simpson(z,eta,tau);s.cases++;if(eta>=1.45&&eta<=1.65){s.realisticCases++;if(q)s.realisticAccepted++}s.refMax=Math.max(s.refMax,Math.abs(r-ref)/ref);
 if(!q){s.rejected++;if(p){let t=tau*p.d,v=p.W*Math.exp(-tau*p.lo)*(p.w0*Math.exp(-t*p.q0)+(1-p.w0)*Math.exp(-t*p.q1)),err=Math.abs(v-r)/r;if(err>s.rejectedMaxUnguarded){s.rejectedMaxUnguarded=err;s.counter={z,eta,tau,reference:r,unguarded:v,error:err}}if(r>.0001&&err>s.visibleRejectedMax){s.visibleRejectedMax=err;s.visibleCounter={z,eta,tau,reference:r,unguarded:v,error:err}}if(eta>=1.45&&eta<=1.65&&err>s.realisticRejectedMax){s.realisticRejectedMax=err;s.realisticCounter={z,eta,tau,reference:r,unguarded:v,error:err}}}return}
 s.accepted++;let e=Math.abs(q.v-r)/r,e1=Math.abs(p.W*Math.exp(-tau*(p.lo+p.d*p.mu))-r)/r,e2=Math.abs(oracle(z,eta,tau,2)-r)/r,e4=Math.abs(oracle(z,eta,tau,4)-r)/r;
 s.maxError=Math.max(s.maxError,e);s.meanError+=e;s.maxOne=Math.max(s.maxOne,e1);s.meanOne+=e1;s.maxGL2=Math.max(s.maxGL2,e2);s.meanGL2+=e2;s.maxGL4=Math.max(s.maxGL4,e4);s.maxGL8=Math.max(s.maxGL8,Math.abs(oracle(z,eta,tau,8)-r)/r);s.maxGL16=Math.max(s.maxGL16,Math.abs(oracle(z,eta,tau,16)-r)/r);s.meanGL4+=e4;s.boundExcess=Math.max(s.boundExcess,e-q.b);if(e>.001000001||e>q.b+1e-9)s.violations++;
}
for(let i=0;i<560;i++)trial(rand()*.995,1.45+.2*rand(),.001*100000**rand());
for(let eta of [1.02,1.1,1.45,1.55,1.65,1.99])for(let z of [0,.75,.95,.995])for(let tau of [0,.3,1,3,10,30,70])trial(z,eta,tau);
for(let p of ['meanError','meanOne','meanGL2','meanGL4'])s[p]/=s.accepted;
console.log(JSON.stringify(s,null,2));