// Research-only: weighted SH normal moments jointly conditioned on authored binary material.
"use strict";
let seed=0x8c279a57;
function rnd(){seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return (seed>>>0)/4294967296}
function unit(x,y,z){let l=Math.hypot(x,y,z);return [x/l,y/l,z/l]}
function phi(n){let [x,y,z]=n;return [1,x,y,z,x*x-z*z,y*y-z*z,x*y,x*z,y*z]}
function dot(a,b){return a.reduce((s,x,i)=>s+x*b[i],0)}
function zero(){return Array(9).fill(0)}
function add(a,b,w){for(let j=0;j<9;j++)a[j]+=w*b[j]}
function stats(){return {n:0,jointSSE:0,independentSSE:0,jointMax:0,independentMax:0,jointWins:0}}
function observe(s,ref,joint,ind){let e=Math.abs(ref-joint),f=Math.abs(ref-ind);s.n++;s.jointSSE+=e*e;s.independentSSE+=f*f;s.jointMax=Math.max(s.jointMax,e);s.independentMax=Math.max(s.independentMax,f);if(e+1e-14<f)s.jointWins++}
const results={correlated:stats(),uncorrelated:stats(),identicalAlbedo:stats(),constantNormal:stats()};
for(const [name,count] of Object.entries({correlated:2048,uncorrelated:2048,identicalAlbedo:1024,constantNormal:1024})){
for(let k=0;k<count;k++){
  const countTexels=4+Math.floor(rnd()*60);
  let entries=[],sum=0;
  let d0=[.15+.25*rnd(),.08+.4*rnd(),.04+.2*rnd()],d1=[.55+.4*rnd(),.35+.55*rnd(),.15+.3*rnd()];
  if(name==="identicalAlbedo")d1=d0.slice();
  let axis=unit(rnd()-.5,rnd()-.5,1),constant=unit(rnd()-.5,rnd()-.5,1);
  for(let i=0;i<countTexels;i++){
    let m=rnd()<.5?0:1,n;
    if(name==="correlated") n=unit((m?1:-1)*(.35+.5*rnd())+axis[0],(.5-rnd())*.7, .25+1.0*rnd());
    else if(name==="constantNormal") n=constant;
    else n=unit((.5-rnd())*1.7, (.5-rnd())*1.7,.25+rnd());
    let w=.01+rnd();sum+=w;entries.push({m,w,p:phi(n)});
  }
  let moments=[zero(),zero()],total=zero();
  for(let t of entries){t.w/=sum;add(moments[t.m],t.p,t.w);add(total,t.p,t.w)}
  for(let c=0;c<3;c++){
    // Positive low-order test illumination: constant dominates absolute nonconstant coefficients.
    let light=[1,...Array.from({length:8},()=>.12*(rnd()-.5))];
    let ref=0;for(let t of entries)ref+=t.w*(t.m?d1[c]:d0[c])*dot(light,t.p);
    let joint=d0[c]*dot(light,moments[0])+d1[c]*dot(light,moments[1]);
    let independent=(moments[0][0]*d0[c]+moments[1][0]*d1[c])*dot(light,total);
    observe(results[name],ref,joint,independent);
  }
}}
for(let v of Object.values(results)){v.jointRMS=Math.sqrt(v.jointSSE/v.n);v.independentRMS=Math.sqrt(v.independentSSE/v.n)}
console.log(JSON.stringify(results,null,2));
