// Independent deterministic CPU wind field model, not GPU or fluid solver.
const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,c)=>a.map(x=>x*c),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.hypot(...a),unit=a=>mul(a,1/norm(a)),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],det=(a,b,c)=>dot(a,cross(b,c)),frac=x=>x-Math.floor(x),F=Math.fround;
function rng(seed){let s=seed>>>0;return()=>{s^=s<<13;s^=s>>>17;s^=s<<5;return(s>>>0)/4294967296;};}
const C=[[.143081,.001724,.280166,.262771],[.645401,-.047791,-.146698,.595016],[-.499665,-.095734,.425674,-.207367],[-.013596,-.848588,.423736,.17044]];
let gradCache=new Map();
function grad(p){let k=p.join(","),g=gradCache.get(k);if(!g){let a=C.map(r=>frac(dot(p,r)));g=a.map((v,i)=>frac(v*a[(i+1)%4]*2365.952041)*2-1);gradCache.set(k,g);}return g;}
function noise(coord,slope=true){
 let d=dot(coord,[-.1666667,-.1666667,-.1666667,-.5]),c=[coord[0]+d,coord[1]+d,coord[2]+d,.5*coord.reduce((s,x)=>s+x,0)],b=c.map(Math.floor),x=sub(c,b),w=x.map(t=>t*t*t*(10+t*(-15+6*t))),dw=x.map(t=>30*t*t*(t-1)*(t-1)),v=0,g=[0,0,0,0];
 for(let mask=0;mask<16;mask++){let h=[0,1,2,3].map(i=>(mask>>i)&1),G=grad(add(b,h)),p=dot(sub(x,h),G),ww=h.map((a,i)=>a?w[i]:1-w[i]),W=ww.reduce((a,b)=>a*b,1);v+=W*p;if(slope)for(let i=0;i<4;i++){let Q=dw[i]*(h[i]?1:-1);for(let j=0;j<4;j++)if(j!==i)Q*=ww[j];g[i]+=W*G[i]+Q*p;}}
 let u=dot(g,[-.1666667,-.1666667,-.1666667,.5]);return{v,g:g.slice(0,3).map(x=>x+u)};
}
const OFFSET=1.7320508*2048.333333,U=[2,0,.4],aU=[1.5,0,.3],SCALE=.16;
function nativeCoord(p,t,s){let x=sub(p,mul(aU,t));return[x[0]*s,x[1]*s,x[2]*s,.075*t];}
function rawNative(p,t,s=SCALE){let q=nativeCoord(p,t,s),A=noise(q).g,B=noise(add(q,[0,0,0,OFFSET])).g,D=noise(add(q,[0,0,0,-OFFSET])).g;return [D[1]-B[2],A[2]-D[0],B[0]-A[1]];}
function nativeStrong(p,t,s=SCALE,c=.7){let q=nativeCoord(p,t,s),h=.001+c,three=v=>[0,OFFSET,-OFFSET].map(o=>noise(add(v,[0,0,0,o]),false).v),ds=[];
 for(let i=0;i<3;i++){let d=[0,0,0,0];d[i]=h;ds.push(sub(three(add(q,d)),three(sub(q,d))));}return unit([ds[1][2]-ds[2][1],ds[2][0]-ds[0][2],ds[0][1]-ds[1][0]]);}
