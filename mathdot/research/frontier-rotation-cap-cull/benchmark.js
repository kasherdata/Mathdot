// node benchmark.js
let s=12345;function rnd(){s=(Math.imul(s,1664525)+1013904223)>>>0;return s/2**32}
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
function dot(a,b){return a.reduce((v,x,i)=>v+x*b[i],0)}
function norm(a){return Math.hypot(...a)}
function scale(a,k){return a.map(x=>x*k)}
function add(a,b){return a.map((x,i)=>x+b[i])}
function unit(a){return scale(a,1/norm(a))}
function cross(a,b){return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]}
function randomUnit(){let z=2*rnd()-1,t=2*Math.PI*rnd(),q=Math.sqrt(1-z*z);return [q*Math.cos(t),q*Math.sin(t),z]}
function cap(c,n,theta){const d=dot(c,n),t=norm(cross(c,n)),L=Math.hypot(d,t); if(L===0)return 0;if(d>=L*Math.cos(theta))return L;return d*Math.cos(theta)+t*Math.sin(theta);}
function old(c,n,theta){return Math.min(norm(c),dot(c,n)+2*Math.sin(theta/2)*norm(c))}
function sample(c,n,theta){let u=unit(cross(n,Math.abs(n[0])<.7?[1,0,0]:[0,1,0])),v=cross(n,u); let m=dot(c,n); for(let k=0;k<=8;k++)for(let i=0;i<96;i++){let a=theta*k/8,b=2*Math.PI*i/96;let w=add(scale(n,Math.cos(a)),add(scale(u,Math.sin(a)*Math.cos(b)),scale(v,Math.sin(a)*Math.sin(b))));m=Math.max(m,dot(c,w));}return m;}
function witness(c,n,theta){let q=unit(c),d=clamp(dot(q,n),-1,1),a=Math.atan2(norm(cross(q,n)),d); if(a<=theta)return dot(c,q);let p=cross(cross(n,q),n);if(norm(p)<1e-12)p=cross(n,Math.abs(n[0])<.7?[1,0,0]:[0,1,0]);return dot(c,add(scale(n,Math.cos(theta)),scale(unit(p),Math.sin(theta))));}
function run(seed){s=seed; let result={};for(let family=0;family<3;family++){let stats={n:0,oldCull:0,newCull:0,newOnly:0,unsafe:0,upperViolation:0,witnessMax:0,sampleGapMax:0,oldGapMean:0};for(let j=0;j<1500;j++){let n=randomUnit(),u=unit(cross(n,Math.abs(n[0])<.7?[1,0,0]:[0,1,0]));let theta=family===0?(.002+.3*rnd()):family===1?(.2+1.2*rnd()):Math.PI*rnd();let angle=family===0?Math.PI/2+(.6*rnd()-.1):family===1?Math.acos(2*rnd()-1):j%3===0?Math.PI-1e-8:j%3===1?1e-8:theta;u=add(scale(u,Math.cos(j*2.399963229728653)),scale(cross(n,u),Math.sin(j*2.399963229728653)));let L=Math.exp(-5+16*rnd()),c=scale(add(scale(n,Math.cos(angle)),scale(u,Math.sin(angle))),L);let r=L*.08*rnd(),tr=L*.03*rnd(),off=family===0?0:(rnd()-.5)*L*.6;let A=cap(c,n,theta),B=old(c,n,theta),W=witness(c,n,theta),S=sample(c,n,theta),base=r+tr+off,tol=1e-8*L;let ca=A+base < -tol,cb=B+base < -tol;stats.n++;stats.newCull+=ca;stats.oldCull+=cb;stats.newOnly+=ca&&!cb;stats.unsafe+=ca&&(W+base>tol||S+base>tol);stats.upperViolation+=A+tol<W||A+tol<S||A>B+tol;stats.witnessMax=Math.max(stats.witnessMax,Math.abs(W-A)/L);stats.sampleGapMax=Math.max(stats.sampleGapMax,(A-S)/L);stats.oldGapMean+=(B-A)/L;}stats.oldGapMean/=stats.n;result[family]=stats;}return result;}
const result={train:run(12345),heldout:run(91283)};
console.log(JSON.stringify(result,null,2));
if(Object.values(result).flatMap(Object.values).some(x=>x.unsafe||x.upperViolation||x.witnessMax>1e-12))process.exitCode=1;
