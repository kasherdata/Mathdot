// node grating_fejer_guard.js. Scalar finite grating, phase coordinate x, per-period mass 1.
const PI=Math.PI, EPS=.001;
function K(x,N){let t=x-Math.round(x),d=Math.sin(PI*t);return Math.abs(t)<1e-14?N:Math.sin(PI*N*t)**2/(N*d*d)}
function exactPrimitive(x,N){let k=Math.floor(x+.5),t=x-k,s=0,c=0;for(let j=1;j<N;j++){let v=(1-j/N)*Math.sin(2*PI*j*t)/(PI*j),y=v-c,z=s+y;c=(z-s)-y;s=z}return k+t+s}
function deltaPrimitive(x,N){let k=Math.floor(x+.5),t=x-k;if(t===0)return {v:k,e:0};let q=Math.abs(t);if(q>=.5-1e-15)return {v:k+.5*Math.sign(t),e:0};return {v:k+.5*Math.sign(t),e:Math.min(.5,1/(PI*N*Math.tan(PI*q)))}}
function correctionPrimitive(x,N){
 let k=Math.floor(x+.5),t=x-k;if(t===0)return {v:k,e:0};let q=Math.abs(t);
 if(q>=.5-1e-15)return {v:k+.5*Math.sign(t),e:0};
 // First oscillatory endpoint correction to averaged far-tail integral.
 let s=Math.sin(PI*q),g=1/(s*s),mean=1/(2*PI*N*Math.tan(PI*q)),osc=Math.sin(2*PI*N*q)*g/(4*PI*N*N),e=(g-1)/(4*PI*N*N);
 // Avoid unbounded inaccurate asymptotics near peak: fall back to delta enclosure if tighter.
 let d=deltaPrimitive(x,N);if(!(e<d.e))return d;
 let tail=mean+osc,primitive=k+Math.sign(t)*(.5-tail);
 // CDF lies in half-cell interval; projection cannot worsen absolute error.
 primitive=Math.max(k+(t<0?-.5:0),Math.min(k+(t>0?.5:0),primitive));
 return {v:primitive,e};
}
function intMass(a,b,N,method){let x=method(a,N),y=method(b,N);return {v:Math.max(0,y.v-x.v),e:x.e+y.e}}
function sinc(x){return Math.abs(x)<1e-12?1:Math.sin(x)/x}
function envelope(x,duty){return sinc(PI*duty*x)**2}
function weightedEstimate(a,b,N,duty,method){
 let out=0,err=0,L=PI*duty,M1=(1+2*Math.log(N))/(4*N),k0=Math.floor(a+.5),k1=Math.floor(b+.5);
 for(let k=k0;k<=k1;k++){let x=Math.max(a,k-.5),y=Math.min(b,k+.5);if(y<=x)continue;let m=intMass(x,y,N,method),up=m.v+m.e,mid=(x+y)/2,w0=envelope(k,duty),w1=envelope(mid,duty);
  let e0=w0*m.e+L*Math.min(M1,Math.max(Math.abs(x-k),Math.abs(y-k))*up),e1=w1*m.e+L*(y-x)/2*up;
  if(e0<e1){out+=w0*m.v;err+=e0}else{out+=w1*m.v;err+=e1}
 }return {v:out,e:err}
}
// Independent direct Gauss-Legendre quadrature split at all oscillation cell boundaries j/N.
const nodes=[-.9602898564975363,-.7966664774136267,-.525532409916329,-.1834346424956498,.1834346424956498,.525532409916329,.7966664774136267,.9602898564975363],weights=[.1012285362903763,.2223810344533745,.3137066458778873,.362683783378362,.362683783378362,.3137066458778873,.2223810344533745,.1012285362903763];
function quad(a,b,N,duty,sub=1){let s=0,j0=Math.floor(a*N*sub),j1=Math.floor(b*N*sub);for(let j=j0;j<=j1;j++){let x=Math.max(a,j/(N*sub)),y=Math.min(b,(j+1)/(N*sub));if(y<=x)continue;let m=(x+y)/2,h=(y-x)/2;for(let k=0;k<8;k++){let t=m+h*nodes[k];s+=h*weights[k]*K(t,N)*(duty===0?1:envelope(t,duty))}}return s}
function fact(n){let a=1;for(let i=2;i<=n;i++)a*=i;return a}
const gRules={1:[[0,2]],2:[[-1/Math.sqrt(3),1],[1/Math.sqrt(3),1]],3:[[-Math.sqrt(3/5),5/9],[0,8/9],[Math.sqrt(3/5),5/9]],4:[[-.8611363115940526,.3478548451374538],[-.3399810435848563,.6521451548625461],[.3399810435848563,.6521451548625461],[.8611363115940526,.3478548451374538]]};
function narrow(a,b,N,duty){let w=b-a,B=2*PI*(N-1+duty)*w;for(let n=1;n<=4;n++){let e=fact(n)**4/((2*n+1)*fact(2*n)**3)*N*B**(2*n);if(e<=EPS){let m=(a+b)/2,h=w/2,v=gRules[n].reduce((s,[t,j])=>s+j*.5*K(m+h*t,N)*(duty===0?1:envelope(m+h*t,duty)),0);return {v:v*w,e:e*w,n}}}return null}
let state=44297;function rand(){state=(Math.imul(state,1664525)+1013904223)>>>0;return(state+.5)/4294967296}
let S={cases:0,unweightedAccepted:0,deltaAccepted:0,weightedAccepted:0,weightedDeltaAccepted:0,unweightedMaxMeanErr:0,weightedMaxMeanErr:0,unweightedViolations:0,weightedViolations:0,referenceConvergence:0,fourierConvergence:0,unweightedRefused:0,weightedRefused:0,pointCounter:null,deltaCounter:null,unweightedMeanBound:0,weightedMeanBound:0,weightedGuardByN:{},largeNWeighted:0,hybridUnweighted:0,hybridWeighted:0,narrowExtraU:0,narrowExtraW:0,narrowOrdersW:{1:0,2:0,3:0,4:0},hybridMaxMeanErrU:0,hybridMaxMeanErrW:0,hybridViolations:0};
function trial(a,b,N,duty){
 let width=b-a,ref=exactPrimitive(b,N)-exactPrimitive(a,N),q=quad(a,b,N,0),rw=quad(a,b,N,duty),rw2=quad(a,b,N,duty,2);
 S.cases++;S.fourierConvergence=Math.max(S.fourierConvergence,Math.abs(ref-q)/Math.max(1,width));S.referenceConvergence=Math.max(S.referenceConvergence,Math.abs(rw-rw2)/Math.max(1,width));
 let v=intMass(a,b,N,correctionPrimitive),d=intMass(a,b,N,deltaPrimitive),w=weightedEstimate(a,b,N,duty,correctionPrimitive),wd=weightedEstimate(a,b,N,duty,deltaPrimitive);
 let nu=narrow(a,b,N,0),nw=narrow(a,b,N,duty),hu=v.e<=EPS*width?v:nu,hw=w.e<=EPS*width?w:nw;
 if(nu&&v.e>EPS*width)S.narrowExtraU++;if(nw&&w.e>EPS*width){S.narrowExtraW++;S.narrowOrdersW[nw.n]++}
 if(hu){S.hybridUnweighted++;let er=Math.abs(hu.v-ref);S.hybridMaxMeanErrU=Math.max(S.hybridMaxMeanErrU,er/width);if(er>hu.e+2e-11||er/width>EPS+2e-9)S.hybridViolations++}
 if(hw){S.hybridWeighted++;let er=Math.abs(hw.v-rw2);S.hybridMaxMeanErrW=Math.max(S.hybridMaxMeanErrW,er/width);if(er>hw.e+2e-11||er/width>EPS+2e-9)S.hybridViolations++}
 if(d.e<=EPS*width)S.deltaAccepted++;if(wd.e<=EPS*width)S.weightedDeltaAccepted++;
 if(v.e<=EPS*width){S.unweightedAccepted++;let er=Math.abs(v.v-ref);S.unweightedMaxMeanErr=Math.max(S.unweightedMaxMeanErr,er/width);S.unweightedMeanBound+=v.e/width;if(er>v.e+2e-11||er/width>EPS+2e-9)S.unweightedViolations++}else S.unweightedRefused++;
 if(w.e<=EPS*width){S.weightedAccepted++;S.weightedGuardByN[N]=(S.weightedGuardByN[N]||0)+1;let er=Math.abs(w.v-rw2);S.weightedMaxMeanErr=Math.max(S.weightedMaxMeanErr,er/width);S.weightedMeanBound+=w.e/width;if(er>w.e+2e-11||er/width>EPS+2e-9)S.weightedViolations++}else S.weightedRefused++;
 if(N>=2048)S.largeNWeighted++;
 let p=K((a+b)/2,N)*width,ep=Math.abs(p-ref)/width,ed=Math.abs(d.v-ref)/width;
 if(!S.pointCounter||ep>S.pointCounter.err)S.pointCounter={a,b,N,duty,reference:ref/width,point:p/width,err:ep};
 if(!S.deltaCounter||ed>S.deltaCounter.err)S.deltaCounter={a,b,N,duty,reference:ref/width,delta:d.v/width,err:ed};
}
for(let N of [8,32,128,512,2048,8192])for(let j=0;j<180;j++){let width=10**(-5+5.08*rand()),center=j%4===0?Math.floor(4*rand())-2+(rand()-.5)/N:4*rand()-2;trial(center-width/2,center+width/2,N,.05+.9*rand())}
for(let N of [128,2048,8192])for(let [a,b] of [[-.5,.5],[-.2,.2],[-.0001,.0001],[0,.01],[.3,.4],[-.02,.03]])trial(a,b,N,.2);
S.unweightedMeanBound/=S.unweightedAccepted;S.weightedMeanBound/=S.weightedAccepted;
console.log(JSON.stringify(S,null,2));