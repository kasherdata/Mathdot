"use strict";
// Explicit non-singular integer 2D authored periodic lattice only.
const abs=x=>x<0n?-x:x;
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1],cross=(a,b)=>a[0]*b[1]-a[1]*b[0];
const sub=(a,b)=>[a[0]-b[0],a[1]-b[1]],add=(a,b)=>[a[0]+b[0],a[1]+b[1]],scale=(a,m)=>[a[0]*m,a[1]*m];
const sq=a=>dot(a,a);
function floorDiv(a,b){if(b===0n)throw Error("divzero");if(b<0n){a=-a;b=-b}let q=a/b;if(a%b<0n)q--;return q}
const ceilDiv=(a,b)=>-floorDiv(-a,b);
function nearest(a,b){if(b<0n){a=-a;b=-b}let q=floorDiv(a,b),r=a-q*b;return 2n*r<b?[q]:2n*r>b?[q+1n]:[q,q+1n]}
function isqrt(x){if(x<0n)throw Error("negative");let z=x,b=(z+1n)>>1n;while(b<z){z=b;b=(z+x/z)>>1n}return z}
const lt=(a,b)=>a[0]<b[0]||(a[0]===b[0]&&a[1]<b[1]);
function reduce(u,v){if(cross(u,v)===0n)throw Error("singular");let steps=0;while(true){if(sq(u)>sq(v))[u,v]=[v,u];let U=sq(u),C=dot(u,v);
if(2n*abs(C)<=U)return {u,v,steps};let q=nearest(C,U)[0];v=sub(v,scale(u,q));if(++steps>100)throw Error("unexpected reduction bound")}}
function consider(t,u,v,m,best){const R=sub(t,scale(v,m)),U=sq(u);for(const n of nearest(dot(u,R),U)){let p=add(scale(u,n),scale(v,m)),d=sq(sub(t,p));if(!best||d<best.d||(d===best.d&&lt(p,best.p)))best={p,d}}return best}
function fast(t,u,v){let B=cross(u,v),a=cross(u,t),lo=floorDiv(a,B),hi=ceilDiv(a,B),m=nearest(a,B)[0],best=consider(t,u,v,m,null),other=m===lo?hi:lo;let diff=a-other*B,eligible=other!==m&&diff*diff<=best.d*sq(u);if(eligible)best=consider(t,u,v,other,best);return {...best,rows:eligible?2:1}}
function baseline(t,u,v){if(sq(u)>sq(v))[u,v]=[v,u];let B=cross(u,v);if(!B)throw Error("singular");let a=cross(u,t);
let m0=nearest(a,B)[0],best=consider(t,u,v,m0,null),R=isqrt(best.d*sq(u));
if(B<0n){B=-B;a=-a}
let lo=ceilDiv(a-R,B),hi=floorDiv(a+R,B);if(hi-lo>100000n)throw Error("fixture baseline bound exceeded");
for(let m=lo;m<=hi;m++)if(m!==m0)best=consider(t,u,v,m,best);return {...best,rows:Number(hi-lo+1n)+(m0<lo||m0>hi?1:0)}}
function naive(t,u,v){let D=cross(u,v);let n=nearest(cross(t,v),D)[0],m=nearest(cross(u,t),D)[0];let p=add(scale(u,n),scale(v,m));return sq(sub(t,p))}
let seed=0xac3712b1;
function rnd(n){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return Math.floor(seed/4294967296*n)}
const b=x=>BigInt(x);const stats=[];let counterexample=null;
for(let f=0;f<6;f++){let st={family:["orthogonal","mild_skew","high_shear","near_parallel","reduced_random","integer_ties"][f],lattices:0,queries:0,baselineRows:0,fastRows:0,steps:0,naiveWrong:0,bad:0};
for(let l=0;l<40;l++){let u,v;if(f===0){u=[b(2+rnd(31)),0n];v=[0n,b(2+rnd(31))]}else if(f===1){u=[b(10+rnd(21)),0n];v=[b(rnd(20)-10),b(10+rnd(21))]}else if(f===2){u=[b(2+rnd(11)),b(1+rnd(5))];v=add(scale(u,b(30+rnd(150))),[b(1+rnd(11)),b(10+rnd(20))])}else if(f===3){u=[b(40+rnd(70)),b(2+rnd(7))];v=[u[0]+b(2+rnd(7)),u[1]]}else if(f===4){u=[b(2+rnd(21)),b(rnd(13)-6)];v=[b(rnd(13)-6),b(2+rnd(21))]}else{u=[2n,0n];v=[b(2*(rnd(11)-5)),2n]}
if(!cross(u,v)){l--;continue}let r=reduce(u,v);if(sq(r.u)>sq(r.v)||2n*abs(dot(r.u,r.v))>sq(r.u)||abs(cross(r.u,r.v))!==abs(cross(u,v)))throw Error("reduction invariant");st.steps+=r.steps;st.lattices++;
for(let j=0;j<100;j++){let t=[b(rnd(501)-250),b(rnd(501)-250)];let x=fast(t,r.u,r.v),y=baseline(t,u,v),N=naive(t,u,v);
if(x.d!==y.d||x.p[0]!==y.p[0]||x.p[1]!==y.p[1])st.bad++;
if(N>y.d){st.naiveWrong++;if(!counterexample)counterexample={u:u.map(String),v:v.map(String),t:t.map(String),naive:String(N),exact:String(y.d)}}st.queries++;st.baselineRows+=y.rows;st.fastRows+=x.rows;
}}
stats.push(st)}
if(stats.some(s=>s.bad))throw Error("oracle mismatch");
let refused=false;try{reduce([1n,2n],[2n,4n])}catch{refused=true}
if(!refused)throw Error("singular accepted");
// Independent bounded brute grid: |u_i|,|v_i|<=4, |t_i|<=6, |det|>=2.
// Origin gives distance <= sqrt(72), so every minimizer p has |p_i|<=15;
// inverse basis bound |coefficient|<= 60, inclusive. No shared row solver.
let bruteCases=0,bruteBad=0;
while(bruteCases<100){let u=[b(rnd(9)-4),b(rnd(9)-4)],v=[b(rnd(9)-4),b(rnd(9)-4)],t=[b(rnd(13)-6),b(rnd(13)-6)];if(abs(cross(u,v))<2n)continue;
let best=null;for(let i=-60n;i<=60n;i++)for(let j=-60n;j<=60n;j++){let p=[i*u[0]+j*v[0],i*u[1]+j*v[1]],d=(p[0]-t[0])**2n+(p[1]-t[1])**2n;if(!best||d<best.d||(d===best.d&&lt(p,best.p)))best={p,d}}
let r=reduce(u,v),x=fast(t,r.u,r.v);if(x.d!==best.d||x.p[0]!==best.p[0]||x.p[1]!==best.p[1])bruteBad++;bruteCases++}
if(bruteBad)throw Error("independent brute mismatch");
console.log(JSON.stringify({stats,counterexample,singularRefused:refused,bruteCases,bruteBad},null,2));
