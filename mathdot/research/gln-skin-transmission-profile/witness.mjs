// Independent CPU polynomial/exponential profile checks; no GPU/native calls.
function profiles(){
const widths=[.0064,.0484,.187,.567,1.99,7.41],W=[[.233,.455,.649],[.1,.336,.344],[.118,.198,0],[.113,.007,.007],[.358,.004,0],[.078,0,0]],f=Math.fround,fa=(a,b)=>f(f(a)+f(b)),fm=(a,b)=>f(f(a)*f(b)),fd=(a,b)=>f(f(a)/f(b));let seed=51037;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32}
function half(x){if(x===0)return x;let s=Math.sign(x),a=Math.abs(x);if(a>65519)return s*Infinity;let e=Math.floor(Math.log2(a)),q=2**Math.max(-24,e-10),k=a/q,l=Math.floor(k),v=k-l>.5||k-l===.5&&(l&1)?l+1:l;return s*v*q}
function val(t,der=0){return [0,1,2].map(c=>W.reduce((s,w,i)=>s+w[c]*Math.exp(-t/widths[i])*(-1/widths[i])**der,0))}
function source32(t){let z=[0,0,0];for(let i=0;i<6;i++){let v=f(Math.exp(fd(-t,widths[i])));for(let c=0;c<3;c++)z[c]=fa(z[c],fm(v,W[i][c]))}return z}
function coeff(frac,p){let a=[],c=frac;for(let j=1;j<=p;j++){a.push(c);c*= (j-frac)/(j+1)}return {a,next:c}}
function uniformBound(m,p){let S=7.41*2**m,B=[0,0,0],pars=[];for(let i=0;i<6;i++){let x=S/widths[i],n=Math.floor(x),fr=x-n,{a,next}=coeff(fr,p[i]),q=(n-1)/(n+p[i]),b=fr===0?0:next*q**(n-1)*(1-q)**(p[i]+1);pars.push({n,fr,a,b});for(let c=0;c<3;c++)B[c]+=W[i][c]*b}return{S,B,pars}}
function countOps(par){let bits=Math.floor(Math.log2(Math.max(...par.map(x=>x.n)))),pop=x=>x.toString(2).replaceAll("0","").length,integer=bits+par.reduce((s,v)=>s+Math.max(0,pop(v.n)-1),0),poly=par.reduce((s,v)=>s+v.a.length,0);return {integer,poly,ladders:bits}}
function ladder(t,meta,F32=false,stable=false){let x=F32?fd(t,meta.S):t/meta.S,small=stable&&x<=1/64,exp=small?0:1,q,z;
if(small){ // complement of exp(-x), fifth-order alternating series
 let h=F32?fa(1,fm(x,fa(-.5,fm(x,fa(1/6,fm(x,fa(-1/24,fm(x,1/120)))))))):1+x*(-.5+x*(1/6+x*(-1/24+x/120)));z=F32?fm(x,h):x*h;q=F32?fa(1,-z):1-z;
}else{q=F32?f(Math.exp(-x)):Math.exp(-x);z=F32?fa(1,-q):1-q}
let bits=Math.floor(Math.log2(Math.max(...meta.pars.map(x=>x.n)))),powers=[small?z:q],op=(a,b)=>small?(F32?fa(fa(a,b),-fm(a,b)):a+b-a*b):(F32?fm(a,b):a*b);
for(let i=1;i<=bits;i++)powers.push(op(powers[i-1],powers[i-1]));
let out=[0,0,0];for(let i=0;i<6;i++){let p=meta.pars[i],a=p.n,b=small?0:1,j=0;while(a){if(a&1)b=op(b,powers[j]);a>>=1;j++}let n=small?(F32?fa(1,-b):1-b):b,g=0;for(let j=p.a.length-1;j>=0;j--)g=F32?fa(p.a[j],fm(z,g)):p.a[j]+z*g;let M=F32?fa(1,-fm(z,g)):1-z*g,v=F32?fm(n,M):n*M;
for(let c=0;c<3;c++)out[c]=F32?fa(out[c],fm(v,W[i][c])):out[c]+v*W[i][c]}
return {out,exp,small}}
function skip(t,tol,F32=false){let B=[0,0,0],exp=0,o=[0,0,0];for(let i=0;i<6;i++){let cut=-Math.log(tol/(6*Math.max(...W[i])))*widths[i];if(t>=cut){for(let c=0;c<3;c++)B[c]+=W[i][c]*Math.exp(-cut/widths[i]);continue}exp++;let z=F32?f(Math.exp(fd(-t,widths[i]))):Math.exp(-t/widths[i]);for(let c=0;c<3;c++)o[c]=F32?fa(o[c],fm(z,W[i][c])):o[c]+z*W[i][c]}return {out:o,exp,B}}
function polyInterval(a,b,p){let h=b-a,V=val(a),Y=val(b),D=val(a,1).map(v=>v*h),E=val(b,1).map(v=>v*h),coef;
if(p===3){coef=V.map((v,c)=>[v,D[c],3*(Y[c]-v)-2*D[c]-E[c],2*(v-Y[c])+D[c]+E[c]])}
else if(p===5){let A=val(a,2).map(x=>x*h*h/2),B=val(b,2).map(x=>x*h*h);coef=V.map((v,c)=>{let q=Y[c]-v-D[c]-A[c],r=E[c]-D[c]-2*A[c],s=B[c]-2*A[c];return[v,D[c],A[c],10*q-4*r+s/2,-15*q+7*r-s,6*q-3*r+s/2]})}
else coef=V.map((v,c)=>[v,Y[c]-v]);
let der=p===3?4:p===5?6:2,den=p===3?384:p===5?46080:8,B=val(a,der).map(v=>v*h**der/den);
return {a,b,p,coef,B}}
function table(p,sub,start=-10,end=5){let z=[];for(let i=0;i<sub;i++)z.push(polyInterval(2**start*i/sub,2**start*(i+1)/sub,p));for(let e=start;e<end;e++)for(let i=0;i<sub;i++)z.push(polyInterval(2**e*(1+i/sub),2**e*(1+(i+1)/sub),p));return{p,sub,start,end,z,bound:[0,1,2].map(c=>Math.max(...z.map(x=>x.B[c])))}}
function tableEval(T,t,F32=false){if(t>=2**T.end){let v=F32?f(Math.exp(fd(-t,widths[5]))):Math.exp(-t/widths[5]);return{out:W[5].map(w=>F32?fm(v,w):v*w),exp:1,tail:true}}
let e=t<2**T.start?T.start-1:Math.floor(Math.log2(t)),i=e<T.start?Math.min(T.sub-1,Math.floor(t/2**T.start*T.sub)):T.sub+(e-T.start)*T.sub+Math.min(T.sub-1,Math.floor((t/2**e-1)*T.sub)),P=T.z[i],x=F32?fd(fa(t,-P.a),P.b-P.a):(t-P.a)/(P.b-P.a),out=P.coef.map(a=>{let h=0;for(let i=a.length-1;i>=0;i--)h=F32?fa(a[i],fm(x,h)):a[i]+x*h;return Math.max(0,h)});return{out,exp:0,tail:false,B:P.B}}
let configs=[{id:"m0",m:0,p:[1,1,2,2,4,0]},{id:"m1",m:1,p:[1,1,1,1,2,0]},{id:"m2",m:2,p:[1,1,1,1,1,0]}].map(q=>({...q,...uniformBound(q.m,q.p)}));
let tables=[];for(let p of [1,3,5])for(let sub of [1,2,4,8,16,32,64]){let T=table(p,sub);tables.push({p,sub,maxBound:Math.max(...T.bound),n:T.z.length,bytes:T.z.length*(p+1)*3*4});}
let T3=table(3,tables.filter(x=>x.p===3&&x.maxBound<=1e-4)[0]?.sub??64),T5=table(5,tables.filter(x=>x.p===5&&x.maxBound<=1e-4)[0]?.sub??64),T1=table(1,tables.filter(x=>x.p===1&&x.maxBound<=1e-4)[0]?.sub??64);
let report={},waves={},methods=["native32","m0","m0Stable","m1","m1Stable","m2","m2Stable","skip","hermite3","hermite5","linearTable"];
for(let k of methods){report[k]={mae:0,max:0,rmse:0,negative:0,over:0,boundFail:0,exp:0,halfDifferent:0,halfMax:0,halfVsNative:0,small:0,maxLightError:0,maxAt:0};waves[k]=[]}
let N=240000;for(let j=0;j<N;j++){let t=f(j%4===0?2**(-30+38*rnd()):j%4===1?rnd()*32:j%4===2?rnd()*.05:rnd()*2),E=val(t),N32=source32(t),P={native32:{out:N32,exp:6}};
for(let q of configs){P[q.id]=ladder(t,q,true,false);P[q.id+"Stable"]=ladder(t,q,true,true);let I=ladder(t,q,false,false);for(let c=0;c<3;c++)report[q.id].boundFail+=I.out[c]<E[c]-1e-12||I.out[c]-E[c]>q.B[c]+1e-12;}
P.skip=skip(t,1e-4,true);P.hermite3=tableEval(T3,t,true);P.hermite5=tableEval(T5,t,true);P.linearTable=tableEval(T1,t,true);
for(let [k,T] of [["hermite3",T3],["hermite5",T5],["linearTable",T1]]){let p=tableEval(T,t,false);if(!p.tail)for(let c=0;c<3;c++)report[k].boundFail+=Math.abs(p.out[c]-E[c])>p.B[c]+1e-12;else for(let c=0;c<3;c++)report[k].boundFail+=Math.abs(p.out[c]-E[c])>1e-4;}
let light=2**(-3+10*rnd());for(let [k,A] of Object.entries(P)){let R=report[k],e=Math.max(...A.out.map((v,c)=>Math.abs(v-E[c])));R.mae+=e;R.rmse+=e*e;if(e>R.max){R.max=e;R.maxAt=t}R.negative+=A.out.some(x=>x<0);R.exp+=A.exp;R.small+=A.small??false;R.maxLightError=Math.max(R.maxLightError,e*light);R.halfDifferent+=A.out.some((x,c)=>half(x)!==half(E[c]));R.halfMax=Math.max(R.halfMax,...A.out.map((x,c)=>Math.abs(half(x)-half(E[c]))));R.halfVsNative+=A.out.some((x,c)=>half(x)!==half(N32[c]));waves[k].push(A.exp)}}
for(let k of methods){let R=report[k];R.mae/=N;R.rmse=Math.sqrt(R.rmse/N);R.avgExp=R.exp/N;let s=0;for(let i=0;i<N;i+=32)s+=Math.max(...waves[k].slice(i,i+32));R.waveExp=s/(N/32)}
return{configs:configs.map(q=>({id:q.id,m:q.m,p:q.p,B:q.B,S:q.S,ops:countOps(q.pars)})),tables,selected:{linear:[T1.sub,T1.bound],cubic:[T3.sub,T3.bound],quintic:[T5.sub,T5.bound]},report,N};}
function represented(){
const widths=[.0064,.0484,.187,.567,1.99,7.41],W=[[.233,.455,.649],[.1,.336,.344],[.118,.198,0],[.113,.007,.007],[.358,.004,0],[.078,0,0]],f=Math.fround,fa=(a,b)=>f(f(a)+f(b)),fm=(a,b)=>f(f(a)*f(b)),fd=(a,b)=>f(f(a)/f(b));let seed=51037;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32}
function half(x){if(x===0)return x;let s=Math.sign(x),a=Math.abs(x);if(a>65519)return s*Infinity;let e=Math.floor(Math.log2(a)),q=2**Math.max(-24,e-10),k=a/q,l=Math.floor(k),v=k-l>.5||k-l===.5&&(l&1)?l+1:l;return s*v*q}
function val(t,der=0){return [0,1,2].map(c=>W.reduce((s,w,i)=>s+w[c]*Math.exp(-t/widths[i])*(-1/widths[i])**der,0))}
function source32(t){let z=[0,0,0];for(let i=0;i<6;i++){let v=f(Math.exp(fd(-t,widths[i])));for(let c=0;c<3;c++)z[c]=fa(z[c],fm(v,W[i][c]))}return z}
function coeff(frac,p){let a=[],c=frac;for(let j=1;j<=p;j++){a.push(c);c*= (j-frac)/(j+1)}return {a,next:c}}
function uniformBound(m,p){let S=7.41*2**m,B=[0,0,0],pars=[];for(let i=0;i<6;i++){let x=S/widths[i],n=Math.floor(x),fr=x-n,{a,next}=coeff(fr,p[i]),q=(n-1)/(n+p[i]),b=fr===0?0:next*q**(n-1)*(1-q)**(p[i]+1);pars.push({n,fr,a,b});for(let c=0;c<3;c++)B[c]+=W[i][c]*b}return{S,B,pars}}
function countOps(par){let bits=Math.floor(Math.log2(Math.max(...par.map(x=>x.n)))),pop=x=>x.toString(2).replaceAll("0","").length,integer=bits+par.reduce((s,v)=>s+Math.max(0,pop(v.n)-1),0),poly=par.reduce((s,v)=>s+v.a.length,0);return {integer,poly,ladders:bits}}
function ladder(t,meta,F32=false,stable=false){let x=F32?fd(t,meta.S):t/meta.S,small=stable&&x<=1/64,exp=small?0:1,q,z;
if(small){ // complement of exp(-x), fifth-order alternating series
 let h=F32?fa(1,fm(x,fa(-.5,fm(x,fa(1/6,fm(x,fa(-1/24,fm(x,1/120)))))))):1+x*(-.5+x*(1/6+x*(-1/24+x/120)));z=F32?fm(x,h):x*h;q=F32?fa(1,-z):1-z;
}else{q=F32?f(Math.exp(-x)):Math.exp(-x);z=F32?fa(1,-q):1-q}
let bits=Math.floor(Math.log2(Math.max(...meta.pars.map(x=>x.n)))),powers=[small?z:q],op=(a,b)=>small?(F32?fa(fa(a,b),-fm(a,b)):a+b-a*b):(F32?fm(a,b):a*b);
for(let i=1;i<=bits;i++)powers.push(op(powers[i-1],powers[i-1]));
let out=[0,0,0];for(let i=0;i<6;i++){let p=meta.pars[i],a=p.n,b=small?0:1,j=0;while(a){if(a&1)b=op(b,powers[j]);a>>=1;j++}let n=small?(F32?fa(1,-b):1-b):b,g=0;for(let j=p.a.length-1;j>=0;j--)g=F32?fa(p.a[j],fm(z,g)):p.a[j]+z*g;let M=F32?fa(1,-fm(z,g)):1-z*g,v=F32?fm(n,M):n*M;
for(let c=0;c<3;c++)out[c]=F32?fa(out[c],fm(v,W[i][c])):out[c]+v*W[i][c]}
return {out,exp,small}}
function skip(t,tol,F32=false){let B=[0,0,0],exp=0,o=[0,0,0];for(let i=0;i<6;i++){let cut=-Math.log(tol/(6*Math.max(...W[i])))*widths[i];if(t>=cut){for(let c=0;c<3;c++)B[c]+=W[i][c]*Math.exp(-cut/widths[i]);continue}exp++;let z=F32?f(Math.exp(fd(-t,widths[i]))):Math.exp(-t/widths[i]);for(let c=0;c<3;c++)o[c]=F32?fa(o[c],fm(z,W[i][c])):o[c]+z*W[i][c]}return {out:o,exp,B}}
function polyInterval(a,b,p){let h=b-a,V=val(a),Y=val(b),D=val(a,1).map(v=>v*h),E=val(b,1).map(v=>v*h),coef;
if(p===3){coef=V.map((v,c)=>[v,D[c],3*(Y[c]-v)-2*D[c]-E[c],2*(v-Y[c])+D[c]+E[c]])}
else if(p===5){let A=val(a,2).map(x=>x*h*h/2),B=val(b,2).map(x=>x*h*h);coef=V.map((v,c)=>{let q=Y[c]-v-D[c]-A[c],r=E[c]-D[c]-2*A[c],s=B[c]-2*A[c];return[v,D[c],A[c],10*q-4*r+s/2,-15*q+7*r-s,6*q-3*r+s/2]})}
else coef=V.map((v,c)=>[v,Y[c]-v]);
let der=p===3?4:p===5?6:2,den=p===3?384:p===5?46080:8,B=val(a,der).map(v=>v*h**der/den);
return {a,b,p,coef,B}}
function table(p,sub,start=-10,end=5){let z=[];for(let i=0;i<sub;i++)z.push(polyInterval(2**start*i/sub,2**start*(i+1)/sub,p));for(let e=start;e<end;e++)for(let i=0;i<sub;i++)z.push(polyInterval(2**e*(1+i/sub),2**e*(1+(i+1)/sub),p));return{p,sub,start,end,z,bound:[0,1,2].map(c=>Math.max(...z.map(x=>x.B[c])))}}
function tableEval(T,t,F32=false){if(t>=2**T.end){let v=F32?f(Math.exp(fd(-t,widths[5]))):Math.exp(-t/widths[5]);return{out:W[5].map(w=>F32?fm(v,w):v*w),exp:1,tail:true}}
let e=t<2**T.start?T.start-1:Math.floor(Math.log2(t)),i=e<T.start?Math.min(T.sub-1,Math.floor(t/2**T.start*T.sub)):T.sub+(e-T.start)*T.sub+Math.min(T.sub-1,Math.floor((t/2**e-1)*T.sub)),P=T.z[i],x=F32?fd(fa(t,-P.a),P.b-P.a):(t-P.a)/(P.b-P.a),out=P.coef.map(a=>{let h=0;for(let i=a.length-1;i>=0;i--)h=F32?fa(a[i],fm(x,h)):a[i]+x*h;return Math.max(0,h)});return{out,exp:0,tail:false,B:P.B}}


