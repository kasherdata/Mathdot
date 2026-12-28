"use strict";
let seed=731811;const rng=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32};
const C=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)), Q=x=>Math.round(C(x)*255)/255;
const N=64,TA=.35,TB=.65;
function generate(kind){let phase=rng()*6.28,tilt=rng()*.8-.4,off=rng()*.12-.06,soft=.015+.045*rng(),a=new Float64Array(N*N);
 for(let j=0;j<N;j++)for(let i=0;i<N;i++){
  let x=(i+.5)/N-.5,y=(j+.5)/N-.5,u=x+tilt*y,v=y+off,z;
  if(kind===0){let width=.20*Math.sin(Math.PI*C((v+.5)/1.0));let serr=.018*Math.sin(v*65+phase);z=C((width+serr-Math.abs(u))/soft+.5)*C((.44-Math.abs(v))/soft+.5)}
  else if(kind===1){let blade=Math.min(...Array.from({length:5},(_,k)=>Math.abs(u-(k-2)*.14+.11*Math.sin(v*3+k+phase))));z=C(((.015+.035*(v+.5))-blade)/soft+.5)*C((.48-Math.abs(v))/soft+.5)}
  else if(kind===2){let q=.5+.3*Math.sin(u*18+phase)+.2*Math.cos(v*22+phase);z=C(q)}
  else{let d=.5+.4*Math.sin(u*17+phase)*Math.cos(v*23+phase);z=d<.35?.2:d<.65?.49:.85}
  a[j*N+i]=z
 }return a}
