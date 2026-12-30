// Independent CPU/explicit-rounded F32 research witness; no engine calls.
function trajectory(){
let seed=658731;const rnd=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32},v=(x=0,y=0,z=0)=>[x,y,z],add=(a,b)=>a.map((x,i)=>x+b[i]),mul=(a,s)=>a.map(x=>x*s),sub=(a,b)=>a.map((x,i)=>x-b[i]),norm=a=>Math.hypot(...a),unit=a=>mul(a,1/Math.max(1e-100,norm(a))),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
let seriesChecks={n:0,maxError:0,maxRatio:0,violations:0,fp32Max:0,fp32Wrong:0,maxFp32Allowance:0};
function Lseries(x,p=6){let s=1/(1+x),r=x*s,g=0;for(let n=p;n>=1;n--)g=1/(n*(n+1))+r*g;return 1-r*g}
function Lstable(x){return x===0?1:Math.log1p(x)/x}
const f=Math.fround, fm=(a,b)=>f(f(a)*f(b)),fa=(a,b)=>f(f(a)+f(b)),fd=(a,b)=>f(f(a)/f(b));
function LseriesF32(x,p=6){x=f(x);let s=fd(1,fa(1,x)),r=fm(x,s),g=0;for(let n=p;n>=1;n--)g=fa(fd(1,n*(n+1)),fm(r,g));return fa(1,-fm(r,g))}
for(let i=0;i<200000;i++){let x=i%3===0?rnd()/3:i%3===1?10**(-12+12*rnd())/3:1/3-rnd()*1e-6;if(x>1/3)continue;let s=1/(1+x),r=x*s,b=r**7/(56*(1-r)),ex=Lstable(x),er=Lseries(x)-ex,fr=LseriesF32(x)-Lstable(f(x));seriesChecks.n++;seriesChecks.maxError=Math.max(seriesChecks.maxError,Math.abs(er));if(b>1e-13)seriesChecks.maxRatio=Math.max(seriesChecks.maxRatio,er/b);seriesChecks.violations+=er< -3e-16||er>b+3e-16;seriesChecks.fp32Max=Math.max(seriesChecks.fp32Max,Math.abs(fr));seriesChecks.maxFp32Allowance=Math.max(seriesChecks.maxFp32Allowance,Math.abs(fr)-b);seriesChecks.fp32Wrong+=fr< -3e-7||fr>b+3e-7}
function drift(U,k,h,eps=0,poly=false){let w=norm(U);if(w<=eps||k===0||h===0)return {V:U,X:mul(U,h)};let x=k*w*h,s=1/(1+x),t=h,tail=0;if(w*s<eps){t=(w-eps)/w/(k*eps);t=Math.max(0,Math.min(h,t));x=k*w*t;s=eps/w;tail=(h-t)*eps/w}
let L=poly&&x<=1/3?Lseries(x):Lstable(x);return {V:mul(U,s),X:mul(U,t*L+tail)}}
function legacy(S,g,k,h,eps=.001){let Y=add(S.U,mul(g,h)),w=norm(Y),s=w>eps?Math.max(0,1-k*w*h):1,U=mul(Y,s);return{U,P:add(S.P,mul(U,h))}}
function prior(S,g,k,h,eps=0){let Y=add(S.U,mul(g,h)),D=drift(Y,k,h,eps);return{U:D.V,P:add(S.P,mul(D.V,h))}}
function exactLie(S,g,k,h,eps=0){let Y=add(S.U,mul(g,h)),D=drift(Y,k,h,eps);return{U:D.V,P:add(S.P,D.X)}}
function strang(S,g,k,h,eps=0,poly=false){let Y=add(S.U,mul(g,h/2)),D=drift(Y,k,h,eps,poly);return{U:add(D.V,mul(g,h/2)),P:add(S.P,D.X)}}
function acceleration(U,g,k){return sub(g,mul(U,k*norm(U)))}
function mid(S,g,k,h){let half=add(S.U,mul(acceleration(S.U,g,k),h/2));return{U:add(S.U,mul(acceleration(half,g,k),h)),P:add(S.P,mul(half,h))}}
function rk4(S,g,k,h){let u=S.U,k1=acceleration(u,g,k),u2=add(u,mul(k1,h/2)),k2=acceleration(u2,g,k),u3=add(u,mul(k2,h/2)),k3=acceleration(u3,g,k),u4=add(u,mul(k3,h)),k4=acceleration(u4,g,k);return{U:add(u,mul(add(add(k1,k4),mul(add(k2,k3),2)),h/6)),P:add(S.P,mul(add(add(u,u4),mul(add(u2,u3),2)),h/6))}}
function ref(S,g,k,T,n){for(let i=0;i<n;i++)S=rk4(S,g,k,T/n);return S}
function collinear(w,a,k,h){if(k===0)return {v:w+a*h,x:w*h+.5*a*h*h};if(a===0)return {v:w/(1+k*w*h),x:Math.log1p(k*w*h)/k};let th=Math.sqrt(a*k)*h,phi=th===0?1:Math.tanh(th)/th,v=(w+a*h*phi)/(1+k*w*h*phi),lc=th<.5?Math.log1p(2*Math.sinh(th/2)**2):th+Math.log1p(Math.exp(-2*th))-Math.log(2);return {v,x:(lc+Math.log1p(k*w*h*phi))/k}}
let controls={pure:0,cutoff:0,semigroupMax:0,collinear:0,collinearRefMax:0,convergenceMax:0,gravityZeroMax:0},rows=[];
for(let family of ["pureMild","pureStiff","parallel","opposing","crosswind","mixed","stiffCross","zeroDrag","tinyCutoff"]){for(let hz of [30,60,160]){let S={family,hz,n:0,methods:{}};for(let k1 of ["legacy","prior","lie","strang","strangPoly","twoLie","mid","rk4"])S.methods[k1]={p:0,u:0,regP:0,regU:0,bad:0,maxP:0};
for(let n=0;n<64;n++){let w=.2+15*rnd(),k=.03+.5*rnd(),g=v(),U=mul(unit(v(rnd()-.5,rnd()-.5,rnd()-.5)),w),eps=0,T=.8+rnd()*.4;
if(family==="pureStiff"){w=25+150*rnd();U=mul(unit(U),w);k=1+4*rnd()}
if(family==="parallel"){g=mul(unit(U),2+20*rnd())}
if(family==="opposing"){g=mul(unit(U),-(5+30*rnd()))}
if(family==="crosswind"){g=mul(unit(v(U[1],-U[0],0)),5+20*rnd())}
if(family==="mixed"){g=v(10*(rnd()-.5),-10*rnd(),10*(rnd()-.5))}
if(family==="stiffCross"){w=25+150*rnd();U=mul(unit(U),w);k=1+4*rnd();g=mul(unit(v(U[1],-U[0],0)),5+25*rnd())}
if(family==="zeroDrag"){k=0;g=v(10*(rnd()-.5),-10*rnd(),10*(rnd()-.5))}
if(family==="tinyCutoff"){eps=.001;k=.1+4*rnd();w=.0008+.0005*rnd();U=mul(unit(U),w);T=1+100*rnd()}
let I={U,P:v()},R;
if(norm(g)===0){let D=drift(U,k,T,eps);R={U:D.V,P:D.X};controls.pure++;if(eps)controls.cutoff++;let h=T*.372,A=drift(U,k,h,eps),B=drift(A.V,k,T-h,eps);controls.semigroupMax=Math.max(controls.semigroupMax,norm(sub(add(A.X,B.X),D.X)),norm(sub(B.V,D.V)))}
else if(family==="parallel"){let a=norm(g),C=collinear(norm(U),a,k,T),d=unit(U);R={U:mul(d,C.v),P:mul(d,C.x)};let fine=ref(I,g,k,T,4096);controls.collinear++;controls.collinearRefMax=Math.max(controls.collinearRefMax,norm(sub(R.U,fine.U)),norm(sub(R.P,fine.P)))}
else if(k===0){R={U:add(U,mul(g,T)),P:add(mul(U,T),mul(g,T*T/2))};}
else{let A=ref(I,g,k,T,4096),B=ref(I,g,k,T,8192);R=B;controls.convergenceMax=Math.max(controls.convergenceMax,norm(sub(A.U,B.U)),norm(sub(A.P,B.P)))}
let N=Math.ceil(T*hz),h=T/N,M={};for(let key of Object.keys(S.methods))M[key]=I;
for(let t=0;t<N;t++){let s=M;M={legacy:legacy(s.legacy,g,k,h,.001),prior:prior(s.prior,g,k,h,eps),lie:exactLie(s.lie,g,k,h,eps),strang:strang(s.strang,g,k,h,eps),strangPoly:strang(s.strangPoly,g,k,h,eps,true),twoLie:exactLie(exactLie(s.twoLie,g,k,h/2,eps),g,k,h/2,eps),mid:mid(s.mid,g,k,h),rk4:rk4(s.rk4,g,k,h)}}
let pe=norm(sub(M.legacy.P,R.P)),ue=norm(sub(M.legacy.U,R.U));S.n++;for(let [key,A] of Object.entries(M)){let B=S.methods[key],p=norm(sub(A.P,R.P)),u=norm(sub(A.U,R.U));if(!Number.isFinite(p)||!Number.isFinite(u)){B.bad++;continue}B.p+=p*p;B.u+=u*u;B.maxP=Math.max(B.maxP,p);B.regP+=p>pe+1e-9;B.regU+=u>ue+1e-9}
if(family==="zeroDrag")controls.gravityZeroMax=Math.max(controls.gravityZeroMax,norm(sub(M.strang.P,R.P)),norm(sub(M.strang.U,R.U)))
}
for(let B of Object.values(S.methods)){B.rmsP=Math.sqrt(B.p/Math.max(1,S.n-B.bad));B.rmsU=Math.sqrt(B.u/Math.max(1,S.n-B.bad))}rows.push(S)}}
return {seriesChecks,controls,rows};}
function arithmetic(){
let seed=658731;const rnd=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32},v=(x=0,y=0,z=0)=>[x,y,z],add=(a,b)=>a.map((x,i)=>x+b[i]),mul=(a,s)=>a.map(x=>x*s),sub=(a,b)=>a.map((x,i)=>x-b[i]),norm=a=>Math.hypot(...a),unit=a=>mul(a,1/Math.max(1e-100,norm(a))),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
let seriesChecks={n:0,maxError:0,maxRatio:0,violations:0,fp32Max:0,fp32Wrong:0,maxFp32Allowance:0};
function Lseries(x,p=6){let s=1/(1+x),r=x*s,g=0;for(let n=p;n>=1;n--)g=1/(n*(n+1))+r*g;return 1-r*g}
function Lstable(x){return x===0?1:Math.log1p(x)/x}
const f=Math.fround, fm=(a,b)=>f(f(a)*f(b)),fa=(a,b)=>f(f(a)+f(b)),fd=(a,b)=>f(f(a)/f(b));
function LseriesF32(x,p=6){x=f(x);let s=fd(1,fa(1,x)),r=fm(x,s),g=0;for(let n=p;n>=1;n--)g=fa(fd(1,n*(n+1)),fm(r,g));return fa(1,-fm(r,g))}
for(let i=0;i<200000;i++){let x=i%3===0?rnd()/3:i%3===1?10**(-12+12*rnd())/3:1/3-rnd()*1e-6;if(x>1/3)continue;let s=1/(1+x),r=x*s,b=r**7/(56*(1-r)),ex=Lstable(x),er=Lseries(x)-ex,fr=LseriesF32(x)-Lstable(f(x));seriesChecks.n++;seriesChecks.maxError=Math.max(seriesChecks.maxError,Math.abs(er));if(b>1e-13)seriesChecks.maxRatio=Math.max(seriesChecks.maxRatio,er/b);seriesChecks.violations+=er< -3e-16||er>b+3e-16;seriesChecks.fp32Max=Math.max(seriesChecks.fp32Max,Math.abs(fr));seriesChecks.maxFp32Allowance=Math.max(seriesChecks.maxFp32Allowance,Math.abs(fr)-b);seriesChecks.fp32Wrong+=fr< -3e-7||fr>b+3e-7}
function drift(U,k,h,eps=0,poly=false){let w=norm(U);if(w<=eps||k===0||h===0)return {V:U,X:mul(U,h)};let x=k*w*h,s=1/(1+x),t=h,tail=0;if(w*s<eps){t=(w-eps)/w/(k*eps);t=Math.max(0,Math.min(h,t));x=k*w*t;s=eps/w;tail=(h-t)*eps/w}
let L=poly&&x<=1/3?Lseries(x):Lstable(x);return {V:mul(U,s),X:mul(U,t*L+tail)}}
function legacy(S,g,k,h,eps=.001){let Y=add(S.U,mul(g,h)),w=norm(Y),s=w>eps?Math.max(0,1-k*w*h):1,U=mul(Y,s);return{U,P:add(S.P,mul(U,h))}}
function prior(S,g,k,h,eps=0){let Y=add(S.U,mul(g,h)),D=drift(Y,k,h,eps);return{U:D.V,P:add(S.P,mul(D.V,h))}}
function exactLie(S,g,k,h,eps=0){let Y=add(S.U,mul(g,h)),D=drift(Y,k,h,eps);return{U:D.V,P:add(S.P,D.X)}}
function strang(S,g,k,h,eps=0,poly=false){let Y=add(S.U,mul(g,h/2)),D=drift(Y,k,h,eps,poly);return{U:add(D.V,mul(g,h/2)),P:add(S.P,D.X)}}
function acceleration(U,g,k){return sub(g,mul(U,k*norm(U)))}
function mid(S,g,k,h){let half=add(S.U,mul(acceleration(S.U,g,k),h/2));return{U:add(S.U,mul(acceleration(half,g,k),h)),P:add(S.P,mul(half,h))}}
function rk4(S,g,k,h){let u=S.U,k1=acceleration(u,g,k),u2=add(u,mul(k1,h/2)),k2=acceleration(u2,g,k),u3=add(u,mul(k2,h/2)),k3=acceleration(u3,g,k),u4=add(u,mul(k3,h)),k4=acceleration(u4,g,k);return{U:add(u,mul(add(add(k1,k4),mul(add(k2,k3),2)),h/6)),P:add(S.P,mul(add(add(u,u4),mul(add(u2,u3),2)),h/6))}}
function ref(S,g,k,T,n){for(let i=0;i<n;i++)S=rk4(S,g,k,T/n);return S}
function collinear(w,a,k,h){if(k===0)return {v:w+a*h,x:w*h+.5*a*h*h};if(a===0)return {v:w/(1+k*w*h),x:Math.log1p(k*w*h)/k};let th=Math.sqrt(a*k)*h,phi=th===0?1:Math.tanh(th)/th,v=(w+a*h*phi)/(1+k*w*h*phi),lc=th<.5?Math.log1p(2*Math.sinh(th/2)**2):th+Math.log1p(Math.exp(-2*th))-Math.log(2);return {v,x:(lc+Math.log1p(k*w*h*phi))/k}}