function cutPrefix(tol){let z=[];for(let j=1;j<=5;j++){let lo=0,hi=128;for(let k=0;k<64;k++){let t=(lo+hi)/2,m=Math.max(...[0,1,2].map(c=>W.slice(0,j).reduce((s,w,i)=>s+w[c]*Math.exp(-t/widths[i]),0)));if(m<=tol)hi=t;else lo=t}z.push(hi*(1+1e-12))}return z}
const cuts=cutPrefix(2e-5),cutsLoose=cutPrefix(1e-4),meta=uniformBound(2,[1,1,1,1,1,0]),H=table(5,2,-10,3),L=table(1,32,-10,5);
function skipPrefix(t,cut,F32=true){let j=cut.filter(x=>t>=x).length,o=[0,0,0];for(let i=j;i<6;i++){let z=F32?f(Math.exp(fd(-t,widths[i]))):Math.exp(-t/widths[i]);for(let c=0;c<3;c++)o[c]=F32?fa(o[c],fm(z,W[i][c])):o[c]+z*W[i][c]}return{out:o,exp:6-j}}
function hybrid(t,F32=true){return t>=cuts[3]?skipPrefix(t,cuts,F32):tableEval(H,t,F32)}
function LUT(t,halfStorage=true,phase=8){if(t>=32)return{out:[.078*Math.exp(-t/7.41),0,0],exp:1};let e=t<2**L.start?L.start-1:Math.floor(Math.log2(t)),i=e<L.start?Math.min(L.sub-1,Math.floor(t/2**L.start*L.sub)):L.sub+(e-L.start)*L.sub+Math.min(L.sub-1,Math.floor((t/2**e-1)*L.sub)),P=L.z[i],x=(t-P.a)/(P.b-P.a);if(phase)x=Math.round(x*2**phase)/2**phase;let out=P.coef.map(a=>{let l=a[0],r=a[0]+a[1];if(halfStorage){l=half(l);r=half(r)}else{l=f(l);r=f(r)}return l+x*(r-l)});return{out,exp:0}}
function decodeHalf(i){let e=i>>10&31,m=i&1023;return e===0?m*2**-24:e===31?Infinity:(1+m/1024)*2**(e-15)}
let stat={},methods=["stable","hermite","prefixTight","prefixLoose","hybrid","lutHalf","lutFloat"];for(let k of methods)stat[k]={n:0,max:0,mae:0,exp:0,halfNativeDiff:0,halfMax:0,nonfinite:0};
function update(t){let E=val(t),N=source32(t),A={stable:ladder(t,meta,true,true),hermite:tableEval(H,t,true),prefixTight:skipPrefix(t,cuts),prefixLoose:skipPrefix(t,cutsLoose),hybrid:hybrid(t),lutHalf:LUT(t,true),lutFloat:LUT(t,false)};
for(let [k,v] of Object.entries(A)){let S=stat[k],e=Math.max(...v.out.map((x,c)=>Math.abs(x-E[c])));S.n++;S.max=Math.max(S.max,e);S.mae+=e;S.exp+=v.exp;S.halfNativeDiff+=v.out.some((x,c)=>half(x)!==half(N[c]));S.halfMax=Math.max(S.halfMax,...v.out.map((x,c)=>Math.abs(half(x)-half(N[c]))));S.nonfinite+=!v.out.every(Number.isFinite)}}
let dCount=0,overflow=0;
for(let i=0;i<0x7c00;i++){let d=decodeHalf(i),t=half(d*d);if(!Number.isFinite(t)){overflow++;continue}dCount++;update(t)}
let dStat=JSON.parse(JSON.stringify(stat));for(let S of Object.values(dStat)){S.mean=S.mae/S.n;S.avgExp=S.exp/S.n}
let dense=[];for(let n of [32,128])for(let sign of ["positive","mixed"]){let R={n,sign,cases:4000,stableRMS:0,hybridRMS:0,prefixRMS:0,maxStable:0,maxHybrid:0,maxPrefix:0,maxBoundRatio:0,maxToneDiff:0},tolB=meta.B;
for(let j=0;j<R.cases;j++){let E=[0,0,0],S=[0,0,0],H=[0,0,0],P=[0,0,0],bound=[0,0,0];for(let i=0;i<n;i++){let t=f(i%3===0?2**(-12+17*rnd()):i%3===1?8*rnd():.1*rnd()),L=2**(-2+6*rnd()),a=rnd(),b=rnd(),weight=[.7+0.6*rnd(),.7+0.6*rnd(),.7+0.6*rnd()].map(x=>x*L*a*b/Math.PI*(sign==="mixed"&&rnd()<.3?-1:1)),e=val(t),s=ladder(t,meta,true,true).out,h=hybrid(t).out,p=skipPrefix(t,cuts,true).out;for(let c=0;c<3;c++){E[c]+=e[c]*weight[c];S[c]+=s[c]*weight[c];H[c]+=h[c]*weight[c];P[c]+=p[c]*weight[c];bound[c]+=(tolB[c]+3e-6)*Math.abs(weight[c])}}
let es=Math.max(...S.map((x,c)=>Math.abs(x-E[c]))),eh=Math.max(...H.map((x,c)=>Math.abs(x-E[c]))),ep=Math.max(...P.map((x,c)=>Math.abs(x-E[c])));R.stableRMS+=es*es;R.hybridRMS+=eh*eh;R.prefixRMS+=ep*ep;R.maxStable=Math.max(R.maxStable,es);R.maxHybrid=Math.max(R.maxHybrid,eh);R.maxPrefix=Math.max(R.maxPrefix,ep);R.maxBoundRatio=Math.max(R.maxBoundRatio,...S.map((x,c)=>Math.abs(x-E[c])/Math.max(1e-30,bound[c])));let tone=x=>Math.max(0,x)/(1+Math.max(0,x));R.maxToneDiff=Math.max(R.maxToneDiff,...S.map((x,c)=>Math.abs(tone(x)-tone(E[c]))))}
for(let k of ["stableRMS","hybridRMS","prefixRMS"])R[k]=Math.sqrt(R[k]/R.cases);dense.push(R)}
return{dCount,overflow,cuts,cutsLoose,dStat,dense,hybridTable:{n:H.z.length,maxBound:Math.max(...H.bound),bytes:H.z.length*6*3*4},LUTpoints:L.z.length+1};}
function lookup(){
const widths=[.0064,.0484,.187,.567,1.99,7.41],W=[[.233,.455,.649],[.1,.336,.344],[.118,.198,0],[.113,.007,.007],[.358,.004,0],[.078,0,0]],f=Math.fround,fa=(a,b)=>f(f(a)+f(b)),fm=(a,b)=>f(f(a)*f(b)),fd=(a,b)=>f(f(a)/f(b));let seed=51037;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32}
function half(x){if(x===0)return x;let s=Math.sign(x),a=Math.abs(x);if(a>65519)return s*Infinity;let e=Math.floor(Math.log2(a)),q=2**Math.max(-24,e-10),k=a/q,l=Math.floor(k),v=k-l>.5||k-l===.5&&(l&1)?l+1:l;return s*v*q}
function val(t,der=0){return [0,1,2].map(c=>W.reduce((s,w,i)=>s+w[c]*Math.exp(-t/widths[i])*(-1/widths[i])**der,0))}
function source32(t){let z=[0,0,0];for(let i=0;i<6;i++){let v=f(Math.exp(fd(-t,widths[i])));for(let c=0;c<3;c++)z[c]=fa(z[c],fm(v,W[i][c]))}return z}
function coeff(frac,p){let a=[],c=frac;for(let j=1;j<=p;j++){a.push(c);c*= (j-frac)/(j+1)}return {a,next:c}}
function uniformBound(m,p){let S=7.41*2**m,B=[0,0,0],pars=[];for(let i=0;i<6;i++){let x=S/widths[i],n=Math.floor(x),fr=x-n,{a,next}=coeff(fr,p[i]),q=(n-1)/(n+p[i]),b=fr===0?0:next*q**(n-1)*(1-q)**(p[i]+1);pars.push({n,fr,a,b});for(let c=0;c<3;c++)B[c]+=W[i][c]*b}return{S,B,pars}}
function countOps(par){let bits=Math.floor(Math.log2(Math.max(...par.map(x=>x.n)))),pop=x=>x.toString(2).replaceAll("0","").length,integer=bits+par.reduce((s,v)=>s+Math.max(0,pop(v.n)-1),0),poly=par.reduce((s,v)=>s+v.a.length,0);return {integer,poly,ladders:bits}}
function ladder(t,meta,F32=false,stable=false){let x=F32?fd(t,meta.S):t/meta.S,small=stable&&x<=1/64,exp=small?0:1,q,z;
if(small){ // complement of exp(-x), fifth-order alternating series
 let h=F32?fa(1,fm(x,fa(-.5,fm(x,fa(1/6,fm(x,fa(-1/24,fm(x,1/120)))))))):1+x*(-.5+x*(1/6+x*(-1/24+x/120)));z=F32?fm(x,h):x*h;q=F32?fa(1,-z):1-z;
}else{q=F32?f(Math.exp(-x)):Math.exp(-x);z=F32?fa(1,-q):1-q}
let bits=Math.floor(Math.log2(Math.max(...meta.pars.map(x=>x.n)))),powers=[small?z:q],op=(a,b)=>small?(F32?fa(fa(a,b),-fm(a,b)):a+b-a*b):(F32?fm(a,b):a*b);
for(let i=1;i<=bits;i++)powers.push(op(powers[i-1],powers[i-1]));
let out=[0,0,0];for(let i=0;i<6;i++){let p=meta.pars[i],a=p.n,b=small?0:1,j=0;while(a){if(a&1)b=op(b,powers[j]);a>>=1;j++}let n=small?(F32?fa(1,-b):1-b):b,g=0;for(let j=p.a.length-1;j>=0;j--)g=F32?fa(p.a[j],fm(z,g)):p.a[j]+z*g;let M=F32?fa(1,-fm(z,g)):1-z*g,v=F32?fm(n,M):n*M;
for(let c=0;c<3;c++)out[c]=F32?fa(out[c],fm(v,W[i][c])):out[c]+v*W[i][c]}
return {out,exp,small}}
function skip(t,tol,F32=false){let B=[0,0,0],exp=0,o=[0,0,0];for(let i=0;i<6;i++){let cut=-Math.log(tol/(6*Math.max(...W[i])))*widths[i];if(t>=cut){for(let c=0;c<3;c++)B[c]+=W[i][c]*Math.exp(-cut/widths[i]);continue}exp++;let z=F32?f(Math.exp(fd(-t,widths[i]))):Math.exp(-t/widths[i]);for(let c=0;c<3;c++)o[c]=F32?fa(o[c],fm(z,W[i][c])):o[c]+z*W[i][c]}return {out:o,exp,B}}
function polyInterval(a,b,p){let h=b-a,V=val(a),Y=val(b),D=val(a,1).map(v=>v*h),E=val(b,1).map(v=>v*h),coef;
if(p===3){coef=V.map((v,c)=>[v,D[c],3*(Y[c]-v)-2*D[c]-E[c],2*(v-Y[c])+D[c]+E[c]])}
else if(p===5){let A=val(a,2).map(x=>x*h*h/2),B=val(b,2).map(x=>x*h*h);coef=V.map((v,c)=>{let q=Y[c]-v-D[c]-A[c],r=E[c]-D[c]-2*A[c],s=B[c]-2*A[c];return[v,D[c],A[c],10*q-4*r+s/2,-15*q+7*r-s,6*q-3*r+s/2]})}
else coef=V.map((v,c)=>[v,Y[c]-v]);
let der=p===3?4:p===5?6:2,den=p===3?384:p===5?46080:8,B=val(a,der).map(v=>v*h**der/den);
return {a,b,p,coef,B}}
function table(p,sub,start=-10,end=5){let z=[];for(let i=0;i<sub;i++)z.push(polyInterval(2**start*i/sub,2**start*(i+1)/sub,p));for(let e=start;e<end;e++)for(let i=0;i<sub;i++)z.push(polyInterval(2**e*(1+i/sub),2**e*(1+(i+1)/sub),p));return{p,sub,start,end,z,bound:[0,1,2].map(c=>Math.max(...z.map(x=>x.B[c])))}}
function tableEval(T,t,F32=false){if(t>=2**T.end){let v=F32?f(Math.exp(fd(-t,widths[5]))):Math.exp(-t/widths[5]);return{out:W[5].map(w=>F32?fm(v,w):v*w),exp:1,tail:true}}
let e=t<2**T.start?T.start-1:Math.floor(Math.log2(t)),i=e<T.start?Math.min(T.sub-1,Math.floor(t/2**T.start*T.sub)):T.sub+(e-T.start)*T.sub+Math.min(T.sub-1,Math.floor((t/2**e-1)*T.sub)),P=T.z[i],x=F32?fd(fa(t,-P.a),P.b-P.a):(t-P.a)/(P.b-P.a),out=P.coef.map(a=>{let h=0;for(let i=a.length-1;i>=0;i--)h=F32?fa(a[i],fm(x,h)):a[i]+x*h;return Math.max(0,h)});return{out,exp:0,tail:false,B:P.B}}


