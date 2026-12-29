// Node >=18; deterministic synthetic remap witness. No renderer/physics solver.
const clamp=x=>Math.max(0,Math.min(1,x));
let state=123451;function rnd(){state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296;}
const avg=(a,w)=>a.reduce((s,x,i)=>s+x*w[i],0)/w.reduce((a,b)=>a+b,0);
function bisection(p,w,q){let lo=-Math.max(...p)-1,hi=1-Math.min(...p)+1;for(let j=0;j<70;j++){let x=(lo+hi)/2;if(avg(p.map(v=>clamp(v+x)),w)<q)lo=x;else hi=x;}return p.map(v=>clamp(v+(lo+hi)/2));}
function projection(p,w,q){if(q===0||q===1)return p.map(()=>q);let events=[];for(let i=0;i<p.length;i++){events.push([-p[i],w[i]]);events.push([1-p[i],-w[i]]);}events.sort((a,b)=>a[0]-b[0]);let target=q*w.reduce((a,b)=>a+b,0),mass=0,slope=0,last=events[0][0];for(const [x,d] of events){let next=mass+slope*(x-last);if(slope>0&&next>=target){let lam=last+(target-mass)/slope;return p.map(v=>clamp(v+lam));}mass=next;slope+=d;last=x;}return p.map(()=>1);}
function slopeLimiter(p,q){let a=1;for(const x of p){let d=x-q;if(d>0)a=Math.min(a,(1-q)/d);if(d<0)a=Math.min(a,-q/d);}return p.map(x=>clamp(q+a*(x-q)));}
let result={};let maxOracle=0,maxOptimalityViolation=0,refused=0,accepted=0,fast=0,sweeps=0; function guard(p,w,q){return p.length===w.length&&p.length>0&&p.every(v=>Number.isFinite(v)&&Math.abs(v)<=2)&&w.every(v=>Number.isFinite(v)&&v>=1e-12&&v<=1e12)&&Number.isFinite(q)&&q>=0&&q<=1;} function guarded(p,w,q){if(!guard(p,w,q))return null;if(p.every(v=>v>=0&&v<=1)&&Math.abs(avg(p,w)-q)<1e-13){fast++;return p.slice();}sweeps++;let a=projection(p,w,q);return a.every(v=>Number.isFinite(v)&&v>=0&&v<=1)&&Math.abs(avg(a,w)-q)<1e-12?a:null;}
for(const family of ["smooth","sharp","puddles","random","density_contrast","dry","saturated"]){
let r={};for(const m of ["constant","linear","clamp","renormalized","slope","projection"])r[m]={err:0,mass:0,range:0,correction:0};
for(let trial=0;trial<48;trial++){let n=8,k=4,phase=rnd()*6.28,phase2=rnd()*6.28,grid=[];
for(let y=0;y<n;y++)for(let x=0;x<n;x++){let truth=[],w=[],sx=[],sy=[];for(let b=0;b<k;b++)for(let a=0;a<k;a++){let u=(x+(a+.5)/k)/n,v=(y+(b+.5)/k)/n;let raw;
if(family==="smooth"||family==="density_contrast")raw=.5+.36*Math.sin(6.283*u+phase)*Math.cos(6.283*v+phase2);
else if(family==="sharp")raw=Math.sin(6.283*u+phase)+Math.cos(6.283*v+phase2)>0?1:0;
else if(family==="puddles")raw=clamp(3*Math.cos(6.283*u+phase)*Math.sin(6.283*v+phase2)-.3);
else if(family==="dry")raw=.009*clamp(Math.sin(6.283*u+phase)+.1);
else if(family==="saturated")raw=1-.009*clamp(Math.sin(6.283*v+phase2)+.2);
else raw=rnd();truth.push(raw);w.push(family==="density_contrast"?10**(6*rnd()-3):.2+1.8*rnd());sx.push((a+.5)/k-.5);sy.push((b+.5)/k-.5);}
grid.push({truth,w,sx,sy,q:avg(truth,w)});}
let at=(x,y)=>grid[((y+n)%n)*n+(x+n)%n].q;
for(let y=0;y<n;y++)for(let x=0;x<n;x++){let {truth,w,sx,sy,q}=grid[y*n+x];let dx=(at(x+1,y)-at(x-1,y))/2,dy=(at(x,y+1)-at(x,y-1))/2;let cx=avg(sx,w),cy=avg(sy,w);let p=sx.map((u,i)=>q+dx*(u-cx)+dy*(sy[i]-cy));let clipped=p.map(clamp);let cm=avg(clipped,w);let renormalized=cm>0?clipped.map(v=>v*q/cm):clipped;let pro=guarded(p,w,q),oracle=bisection(p,w,q),slope=slopeLimiter(p,q);
let admissible=w.every(v=>Number.isFinite(v)&&v>0)&&Number.isFinite(q)&&q>=0&&q<=1&&p.every(Number.isFinite);if(!admissible||pro===null){refused++;continue;}accepted++;
maxOracle=Math.max(maxOracle,...pro.map((v,i)=>Math.abs(v-oracle[i])));let corr=a=>avg(a.map((v,i)=>(v-p[i])**2),w);maxOptimalityViolation=Math.max(maxOptimalityViolation,corr(pro)-corr(slope));
for(const [m,a] of Object.entries({constant:p.map(()=>q),linear:p,clamp:clipped,renormalized,slope,projection:pro})){r[m].err+=avg(a.map((v,i)=>(v-truth[i])**2),w);r[m].mass=Math.max(r[m].mass,Math.abs(avg(a,w)-q));r[m].range+=a.filter(v=>v<0||v>1).length;r[m].correction+=corr(a);}
}}
for(const a of Object.values(r)){a.rmse=Math.sqrt(a.err/(48*64));a.rmsCorrection=Math.sqrt(a.correction/(48*64));delete a.err;delete a.correction;}result[family]=r;
}
let bad=[[[0],[0],0],[[0],[-1],0],[[0],[NaN],0],[[0],[1],-0.1],[[NaN],[1],.5],[[0],[1],1.01],[[0],[],.5],[[0],[1e-30],.5],[[1e100],[1],.5]];let rejected=bad.filter(([p,w,q])=>guarded(p,w,q)===null).length;console.log(JSON.stringify({accepted,refused,fast,sweeps,invalidCases:bad.length,rejected,maxOracle,maxOptimalityViolation,results:result},null,2));