function cyc(v,j){return v.map((_,i)=>v[(i+j)%3]);}
const BASES=[[[1,2,3],[2,3,4],[1,3,4]],[[2,4,5],[3,5,6],[2,5,7]],[[5,7,9],[4,8,11],[6,9,10]]],E=[.55,.35,.10],L=48,TAU=2*Math.PI;
function spectral(groups,D=[1,1,1],randomPol=false,periods=[L,L,L],config={}){
 let R=rng(0xd04248),M=[],scale=Math.sqrt(3/dot(D,D));
 for(let band=0;band<3;band++)for(let s=0;s<groups;s++){
 let n=(config.bases||BASES)[band][s],a=[n[1],-n[0],0];
 for(let j=0;j<3;j++)for(let sign of [-1,1]){
 let N=cyc(n,j),A=cyc(a,j);let flip=A.findIndex(x=>x!==0);N[flip]*=sign;A[flip]*=sign;
 if(randomPol){let v=Array.from({length:3},()=>1+Math.floor(R()*4));A=cross(N,v);if(norm(A)===0)A=cross(N,[0,0,1]);}
 let amp=Math.sqrt(2*(config.energy||E)[band]/(6*groups))/norm(A)*scale,period=periods[band],k=N.map((x,i)=>x*TAU/period/D[i]),v=A.map((x,i)=>x*amp*D[i]),omega=-dot(k,aU)+(R()-.5)*.25*(band+1),phase=R()*TAU;
 if(dot(N,A)!==0)throw Error("integer orthogonality");M.push({N,A,D,amp,k,v,omega,phase,band,period});}}
 let seen=new Set();for(let m of M){let n=m.period+":"+m.N.map(x=>m.N.find(y=>y!==0)<0?-x:x).join(",");if(seen.has(n))throw Error("duplicate opposite frequency");seen.add(n);}
 let stats={speed:M.reduce((s,m)=>s+norm(m.v),0),gradient:M.reduce((s,m)=>s+norm(m.v)*norm(m.k),0),time:M.reduce((s,m)=>s+norm(m.v)*Math.abs(m.omega),0),potential:M.reduce((s,m)=>s+norm(m.v)/norm(m.k),0),cov:Array.from({length:3},(_,i)=>Array.from({length:3},(_,j)=>M.reduce((s,m)=>s+.5*m.v[i]*m.v[j],0))),maxOrtho:Math.max(...M.map(m=>Math.abs(dot(m.k,m.v))))};
 function evalField(p,t,packed=false,potential=false){let v=[0,0,0],A=[0,0,0];for(let m of M){let phase=dot(m.k,p)+m.omega*t+m.phase,cos=Math.cos(phase),sin=Math.sin(phase),amp=m.v;if(packed){let f=F(0);for(let i=0;i<3;i++)f=F(f+F(F(m.N[i])*F(F(p[i])/F(m.D[i]))));phase=F(F(f*F(TAU/m.period))+F(F(m.omega)*F(t))+F(m.phase));cos=F(Math.cos(phase));amp=m.A.map((x,i)=>F(F(F(x)*F(m.amp))*F(m.D[i])));}
 for(let i=0;i<3;i++)v[i]=packed?F(v[i]+F(amp[i]*cos)):v[i]+amp[i]*cos;
 if(potential){let c=mul(cross(m.k,m.v),-1/dot(m.k,m.k));A=add(A,mul(c,sin));}}
 return potential?{v,A}:v;}
 let covG=stats.cov.map((r,i)=>r[i]+r.reduce((s,x,j)=>s+(i===j?0:Math.abs(x)),0)),op=Math.sqrt(2*Math.max(...covG));stats.gramSpeedBound=Math.min(stats.speed,op*Math.sqrt(M.length));stats.gramGradientBound=Math.min(stats.gradient,op*Math.sqrt(M.reduce((s,m)=>s+dot(m.k,m.k),0)));stats.gramTimeBound=Math.min(stats.time,op*Math.sqrt(M.reduce((s,m)=>s+m.omega*m.omega,0)));return{M,stats,eval:evalField};
}
const balanced=spectral(1),mid=spectral(2),dense=spectral(3),random18=spectral(1,[1,1,1],true),anis=spectral(1,[1.5,.55,1]),prime=spectral(1,[1,1,1],false,[47,53,59]);
const R=rng(175351),cal=Array.from({length:320},()=>({p:Array.from({length:3},()=>R()*L),t:R()*5}));
function rms(fn){return Math.sqrt(cal.reduce((s,q)=>s+dot(fn(q.p,q.t),fn(q.p,q.t)),0)/cal.length);}
function correlation(fn,dr,dt=0,qs=cal){let a=0,b=0,c=0;for(let q of qs){let x=fn(q.p,q.t),y=fn(add(q.p,dr),q.t+dt);a+=dot(x,y);b+=dot(x,x);c+=dot(y,y);}return a/Math.sqrt(b*c);}
let target=([0,1,2].reduce((s,k)=>s+correlation((p,t)=>balanced.eval(p,t),[0,0,0].map((_,i)=>i===k?1:0)),0))/3;
let scales=[.06,.09,.12,.16,.22,.3,.4].map(s=>({s,c:[0,1,2].reduce((z,k)=>z+correlation((p,t)=>unit(rawNative(p,t,s)),[0,0,0].map((_,i)=>i===k?1:0)),0)/3}));scales.sort((a,b)=>Math.abs(a.c-target)-Math.abs(b.c-target));let ns=scales[0].s,rawRMS=rms((p,t)=>rawNative(p,t,ns)),raw=(p,t)=>mul(rawNative(p,t,ns),1/rawRMS),normed=(p,t)=>unit(rawNative(p,t,ns)),strong=(p,t)=>nativeStrong(p,t,ns);
let Q=Array.from({length:384},()=>({p:Array.from({length:3},()=>R()*L),t:R()*5}));
function jac(fn,p,t,h){return [0,1,2].map(i=>{let d=[0,0,0];d[i]=h;return mul(sub(fn(add(p,d),t),fn(sub(p,d),t)),1/(2*h));});}
function metrics(fn,qs=Q){let mean=[0,0,0],cov=Array.from({length:3},()=>[0,0,0]),speed=0,speedMax=0,gradMax=0,timeMax=0,div2=0,divMax=0,div2Fine=0,divMaxFine=0;for(let q of qs){let v=fn(q.p,q.t);mean=add(mean,v);for(let i=0;i<3;i++)for(let j=0;j<3;j++)cov[i][j]+=v[i]*v[j];speed+=dot(v,v);speedMax=Math.max(speedMax,norm(v));let J=jac(fn,q.p,q.t,.01),J2=jac(fn,q.p,q.t,.001),div=J.reduce((s,r,i)=>s+r[i],0),d2=J2.reduce((s,r,i)=>s+r[i],0);div2+=div*div;divMax=Math.max(divMax,Math.abs(div));div2Fine+=d2*d2;divMaxFine=Math.max(divMaxFine,Math.abs(d2));gradMax=Math.max(gradMax,Math.hypot(...J2.flat()));let a=mul(sub(fn(q.p,q.t+.001),fn(q.p,q.t-.001)),500);timeMax=Math.max(timeMax,norm(a));}
 return{mean:mul(mean,1/qs.length),cov:cov.map(r=>r.map(v=>v/qs.length)),rms:Math.sqrt(speed/qs.length),speedMax,gradMax,timeMax,divRms:Math.sqrt(div2/qs.length),divMax,divRmsFine:Math.sqrt(div2Fine/qs.length),divMaxFine,spatialCorr:[.25,1,3,8].map(d=>[0,1,2].map(k=>correlation(fn,[0,0,0].map((_,i)=>i===k?d:0),0,qs))),temporalCorr:[.016,.1,.5,2].map(t=>correlation(fn,[0,0,0],t,qs))};
}
// Fit nonnegative three balanced bands to a held-in correlation target, never use held-out Q.
let lags=[.5,1,2,4,8,12],fitTarget=lags.map(d=>[0,1,2].reduce((s,k)=>s+correlation(normed,[0,0,0].map((_,i)=>i===k?d:0),0,cal),0)/3);
let choices=[[[1,1,2],[1,2,2],[1,2,3],[1,2,4],[1,3,4],[2,3,5],[1,1,3],[2,2,3]],[[2,3,4],[2,4,5],[3,4,5],[2,3,6],[3,5,6],[2,5,7],[3,3,6],[4,5,6]],[[4,6,8],[5,7,9],[4,8,11],[6,9,10],[3,6,9],[4,7,10],[5,5,9],[4,5,8]]],pp=[47,53,59];
function curve(n,p){return lags.map(r=>n.reduce((s,k)=>s+Math.cos(TAU*k*r/p),0)/3);}
let Cfit=choices.map((a,i)=>a.map(n=>curve(n,pp[i]))),best={score:Infinity};
for(let i=0;i<choices[0].length;i++)for(let j=0;j<choices[1].length;j++)for(let k=0;k<choices[2].length;k++)for(let a=1;a<=18;a++)for(let b=1;b<=19-a;b++){let w=[a/20,b/20,(20-a-b)/20],p=lags.map((_,l)=>w[0]*Cfit[0][i][l]+w[1]*Cfit[1][j][l]+w[2]*Cfit[2][k][l]),score=p.reduce((s,x,l)=>s+(x-fitTarget[l])**2,0);if(score<best.score)best={score,w,ids:[i,j,k],p};}
let fitBands=best.ids.map((k,i)=>[choices[i][k]]); // equal integer components can duplicate cyclic modes; discard unsupported chosen sets in favor of distinct
// sign/cyclic construction needs unique unoriented frequencies; if duplicated, re-fit excluding repeated-coordinate tuples.
if(fitBands.some(b=>new Set(b[0]).size!==3)){best={score:Infinity};for(let i=0;i<choices[0].length;i++)for(let j=0;j<choices[1].length;j++)for(let k=0;k<choices[2].length;k++){if([choices[0][i],choices[1][j],choices[2][k]].some(n=>new Set(n).size!==3))continue;for(let a=1;a<=18;a++)for(let b=1;b<=19-a;b++){let w=[a/20,b/20,(20-a-b)/20],p=lags.map((_,l)=>w[0]*Cfit[0][i][l]+w[1]*Cfit[1][j][l]+w[2]*Cfit[2][k][l]),score=p.reduce((s,x,l)=>s+(x-fitTarget[l])**2,0);if(score<best.score)best={score,w,ids:[i,j,k],p};}}fitBands=best.ids.map((k,i)=>[choices[i][k]]);}
let fitted=spectral(1,[1,1,1],false,pp,{bases:fitBands,energy:best.w}),fitInfo={lags,target:fitTarget,bases:fitBands,periods:pp,...best};