function makeLUT(sub){let T=table(1,sub,-10,5);return t=>{if(t>=32)return[.078*Math.exp(-t/7.41),0,0];let e=t<2**T.start?T.start-1:Math.floor(Math.log2(t)),i=e<T.start?Math.min(T.sub-1,Math.floor(t/2**T.start*T.sub)):T.sub+(e-T.start)*T.sub+Math.min(T.sub-1,Math.floor((t/2**e-1)*T.sub)),P=T.z[i],x=(t-P.a)/(P.b-P.a);return [P,x]}}
let lut=[32,64,128].map(s=>({s,f:makeLUT(s),N:(1+15)*s+1,half:{max:0,rmse:0},float:{max:0,rmse:0}}));let n=120000;
for(let j=0;j<n;j++){let t=f(j%4===0?2**(-30+38*rnd()):j%4===1?rnd()*32:j%4===2?rnd()*.05:rnd()*2),E=val(t);for(let K of lut){let arr=K.f(t);for(let name of ["half","float"]){let out;if(t>=32)out=arr;else{let [P,x]=arr;x=Math.round(x*256)/256;out=P.coef.map(a=>{let p=name==="half"?half(a[0]):f(a[0]),q=name==="half"?half(a[0]+a[1]):f(a[0]+a[1]);return p+x*(q-p)})}let e=Math.max(...out.map((x,c)=>Math.abs(x-E[c])));K[name].max=Math.max(K[name].max,e);K[name].rmse+=e*e}}}
for(let K of lut){delete K.f;for(let k of ["half","float"])K[k].rmse=Math.sqrt(K[k].rmse/n)}return {n,lut};}
function monotonic(){
const widths=[.0064,.0484,.187,.567,1.99,7.41],W=[[.233,.455,.649],[.1,.336,.344],[.118,.198,0],[.113,.007,.007],[.358,.004,0],[.078,0,0]],f=Math.fround,fa=(a,b)=>f(f(a)+f(b)),fm=(a,b)=>f(f(a)*f(b)),fd=(a,b)=>f(f(a)/f(b));let seed=51037;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32}
function half(x){if(x===0)return x;let s=Math.sign(x),a=Math.abs(x);if(a>65519)return s*Infinity;let e=Math.floor(Math.log2(a)),q=2**Math.max(-24,e-10),k=a/q,l=Math.floor(k),v=k-l>.5||k-l===.5&&(l&1)?l+1:l;return s*v*q}
function val(t,der=0){return [0,1,2].map(c=>W.reduce((s,w,i)=>s+w[c]*Math.exp(-t/widths[i])*(-1/widths[i])**der,0))}
function source32(t){let z=[0,0,0];for(let i=0;i<6;i++){let v=f(Math.exp(fd(-t,widths[i])));for(let c=0;c<3;c++)z[c]=fa(z[c],fm(v,W[i][c]))}return z}
function coeff(frac,p){let a=[],c=frac;for(let j=1;j<=p;j++){a.push(c);c*= (j-frac)/(j+1)}return {a,next:c}}
function uniformBound(m,p){let S=7.41*2**m,B=[0,0,0],pars=[];for(let i=0;i<6;i++){let x=S/widths[i],n=Math.floor(x),fr=x-n,{a,next}=coeff(fr,p[i]),q=(n-1)/(n+p[i]),b=fr===0?0:next*q**(n-1)*(1-q)**(p[i]+1);pars.push({n,fr,a,b});for(let c=0;c<3;c++)B[c]+=W[i][c]*b}return{S,B,pars}}
function countOps(par){let bits=Math.floor(Math.log2(Math.max(...par.map(x=>x.n)))),pop=x=>x.toString(2).replaceAll("0","").length,integer=bits+par.reduce((s,v)=>s+Math.max(0,pop(v.n)-1),0),poly=par.reduce((s,v)=>s+v.a.length,0);return {integer,poly,ladders:bits}}
function ladder(t,meta,F32=false,stable=false){let x=F32?fd(t,meta.S):t/meta.S,small=stable&&x<=1/64,exp=small?0:1,q,z;
if(small){ // complement of exp(-x), fifth-order alternating series
 let h=F32?fa(1,fm(x,fa(-.5,fm(x,fa(1/6,fm(x,fa(-1/24,fm(x,1/120)))))))):1+x*(-.5+x*(1/6+x*(-1/24+x/120)));z=F32?fm(x,h):x*h;q=F32?fa(1,-z):1-z;
}else{q=F32?f(Math.exp(-x)):Math.exp(-x);z=F32?fa(1,-q):1-q}
let bits=Math.floor(Math.log2(Math.max(...meta.pars.map(x=>x.n)))),powers=[small?z:q],op=(a,b)=>small?(F32?fa(fa(a,b),-fm(a,b)):a+b-a*b):(F32?fm(a,b):a*b);
for(let i=1;i<=bits;i++)powers.push(op(powers[i-1],powers[i-1]));
let out=[0,0,0];for(let i=0;i<6;i++){let p=meta.pars[i],a=p.n,b=small?0:1,j=0;while(a){if(a&1)b=op(b,powers[j]);a>>=1;j++}let n=small?(F32?fa(1,-b):1-b):b,g=0;for(let j=p.a.length-1;j>=0;j--)g=F32?fa(p.a[j],fm(z,g)):p.a[j]+z*g;let M=F32?fa(1,-fm(z,g)):1-z*g,v=F32?fm(n,M):n*M;
for(let c=0;c<3;c++)out[c]=F32?fa(out[c],fm(v,W[i][c])):out[c]+v*W[i][c]}
return {out,exp,small}}
function skip(t,tol,F32=false){let B=[0,0,0],exp=0,o=[0,0,0];for(let i=0;i<6;i++){let cut=-Math.log(tol/(6*Math.max(...W[i])))*widths[i];if(t>=cut){for(let c=0;c<3;c++)B[c]+=W[i][c]*Math.exp(-cut/widths[i]);continue}exp++;let z=F32?f(Math.exp(fd(-t,widths[i]))):Math.exp(-t/widths[i]);for(let c=0;c<3;c++)o[c]=F32?fa(o[c],fm(z,W[i][c])):o[c]+z*W[i][c]}return {out:o,exp,B}}
function polyInterval(a,b,p){let h=b-a,V=val(a),Y=val(b),D=val(a,1).map(v=>v*h),E=val(b,1).map(v=>v*h),coef;
if(p===3){coef=V.map((v,c)=>[v,D[c],3*(Y[c]-v)-2*D[c]-E[c],2*(v-Y[c])+D[c]+E[c]])}
else if(p===5){let A=val(a,2).map(x=>x*h*h/2),B=val(b,2).map(x=>x*h*h);coef=V.map((v,c)=>{let q=Y[c]-v-D[c]-A[c],r=E[c]-D[c]-2*A[c],s=B[c]-2*A[c];return[v,D[c],A[c],10*q-4*r+s/2,-15*q+7*r-s,6*q-3*r+s/2]})}
else coef=V.map((v,c)=>[v,Y[c]-v]);
let der=p===3?4:p===5?6:2,den=p===3?384:p===5?46080:8,B=val(a,der).map(v=>v*h**der/den);
return {a,b,p,coef,B}}
function table(p,sub,start=-10,end=5){let z=[];for(let i=0;i<sub;i++)z.push(polyInterval(2**start*i/sub,2**start*(i+1)/sub,p));for(let e=start;e<end;e++)for(let i=0;i<sub;i++)z.push(polyInterval(2**e*(1+i/sub),2**e*(1+(i+1)/sub),p));return{p,sub,start,end,z,bound:[0,1,2].map(c=>Math.max(...z.map(x=>x.B[c])))}}
function tableEval(T,t,F32=false){if(t>=2**T.end){let v=F32?f(Math.exp(fd(-t,widths[5]))):Math.exp(-t/widths[5]);return{out:W[5].map(w=>F32?fm(v,w):v*w),exp:1,tail:true}}
let e=t<2**T.start?T.start-1:Math.floor(Math.log2(t)),i=e<T.start?Math.min(T.sub-1,Math.floor(t/2**T.start*T.sub)):T.sub+(e-T.start)*T.sub+Math.min(T.sub-1,Math.floor((t/2**e-1)*T.sub)),P=T.z[i],x=F32?fd(fa(t,-P.a),P.b-P.a):(t-P.a)/(P.b-P.a),out=P.coef.map(a=>{let h=0;for(let i=a.length-1;i>=0;i--)h=F32?fa(a[i],fm(x,h)):a[i]+x*h;return Math.max(0,h)});return{out,exp:0,tail:false,B:P.B}}