let stats={cases:0,poly:0,log:0,cutoff:0,zero:0,maxVecRel:0,maxDispRel:0,maxExactDispRel:0,maxBoundExcess:0,maxNormBoundExcess:0,maxPhysicalRel:0,maxPureCheck:0,nonfinite:0,negative:0,refusal:0,maxAccumPolyBias:0,polyOver:0};
const nf=u=>f(Math.sqrt(fa(fa(fm(u[0],u[0]),fm(u[1],u[1])),fm(u[2],u[2]))));
function kernel(U,k,h,eps,poly=true){U=U.map(f);k=f(k);h=f(h);eps=f(eps);if(!U.every(x=>Number.isFinite(x)&&Math.abs(x)<=4096)||!Number.isFinite(k)||k<0||k>5||h<0||h>.25||!Number.isFinite(h))return null;let w=nf(U);if(w<=eps||k===0||h===0)return{V:U,X:U.map(x=>fm(x,h)),branch:"zero",bound:0};let x=fm(fm(k,h),w),s=fd(1,fa(1,x)),t=h,tail=0,cross=false;if(fm(w,s)<eps){cross=true;t=Math.max(0,Math.min(h,fd(fd(fa(w,-eps),w),fm(k,eps))));x=fm(fm(k,t),w);s=fd(eps,w);tail=fm(fa(h,-t),s)}let r=fm(x,fd(1,fa(1,x))),a=poly&&x<=f(1/3),L;
if(x===0)L=1;else if(a)L=LseriesF32(x);else L=fd(f(Math.log(fa(1,x))),x);
let hF=fa(fm(t,L),tail),bound=a? Math.pow(r,7)/(56*(1-r))*t:0;return {V:U.map(x=>fm(x,s)),X:U.map(x=>fm(x,hF)),branch:cross?"cutoff":a?"poly":"log",bound}}
function pureIndependent(U,k,h,eps){let w=norm(U);if(w<=eps||k===0||h===0)return{V:U,X:mul(U,h)};let end=1/(1/w+k*h),d=Math.log1p(k*w*h)/k;if(end<eps){let t=(1/eps-1/w)/k;end=eps;d=Math.log1p((w-eps)/eps)/k+eps*(h-t)}return{V:mul(U,end/w),X:mul(U,d/w)}}
for(let i=0;i<254096;i++){let eps=f(.001),w=i%5===0?eps*(1+(rnd()-.5)*.1):i%5===1?10**(-5+8*rnd()):.01+4000*rnd(),U=mul(unit(v(rnd()-.5,rnd()-.5,rnd()-.5)),w).map(f),k=f(i%9===0?0:10**(-6+6.69*rnd())),h=f(i%13===0?0:10**(-6+5.39*rnd()));if(k>5)k=5;if(h>.25)h=.25;
if(i>=250000){k=f(.1+4.9*rnd());h=f(.01+.24*rnd());let x=.001*k*h*(.1+.7*rnd());U=[f(eps*(1+x)),0,0]}
let r=kernel(U,k,h,eps),b=kernel(U,k,h,eps,false),D=drift(U,k,h,eps),P=pureIndependent(U,k,h,eps);
stats.cases++;if(!r||!b){stats.refusal++;continue}stats[r.branch]++;let en=norm(D.V),dn=norm(D.X),w0=norm(U);stats.maxPureCheck=Math.max(stats.maxPureCheck,norm(sub(D.V,P.V)),norm(sub(D.X,P.X)));let ve=norm(sub(r.V,D.V))/Math.max(1e-30,en),de=norm(sub(r.X,D.X))/Math.max(1e-30,dn),be=norm(sub(b.X,D.X))/Math.max(1e-30,dn);stats.maxVecRel=Math.max(stats.maxVecRel,ve);stats.maxDispRel=Math.max(stats.maxDispRel,de);stats.maxExactDispRel=Math.max(stats.maxExactDispRel,be);stats.maxBoundExcess=Math.max(stats.maxBoundExcess,norm(sub(r.X,D.X))-w0*r.bound);
stats.maxNormBoundExcess=Math.max(stats.maxNormBoundExcess,(norm(sub(r.X,D.X))-w0*r.bound)/Math.max(1e-30,w0*h));stats.nonfinite+=!r.X.concat(r.V).every(Number.isFinite);stats.negative+=dot(U,r.X)<0||dot(U,r.V)<0;stats.polyOver+=r.branch==="poly"&&dot(sub(r.X,D.X),U)<-1e-6*dn*w0;
}
// literal log(1+x)/x naive outside guard naturally okay; inside, x tiny yields zero.
let invalid=[[[NaN,0,0],1,.1],[[4097,0,0],1,.1],[[1,0,0],-1,.1],[[1,0,0],6,.1],[[1,0,0],1,.3],[[1,0,0],1,-.01]];stats.invalidRefused=invalid.filter(([u,k,h])=>!kernel(u,k,h,.001)).length;
return stats;}
console.log(JSON.stringify({trajectory:trajectory(),f32:arithmetic()},null,2));