let fields={nativeNormalized:normed,nativeRaw:raw,nativeStrong:strong,balanced18:(p,t)=>balanced.eval(p,t),balanced36:(p,t)=>mid.eval(p,t),balanced54:(p,t)=>dense.eval(p,t),random18:(p,t)=>random18.eval(p,t),anisotropic18:(p,t)=>anis.eval(p,t),packed18:(p,t)=>balanced.eval(p,t,true),prime18:(p,t)=>prime.eval(p,t),fitted18:(p,t)=>fitted.eval(p,t)};
let results={};for(let [n,f]of Object.entries(fields))results[n]=metrics(f,n==="nativeStrong"?Q.slice(0,96):Q);
function step(fn,x,t,h){let f=(p,q)=>add(U,fn(p,q)),a=f(x,t),b=f(add(x,mul(a,h/2)),t+h/2),c=f(add(x,mul(b,h/2)),t+h/2),d=f(add(x,mul(c,h)),t+h);return add(x,mul(add(add(a,mul(b,2)),add(mul(c,2),d)),h/6));}
function traj(fn,p,T,h){let x=p;for(let i=0;i<Math.round(T/h);i++)x=step(fn,x,i*h,h);return x;}
function volume(fn,centers,dt){let V=[],eps=1e-3;for(let p of centers){let b=traj(fn,p,1.5,dt),A=[0,1,2].map(i=>{let d=[0,0,0];d[i]=eps;return mul(sub(traj(fn,add(p,d),1.5,dt),b),1/eps);});V.push(det(...A));}return{min:Math.min(...V),max:Math.max(...V),mean:V.reduce((s,x)=>s+x,0)/V.length,maxAbsError:Math.max(...V.map(x=>Math.abs(x-1)))};}
let vol={};let centers=Q.slice(0,12).map(q=>q.p);for(let n of ["nativeNormalized","nativeRaw","balanced18","balanced54","anisotropic18","prime18","fitted18"]){vol[n]={coarse:volume(fields[n],centers,1/30),fine:volume(fields[n],centers,1/60)};}
function mask(p,t,correct){let y=p[1],z=Math.max(0,Math.min(1,y/3)),g=z*z*(3-2*z),dh=z>0&&z<1?6*z*(1-z)/3:0,r=balanced.eval(p,t,false,true),v=mul(r.v,g);if(correct)v=add(v,cross([0,dh,0],r.A));return v;}
let maskQ=Q.map(q=>({p:[q.p[0],.1+2.8*q.p[1]/L,q.p[2]],t:q.t})),masked={naive:metrics((p,t)=>mask(p,t,false),maskQ),curl:metrics((p,t)=>mask(p,t,true),maskQ),wallNormalMax:Math.max(...Q.map(q=>Math.abs(mask([q.p[0],0,q.p[2]],q.t,true)[1])))};
let packedMax=0,packedFar=0,packRecenter=0;for(let q of Q){let p=q.p,ideal=balanced.eval(p,q.t),v=balanced.eval(p,q.t,true);packedMax=Math.max(packedMax,norm(sub(v,ideal)));let far=add(p,[1e6,-1e6,1e6]),a=balanced.eval(far,q.t),b=balanced.eval(far,q.t,true);packedFar=Math.max(packedFar,norm(sub(a,b)));let rec=far.map(x=>((x%L)+L)%L);packRecenter=Math.max(packRecenter,norm(sub(a,balanced.eval(rec,q.t,true))));}
function evalRebased(S,p,t,O,t0){let v=[0,0,0];for(let m of S.M){let rel=sub(p,O),base=F(((dot(m.k,O)+m.omega*t0+m.phase)%TAU+TAU)%TAU),q=0;for(let i=0;i<3;i++)q=F(q+F(F(m.N[i])*F(F(rel[i])/F(m.D[i]))));let phase=F(F(q*F(TAU/m.period))+F(F(m.omega)*F(t-t0))+base),cos=F(Math.cos(phase));for(let i=0;i<3;i++)v[i]=F(v[i]+F(F(F(m.A[i])*F(m.amp))*F(F(m.D[i])*cos)));}return v;}
let repeat={},rebase={maxSingle:0,maxPrime:0,maxSeam:0,farPrime:0,maxFitted:0,fittedSeam:0};for(let Qr of Q){let p=Qr.p,t=Qr.t,q=add(p,[L,0,0]);for(let [n,S]of Object.entries({balanced,prime})){let d=norm(sub(S.eval(p,t),S.eval(q,t)));repeat[n]=Math.max(repeat[n]||0,d);}
 let far=add(p,[1e6,-1e6,1e6]),time=t+1e7,O=far.map(x=>Math.floor(x/16)*16),O2=add(O,[16,0,0]),t0=Math.floor(time/16)*16;
 let a=prime.eval(far,time),b=evalRebased(prime,far,time,O,t0),d=evalRebased(prime,far,time,O2,t0);
 rebase.maxPrime=Math.max(rebase.maxPrime,norm(sub(a,b)));rebase.maxSeam=Math.max(rebase.maxSeam,norm(sub(b,d)));rebase.farPrime=Math.max(rebase.farPrime,norm(sub(a,prime.eval(far,time,true))));rebase.maxSingle=Math.max(rebase.maxSingle,norm(sub(balanced.eval(far,time),evalRebased(balanced,far,time,O,t0))));let fa=fitted.eval(far,time),fb=evalRebased(fitted,far,time,O,t0),fc=evalRebased(fitted,far,time,O2,t0);rebase.maxFitted=Math.max(rebase.maxFitted,norm(sub(fa,fb)));rebase.fittedSeam=Math.max(rebase.fittedSeam,norm(sub(fb,fc)));}