function cutPrefix(tol){let z=[];for(let j=1;j<=5;j++){let lo=0,hi=128;for(let k=0;k<64;k++){let t=(lo+hi)/2,m=Math.max(...[0,1,2].map(c=>W.slice(0,j).reduce((s,w,i)=>s+w[c]*Math.exp(-t/widths[i]),0)));if(m<=tol)hi=t;else lo=t}z.push(hi*(1+1e-12))}return z}
const cuts=cutPrefix(2e-5),cutsLoose=cutPrefix(1e-4),meta=uniformBound(2,[1,1,1,1,1,0]),H=table(5,2,-10,3),L=table(1,32,-10,5);
function skipPrefix(t,cut,F32=true){let j=cut.filter(x=>t>=x).length,o=[0,0,0];for(let i=j;i<6;i++){let z=F32?f(Math.exp(fd(-t,widths[i]))):Math.exp(-t/widths[i]);for(let c=0;c<3;c++)o[c]=F32?fa(o[c],fm(z,W[i][c])):o[c]+z*W[i][c]}return{out:o,exp:6-j}}
function hybrid(t,F32=true){return t>=cuts[3]?skipPrefix(t,cuts,F32):tableEval(H,t,F32)}
function LUT(t,halfStorage=true,phase=8){if(t>=32)return{out:[.078*Math.exp(-t/7.41),0,0],exp:1};let e=t<2**L.start?L.start-1:Math.floor(Math.log2(t)),i=e<L.start?Math.min(L.sub-1,Math.floor(t/2**L.start*L.sub)):L.sub+(e-L.start)*L.sub+Math.min(L.sub-1,Math.floor((t/2**e-1)*L.sub)),P=L.z[i],x=(t-P.a)/(P.b-P.a);if(phase)x=Math.round(x*2**phase)/2**phase;let out=P.coef.map(a=>{let l=a[0],r=a[0]+a[1];if(halfStorage){l=half(l);r=half(r)}else{l=f(l);r=f(r)}return l+x*(r-l)});return{out,exp:0}}
function decodeHalf(i){let e=i>>10&31,m=i&1023;return e===0?m*2**-24:e===31?Infinity:(1+m/1024)*2**(e-15)}

