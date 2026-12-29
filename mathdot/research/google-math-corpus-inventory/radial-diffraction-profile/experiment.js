// Node 18+, rotationally symmetric scalar Fraunhofer pupil, normalized area.
const PI=Math.PI;let st=987;
const U=()=>((st=(Math.imul(st,1664525)+1013904223)>>>0)+.5)/4294967296;
function gl(n){let x=[],w=[];for(let i=0;i<n;i++){let z=Math.cos(PI*(i+.75)/(n+.5)),d=0;for(let k=0;k<30;k++){let p0=1,p1=z;for(let j=2;j<=n;j++){let a=((2*j-1)*z*p1-(j-1)*p0)/j;p0=p1;p1=a}d=n*(z*p1-p0)/(z*z-1);let q=z-p1/d;if(Math.abs(q-z)<2e-16){z=q;break}z=q;}x.push((z+1)/2);w.push(1/((1-z*z)*d*d));}return {x,w}}
function leg(t,n){let z=2*t-1,q=[1,z];for(let j=2;j<=n;j++)q.push(((2*j-1)*z*q[j-1]-(j-1)*q[j-2])/j);return q.slice(0,n+1)}
function extrema(a,b){let f=t=>a*(2*t-1)+b*(6*t*t-6*t+1),v=[f(0),f(1)];if(b!==0){let t=.5-a/(6*b);if(t>0&&t<1)v.push(f(t))}let hi=Math.max(...v),lo=Math.min(...v);return {piston:(hi+lo)/2,B:(hi-lo)/2}}
function phase(a,b,t,p){return a*(2*t-1)+b*(6*t*t-6*t+1)-p}
function fact(n){let a=1;for(let j=2;j<=n;j++)a*=j;return a}
function choose(B,tol){for(let p of [2,4,6,8]){let e=B**(p+1)/fact(p+1),bound=(2+e)*e;if(bound<=tol)return {p,e,bound}}return null}
function bessel(n,x){let t=(x/2)**n/fact(n),s=t,c=0;for(let k=1;k<300;k++){t*=-x*x/(4*k*(n+k));let y=t-c,u=s+y;c=(u-s)-y;s=u;if(k>x/2&&Math.abs(t)<1e-16*Math.max(1,Math.abs(s)))break;}return s}
function basis(j,x){if(x===0)return +(j===0);return (j%2?-1:1)*2*bessel(2*j+1,x)/x}
function poly(q,p){let re=1,im=0,a=1;for(let k=1;k<=p;k++){a*=q/k;if(k%4===0)re+=a;else if(k%4===1)im+=a;else if(k%4===2)re-=a;else im-=a;}return [re,im]}
function coeff(a,b,base,p){let degree=b===0?p:2*p,g=gl(2*p+2),re=Array(degree+1).fill(0),im=re.slice();for(let k=0;k<g.x.length;k++){let t=g.x[k],v=poly(phase(a,b,t,base),p),l=leg(t,degree);for(let j=0;j<l.length;j++){let w=g.w[k]*(2*j+1)*l[j];re[j]+=w*v[0];im[j]+=w*v[1];}}return {re,im}}
function profile(co,T){return T.map(v=>{let r=0,i=0;for(let j=0;j<co.re.length;j++){r+=co.re[j]*v[j];i+=co.im[j]*v[j]}return r*r+i*i})}
const radii=Array.from({length:121},(_,i)=>i/6);for(let i=0;i<40;i++)radii.push(20*U());radii.sort((a,b)=>a-b);
const T=radii.map(x=>Array.from({length:17},(_,j)=>basis(j,x)));
const ang=Array.from({length:128},(_,j)=>Math.cos(2*PI*(j+.5)/128));
function jIndependent(x){return ang.reduce((s,v)=>s+Math.cos(x*v),0)/ang.length}
function makeQ(n){let g=gl(n);return {g,J:radii.map(x=>g.x.map(t=>jIndependent(x*Math.sqrt(t))))}}
let Qs=Object.fromEntries([8,16,32,96].map(n=>[n,makeQ(n)]));
function direct(a,b,p,Q){let cs=Q.g.x.map((t,i)=>Math.cos(phase(a,b,t,p))*Q.g.w[i]),sn=Q.g.x.map((t,i)=>Math.sin(phase(a,b,t,p))*Q.g.w[i]);return Q.J.map(row=>{let r=0,ii=0;for(let j=0;j<row.length;j++){r+=row[j]*cs[j];ii+=row[j]*sn[j];}return r*r+ii*ii})}
function errors(a,b){let max=0,se=0,energyA=0,energyB=0;for(let i=0;i<a.length;i++){let x=a[i]-b[i];max=Math.max(max,Math.abs(x));se+=x*x;if(i>0){let dr=radii[i]-radii[i-1];energyA+=dr*(radii[i]*a[i]+radii[i-1]*a[i-1])/2;energyB+=dr*(radii[i]*b[i]+radii[i-1]*b[i-1])/2}}return {max,rmse:Math.sqrt(se/a.length),bandEnergy:Math.abs(energyA-energyB)/Math.max(1e-12,energyB)}}
function admit(model,a,b,xmax,tol){if(model!=='radial-quadratic-phase'||![a,b,xmax,tol].every(Number.isFinite)||xmax<0||xmax>20||tol<=0)return null;const ex=extrema(a,b),c=choose(ex.B,tol);return c?{...c,...ex}:null}
const out={points:radii.length,tolerance:.0005,groups:{},identityMax:0,invalidNonradial:0,invalidFrequency:0};for(let i=0;i<80;i++){if(!admit('elliptical/astigmatic',U(),U(),20,out.tolerance))out.invalidNonradial++;if(!admit('radial-quadratic-phase',.1,.1,20+U(),out.tolerance))out.invalidFrequency++;}
for(let j=0;j<=8;j++)for(let i=0;i<radii.length;i++){let ref=0,g=Qs[96].g;for(let k=0;k<g.x.length;k++)ref+=g.w[k]*leg(g.x[k],j)[j]*Qs[96].J[i][k];out.identityMax=Math.max(out.identityMax,Math.abs(T[i][j]-ref));}
for(let mode of ['mild','medium','strong','severe','pure_defocus','cancellation']){let stat={},orders={},violations=0,accepted=0,refused=0,ref32max=0,acceptedBandMax=0,maxCertifiedError=0,terms=0,lessThan8=0;for(let s=0;s<40;s++){st=(s+1)*41317+mode.length*73;let scale={mild:.12,medium:.8,strong:2,severe:8,pure_defocus:1.6,cancellation:1.4}[mode],a=(2*U()-1)*scale,b=(2*U()-1)*scale;if(mode==='pure_defocus')b=0;if(mode==='cancellation')b=-a;let ex=extrema(a,b),ch=admit('radial-quadratic-phase',a,b,20,out.tolerance),ref=direct(a,b,ex.piston,Qs[96]);let methods={airy:T.map(v=>v[0]*v[0]),q8:direct(a,b,ex.piston,Qs[8]),q16:direct(a,b,ex.piston,Qs[16]),q32:direct(a,b,ex.piston,Qs[32])};
ref32max=Math.max(ref32max,errors(methods.q32,ref).max);if(ch){let c=coeff(a,b,ex.piston,ch.p),v=profile(c,T),er=errors(v,ref);methods.taylor=v;terms+=c.re.length;if(c.re.length<8)lessThan8++;orders[ch.p]=(orders[ch.p]||0)+1;accepted++;maxCertifiedError=Math.max(maxCertifiedError,er.max);acceptedBandMax=Math.max(acceptedBandMax,er.bandEnergy);if(er.max>ch.bound+1e-9)violations++;}else refused++;for(let [m,v] of Object.entries(methods)){let e=errors(v,ref),r=stat[m]??={count:0,meanMax:0,worstMax:0,meanRMSE:0,bandMax:0};r.count++;r.meanMax+=e.max;r.worstMax=Math.max(r.worstMax,e.max);r.meanRMSE+=e.rmse;r.bandMax=Math.max(r.bandMax,e.bandEnergy);}}
out.groups[mode]={accepted,refused,orders,violations,meanBasisTerms:terms/Math.max(1,accepted),lessThan8,maxCertifiedError,acceptedBandMax,ref32max,stats:Object.fromEntries(Object.entries(stat).map(([m,v])=>[m,{...v,meanMax:v.meanMax/v.count,meanRMSE:v.meanRMSE/v.count}]))};}
console.log(JSON.stringify(out,null,2));