function gridEnergy(S,res=32){let mean=[0,0,0],C=Array.from({length:3},()=>[0,0,0]),num=res**3;for(let z=0;z<res;z++)for(let y=0;y<res;y++)for(let x=0;x<res;x++){let p=[x,y,z].map((v,i)=>v*L*S.M[0].D[i]/res),u=S.eval(p,.73);mean=add(mean,u);for(let i=0;i<3;i++)for(let j=0;j<3;j++)C[i][j]+=u[i]*u[j];}mean=mul(mean,1/num);C=C.map(r=>r.map(v=>v/num));return{num,mean,cov:C,maxCovDelta:Math.max(...C.flatMap((r,i)=>r.map((v,j)=>Math.abs(v-S.stats.cov[i][j]))))};}
let grid={balanced18:gridEnergy(balanced),balanced36:gridEnergy(mid),balanced54:gridEnergy(dense),random18:gridEnergy(random18),anisotropic18:gridEnergy(anis)};
function solve3(A,b){let M=A.map((r,i)=>[...r,b[i]]);for(let i=0;i<3;i++){let p=i;for(let j=i+1;j<3;j++)if(Math.abs(M[j][i])>Math.abs(M[p][i]))p=j;if(Math.abs(M[p][i])<1e-12)return null;[M[i],M[p]]=[M[p],M[i]];let d=M[i][i];M[i]=M[i].map(x=>x/d);for(let j=0;j<3;j++)if(j!==i){let s=M[j][i];M[j]=M[j].map((x,k)=>x-s*M[i][k]);}}return M.map(r=>r[3]);}
let near=Q.map(q=>({...q,m:norm(raw(q.p,q.t))})).sort((a,b)=>a.m-b.m).slice(0,8),stagnation=null;
for(let q of near){let p=q.p;for(let s=0;s<32;s++){let v=raw(p,q.t);if(norm(v)<1e-8){let ep=.00001,a=add(p,[ep,0,0]),b=sub(p,[ep,0,0]);stagnation={p,t:q.t,raw:norm(v),rawSideDifference:norm(sub(raw(a,q.t),raw(b,q.t))),normalizedSideDifference:norm(sub(normed(a,q.t),normed(b,q.t)))};break;}let J=jac(raw,p,q.t,1e-4),d=solve3([0,1,2].map(i=>J.map(r=>r[i])),v);if(!d||norm(d)>10)break;let h=1,ok=false;while(h>1/1024){let n=sub(p,mul(d,h));if(norm(raw(n,q.t))<norm(v)){p=n;ok=true;break;}h*=.5;}if(!ok)break;}if(stagnation)break;}
let summary={fitInfo,grid,stagnation,repeat,rebase,targetCorrelationAt1m:target,scales,selectedNativeScale:ns,rawRMS,results,volume:vol,masked,packedMax,packedFar,packRecenter,sourceWork:{nativeAnalyticGradientCorners:48,nativeStrongScalarCorners:288,spectralDotCos18:18,spectralDotCos54:54},modeStats:{balanced18:balanced.stats,balanced36:mid.stats,balanced54:dense.stats,random18:random18.stats,anisotropic18:anis.stats,prime18:prime.stats,fitted18:fitted.stats},modes:{balanced18:balanced.M,balanced36:mid.M,balanced54:dense.M,random18:random18.M,anisotropic18:anis.M,prime18:prime.M,fitted18:fitted.M}};
if(typeof module!=="undefined"){console.log(JSON.stringify(summary,null,2));}else{store("windResults",summary);text({...summary,modes:undefined});}