let pts=[0];for(let i=0;i<=120000;i++)pts.push(f(2**(-30+38*i/120000)));for(let t of [...cuts,...cutsLoose,meta.S/64,...H.z.map(x=>x.b),32])for(let d of [-1e-6,-1e-7,0,1e-7,1e-6])pts.push(f(t*(1+d)));pts=[...new Set(pts)].sort((a,b)=>a-b);let R={},old={};for(let k of ["native","stable","prefix","hybrid","lutHalf","lutFloat"])R[k]={increases:0,maxRise:0,maxJump:0,negative:0};
for(let t of pts){let V={native:source32(t),stable:ladder(t,meta,true,true).out,prefix:skipPrefix(t,cuts).out,hybrid:hybrid(t).out,lutHalf:LUT(t,true).out,lutFloat:LUT(t,false).out};for(let [k,x] of Object.entries(V)){let r=R[k],y=old[k];if(y){for(let c=0;c<3;c++){let d=x[c]-y[c];r.increases+=d>1e-8;r.maxRise=Math.max(r.maxRise,d);r.maxJump=Math.max(r.maxJump,Math.abs(d));r.negative+=x[c]<0}}old[k]=x}}
let transitions=cuts.map(t=>({t,prefix:Math.max(...skipPrefix(t*(1-1e-7),cuts).out.map((x,c)=>Math.abs(x-skipPrefix(t*(1+1e-7),cuts).out[c]))),hybrid:Math.max(...hybrid(t*(1-1e-7)).out.map((x,c)=>Math.abs(x-hybrid(t*(1+1e-7)).out[c])))}));
return{n:pts.length,R,transitions};}
console.log(JSON.stringify({profiles:profiles(),represented:represented(),lookup:lookup(),monotonic:monotonic()},null,2));