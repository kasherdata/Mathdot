// Original synthetic experiment: node spectral_rounding.mjs
const TAU=2*Math.PI;
let state=0x72a1bc34;
function rng(){state=(Math.imul(state,1664525)+1013904223)>>>0;return (state+.5)/4294967296;}
const sinc=x=>Math.abs(x)<1e-12?1:Math.sin(x)/x;
const widths=[0,1/96,1/32,1/12];
function weights(freq,phase,w,offset=0){return freq.map((k,j)=>sinc(Math.PI*k*w)*Math.cos(TAU*k*(phase+offset)+ph[j]));}
let ph=[];
function fixture(n,kind){let freq=Array.from({length:n},(_,j)=>kind===2?1+3*j:j+1);
ph=freq.map((k,j)=>kind===0?0:kind===1?TAU*rng():TAU*rng());let frac=freq.map((k,j)=>kind===0?.42+.16*rng():kind===2?.03+.94*rng():rng());
return {freq,frac,phase:ph.slice()};}
function grid(freq,ws,n,offset=0){let M=[];for(let w of ws)for(let i=0;i<n;i++)M.push(weights(freq,(i+offset)/n,w));return M;}
function residual(q,p,A){return A.map(row=>row.reduce((s,x,j)=>s+x*(q[j]-p[j]),0));}
function maxabs(v){let m=0;for(let x of v)m=Math.max(m,Math.abs(x));return m;}
function metric(q,p,A){return maxabs(residual(q,p,A));}
function improvement(q,p,A,passes=4){q=q.slice();let r=residual(q,p,A),calls=1;for(let it=0;it<passes;it++){let best=null;for(let j=0;j<q.length;j++){let sign=1-2*q[j],v=r.map((x,i)=>x+sign*A[i][j]);calls++;let e=maxabs(v);if(e<maxabs(r)-1e-12&&(!best||e<best.e))best={j,v,e};}if(!best)break;q[best.j]=1-q[best.j];r=best.v;}return {q,calls};}
function dyadic(p,A){let J=8,den=2**J,z=p.map(x=>Math.floor(x*den)/den),calls=0;for(let h=J;h>=1;--h){let d=2**(-h),active=z.map((x,j)=>Math.round(x/d)%2?j:-1).filter(j=>j>=0);let r=residual(z,p,A);calls++;for(let j of active){const p1=r.map((x,i)=>x+d*A[i][j]),p2=r.map((x,i)=>x-d*A[i][j]);calls+=2;if(maxabs(p1)<=maxabs(p2)){z[j]+=d;r=p1;}else{z[j]-=d;r=p2;}}}return {q:z,calls};}
function exact(p,A){let q=p.map(()=>0),r=residual(q,p,A),best=q.slice(),bestE=maxabs(r);for(let m=1;m<(1<<p.length);m++){let j=31-Math.clz32(m&-m),sgn=1-2*q[j];q[j]=1-q[j];for(let i=0;i<r.length;i++)r[i]+=sgn*A[i][j];const e=maxabs(r);if(e<bestE){bestE=e;best=q.slice();}}return {q:best,calls:2**p.length};}
function bound(q,p,freq,ws,n){let m=0;for(let wi of ws){let A=grid(freq,[wi],n),sample=metric(q,p,A),second=freq.reduce((s,k,j)=>s+(TAU*k)**2*Math.abs(q[j]-p[j])*Math.abs(sinc(Math.PI*k*wi)),0);m=Math.max(m,sample+second/(8*n*n));}return m;}
let out=[],bad=0;
for(let n of [12,24])for(let kind=0;kind<3;kind++)for(let rep=0;rep<4;rep++){
let {freq,frac:p}=fixture(n,kind),A=grid(freq,widths,96),B=grid(freq,widths,1024,.37),C=grid(freq,[1/80,1/45,1/17],1024,.51);
let nearest=p.map(x=>+(x>=.5)),stoch=p.map(x=>+(rng()<x));let nearOpt=improvement(nearest,p,A,n),d=dyadic(p,A),dopt=improvement(d.q,p,A,n),bestst={q:stoch,calls:1};for(let i=0;i<32;i++){let z=p.map(x=>+(rng()<x));if(metric(z,p,A)<metric(bestst.q,p,A))bestst.q=z;bestst.calls++;}let randOpt=improvement(bestst.q,p,A,n);let opts={nearest:{q:nearest,calls:1},stoch:{q:stoch,calls:1},nearOpt,dyadic:d,dyadicOpt:{q:dopt.q,calls:d.calls+dopt.calls},randOpt:{q:randOpt.q,calls:bestst.calls+randOpt.calls}};if(n===12)opts.exact=exact(p,A);
let row={n,kind,rep,results:{}};for(let [name,t] of Object.entries(opts)){let train=metric(t.q,p,A),hold=metric(t.q,p,B),novel=metric(t.q,p,C),cert=bound(t.q,p,freq,widths,96);if(hold>cert+1e-9)bad++;let err=t.q.map((x,j)=>x-p[j]);let unknown=err.reduce((s,x)=>s+Math.abs(x),0);let motion=0; // consecutive camera phase step .003, known fixed footprint
let R=residual(t.q,p,grid(freq,[1/96],1024,.37));for(let i=0;i<1024;i++)motion=Math.max(motion,Math.abs(R[i]-R[(i+3)%1024]));
row.results[name]={train,hold,novel,certificate:cert,unknownPhaseWorst:unknown,motion,calls:t.calls};}out.push(row);}
console.log(JSON.stringify({rows:out,certificateViolations:bad},null,2));