function mips(a){let l=[{a,n:N}];for(let n=N;n>1;n/=2){let q=new Float64Array(n*n/4);for(let y=0;y<n/2;y++)for(let x=0;x<n/2;x++){let i=2*y*n+2*x;q[y*n/2+x]=(a[i]+a[i+1]+a[i+n]+a[i+n+1])/4}a=q;l.push({a,n:n/2})}return l}
function lookup(l,u,v){let n=l.n,x=C(u*n-.5,0,n-1),y=C(v*n-.5,0,n-1),i=Math.floor(x),j=Math.floor(y),tx=x-i,ty=y-j,f=(i,j)=>l.a[Math.min(n-1,j)*n+Math.min(n-1,i)];return (1-ty)*((1-tx)*f(i,j)+tx*f(i+1,j))+ty*((1-tx)*f(i,j+1)+tx*f(i+1,j+1))}
function sample(l,x,y,lod){let i=Math.floor(lod),f=lod-i;return (1-f)*lookup(l[i],x,y)+f*lookup(l[Math.min(i+1,l.length-1)],x,y)}
function exact(a,u,v,s,t){let x0=u*N-s/2,x1=u*N+s/2,y0=v*N-s/2,y1=v*N+s/2,z=0,area=0;for(let j=Math.floor(y0);j<Math.ceil(y1);j++)for(let i=Math.floor(x0);i<Math.ceil(x1);i++){let w=Math.max(0,Math.min(i+1,x1)-Math.max(i,x0))*Math.max(0,Math.min(j+1,y1)-Math.max(j,y0));area+=w;z+=w*+(a[C(j,0,N-1)*N+C(i,0,N-1)]>=t)}return z/area}
function coverageScale(l,baseCoverage,t){
 // Global multiplicative scale via quantile matching; ties make exact matching impossible.
 return l.map((v,k)=>{if(k===0)return v;let sorted=Array.from(v.a).sort((a,b)=>b-a),want=Math.round(baseCoverage*sorted.length);
 if(!want)return {...v,a:v.a.map(()=>0)};
 let upper=sorted[want-1],lower=want<sorted.length?sorted[want]:0,cut=(upper+lower)/2,scale=cut>1e-12?t/cut:0;
 return {...v,a:v.a.map(x=>C(x*scale))}})
}
function erfc(x){let z=Math.abs(x),t=1/(1+.5*z),f=t*Math.exp(-z*z-1.26551223+t*(1.00002368+t*(.37409196+t*(.09678418+t*(-.18628806+t*(.27886807+t*(-1.13520398+t*(1.48851587+t*(-.82215223+t*.17087277)))))))));return x>=0?f:2-f}
function gaussCDF(m,s,t){let varr=Math.max(0,s-m*m);if(varr<1e-10)return +(m>=t);return C(.5*erfc((t-m)/Math.sqrt(2*varr)))}
function run(stress){
 seed=stress?932771:731811;let out=[];
 for(let kind=0;kind<4;kind++){
 const keys=["hard_mean","hard_scaled","hard_coverage","a2c_mean","a2c_scaled","a2c_fixed","fixed_coverage","gaussian2","anchors2","anchorA2C","anchor8","fixed8","discrete3","specialist2","specialistA2C","thresholdScaledHard"];let st=Object.fromEntries(keys.map(k=>[k,{sq:0,diff:0,worst:0,bias:0}]));
 let n=0,tn=0,coverageError=0,globalN=0;
 for(let shot=0;shot<40;shot++){let a=generate(kind),m=mips(a),sq=mips(a.map(x=>x*x)),f=mips(a.map(x=>+(x>=.5))),p=mips(a.map(x=>+(x>=TA))),q=mips(a.map(x=>+(x>=TB))),f8=f.map(l=>({...l,a:l.a.map(Q)})),p8=p.map(l=>({...l,a:l.a.map(Q)})),q8=q.map(l=>({...l,a:l.a.map(Q)}));
 let baseCoverage=f.at(-1).a[0],scaled=coverageScale(m,baseCoverage,.5);
 for(let k=1;k<scaled.length;k++){coverageError+=Math.abs(scaled[k].a.reduce((s,x)=>s+(x>=.5),0)/scaled[k].a.length-baseCoverage);globalN++}
 let x0=.12+.76*rng(),y0=.12+.76*rng(),lod0=.6+2.4*rng(),threshold=stress?.08+.84*rng():.5,prev=null;
 for(let frame=0;frame<32;frame++){let x=C(x0+.1*Math.sin(frame*.12+shot)),y=C(y0+.1*Math.cos(frame*.09+shot)),lod=C(lod0+.7*Math.sin(frame*.14),0,4.8),t=stress?C(threshold+.14*Math.sin(frame*.2),.02,.98):.5,
 truth=exact(a,x,y,2**lod,t),mean=sample(m,x,y,lod),sm=sample(scaled,x,y,lod),fc=sample(f,x,y,lod),pa=sample(p,x,y,lod),pb=sample(q,x,y,lod),interp=C((t-TA)/(TB-TA)),ac=(1-interp)*pa+interp*pb,ac8=(1-interp)*sample(p8,x,y,lod)+interp*sample(q8,x,y,lod),a2c=p=>Math.round(4*p)/4,
 disc=t<=.2?1:t<=.49?pa:t<=.85?pb:0,
 g=gaussCDF(mean,sample(sq,x,y,lod),t),specialist=kind===3?disc:kind===2?g:ac,
 // idealized recalibration at requested threshold for a stronger hard-test control.
 ts=stress?sample(coverageScale(m,a.reduce((s,z)=>s+ +(z>=t),0)/a.length,t),x,y,lod):sm,
 v={hard_mean:+(mean>=t),hard_scaled:+(sm>=t),hard_coverage:+(fc>=.5),a2c_mean:a2c(mean),a2c_scaled:a2c(sm),a2c_fixed:a2c(fc),fixed_coverage:fc,gaussian2:gaussCDF(mean,sample(sq,x,y,lod),t),anchors2:ac,anchorA2C:a2c(ac),anchor8:ac8,fixed8:sample(f8,x,y,lod),discrete3:disc,specialist2:specialist,specialistA2C:a2c(specialist),thresholdScaledHard:+(ts>=t)};
 let es={};for(let k of keys){let e=v[k]-truth,s=st[k];s.sq+=e*e;s.worst=Math.max(s.worst,Math.abs(e));s.bias+=e;if(prev)s.diff+=(e-prev[k])**2;es[k]=e}n++;if(prev)tn++;prev=es;
 }
 }
 for(let s of Object.values(st)){s.rmse=Math.sqrt(s.sq/n);s.temporal=Math.sqrt(s.diff/tn);s.meanBias=s.bias/n}
 out.push({kind,n,tn,globalScaledCoverageError:coverageError/globalN,st})
 }return out
}
function overlapStress(){seed=177891;let out=[];for(let kind=0;kind<3;kind++){let n=0,ss=0,max=0,bias=0;for(let shot=0;shot<30;shot++){let a=generate(1).map(x=>+(x>=.5)),b=Float64Array.from(a,(_,i)=>kind===0?a[i]:kind===1?1-a[i]:a[(i+7)%a.length]),union=a.map((v,i)=>Math.max(v,b[i])),x0=.2+.6*rng(),y0=.2+.6*rng();
 for(let f=0;f<32;f++){let x=x0+.1*Math.sin(f*.12),y=y0+.1*Math.cos(f*.17),s=4+8*(.5+.5*Math.sin(f*.14)),p=exact(a,x,y,s,.5),q=exact(b,x,y,s,.5),r=exact(union,x,y,s,.5),e=p+q-p*q-r;ss+=e*e;max=Math.max(max,Math.abs(e));bias+=e;n++}}
 out.push({kind,n,rmse:Math.sqrt(ss/n),worst:max,bias:bias/n})}return out}
// Known ambiguity: masks identical mean 0.5 but different CDFs; and overlap cannot use marginals alone.
const ambiguity={meanSame:[{values:[0,1],coverage:.5},{values:[.5,.5],coverage:1}],overlap:{marginals:[.5,.5],coincidentUnion:.5,disjointUnion:1,independentUnion:.75},anchorSame:{support1:[.45,.55],support2:[.44,.46],anchors:[1,0],coverage1:.5,coverage2:0}};
console.log(JSON.stringify({fixed:run(false),variable:run(true),overlapStress:overlapStress(),ambiguity},null,2));
