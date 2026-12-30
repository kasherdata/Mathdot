// Independent finite heat-semigroup transfer inspired by GLn HeatKernel source; no Lean execution.
const logfact=n=>{let s=0;for(let i=2;i<=n;i++)s+=Math.log(i);return s};
function legendre(n,x){let p0=1,p1=x;for(let k=2;k<=n;k++){let p=((2*k-1)*x*p1-(k-1)*p0)/k;p0=p1;p1=p}return [n===0?1:p1,n===0?0:p0]}
const rules=new Map();
function gl(n){if(rules.has(n))return rules.get(n);let out=[];
 for(let i=0;i<n;i++){let x=Math.cos(Math.PI*(i+.75)/(n+.5));
  for(let k=0;k<100;k++){let [p,prev]=legendre(n,x),dp=n*(x*p-prev)/(x*x-1),z=x-p/dp;if(Math.abs(z-x)<1e-15){x=z;break}x=z;}
  let [p,prev]=legendre(n,x),dp=n*(x*p-prev)/(x*x-1);out.push({x,w:1/((1-x*x)*dp*dp)});
 }
 let sum=out.reduce((s,a)=>s+a.w,0);out=out.map(a=>({...a,w:a.w/sum})).sort((a,b)=>a.x-b.x);
 if(out.some(a=>a.w<=0)||Math.abs(out.reduce((s,a)=>s+a.w,0)-1)>1e-12)throw Error('quadrature');
 rules.set(n,out);return out
}
function nodes(n,s,t){return gl(n).map(({x,w})=>({tau:s+(t-s)*(x+1)*.5,w}))}
function q(nodes,lambda){return nodes.reduce((s,a)=>s+a.w*Math.exp(-a.tau*lambda),0)}
function exact(s,t,L){let z=(t-s)*L;return z===0?1:Math.exp(-s*L)*(-Math.expm1(-z))/z}
function cert(n,s,t,L){
 const d=t-s,k=2*n,x=s>0?Math.min(L,k/s):L;if(d===0||x===0)return 0;
 return Math.min(1,Math.exp(4*logfact(n)-Math.log(2*n+1)-3*logfact(2*n)+k*Math.log(d*x)-s*x));
}
function uni(s,t,L,tol,maxN=32){for(let n=1;n<=maxN;n++)if(cert(n,s,t,L)<=tol)return {cost:n,bound:cert(n,s,t,L),nodes:nodes(n,s,t),segments:[{s,t,n}]};return null}
function adaptive(s,t,L,tol,depth=0){
 let best=uni(s,t,L,tol,16);
 if(depth<6&&(!best||best.cost>2)){
  let mid=(s+t)/2,l=adaptive(s,mid,L,tol,depth+1),r=adaptive(mid,t,L,tol,depth+1);
  if(l&&r){let cost=l.cost+r.cost;if(!best||cost<best.cost)best={cost,bound:(l.bound+r.bound)/2,nodes:[...l.nodes.map(a=>({...a,w:a.w/2})),...r.nodes.map(a=>({...a,w:a.w/2}))],segments:[...l.segments,...r.segments]}}
 }
 return best
}
const N=32,spectrum=Array.from({length:N*N},(_,i)=>4*Math.sin(Math.PI*(i%N)/N)**2+4*Math.sin(Math.PI*(i/N|0)/N)**2);
const continuous=Array.from({length:8193},(_,i)=>8*i/8192);
const fields=['constant','edge','checker','impulse','soft','clutter'];
function field(t,x,y){switch(t){case 'constant':return 1;case 'edge':return x<N/2?1:0;case 'checker':return (x+y)%2?1:0;case 'impulse':return x===N/2&&y===N/2?1:0;case 'soft':return .5+.25*Math.sin(2*Math.PI*x/N)+.2*Math.cos(4*Math.PI*y/N);case 'clutter':return .5+.25*Math.sin(x*2.7+y*.2)+.2*Math.cos(x*.4-y*1.8)}}
function powers(t){let p=[];for(let ky=0;ky<N;ky++)for(let kx=0;kx<N;kx++){let re=0,im=0;for(let y=0;y<N;y++)for(let x=0;x<N;x++){let a=2*Math.PI*(kx*x+ky*y)/N,f=field(t,x,y);re+=f*Math.cos(a);im+=f*Math.sin(a)}p.push(re*re+im*im)}let sum=p.reduce((a,b)=>a+b,0);return p.map(v=>v/sum)}
const power=Object.fromEntries(fields.map(t=>[t,powers(t)]));
function score(s,t,nodes){let e=spectrum.map(l=>Math.abs(exact(s,t,l)-q(nodes,l)));
 return {finiteMax:Math.max(...e),continuousGridMax:Math.max(...continuous.map(l=>Math.abs(exact(s,t,l)-q(nodes,l)))),fieldRMS:Object.fromEntries(fields.map(k=>[k,Math.sqrt(e.reduce((a,b,i)=>a+b*b*power[k][i],0))]))}
}
function bestFinite(s,t,tol,maxN=32){for(let n=1;n<=maxN;n++){let p=nodes(n,s,t),err=Math.max(...spectrum.map(l=>Math.abs(exact(s,t,l)-q(p,l))));if(err<=tol)return {cost:n,nodes:p,finiteMax:err}}return null}
function bestMidpoint(s,t,tol,maxN=128){for(let n=1;n<=maxN;n++){let p=Array.from({length:n},(_,i)=>({tau:s+(t-s)*(i+.5)/n,w:1/n}));if(Math.max(...spectrum.map(l=>Math.abs(exact(s,t,l)-q(p,l))))<=tol)return {cost:n}}return null}
let results=[];let intervals=[[0,.05],[0,.5],[0,2],[0,8],[0,64],[.5,.6],[.5,1],[.5,2],[.5,8],[.01,64],[4,8],[16,64]];
for(let [s,t] of intervals)for(let tol of [.01,.001,.0001]){
 let u=uni(s,t,8,tol),ad=adaptive(s,t,8,tol),bf=bestFinite(s,t,tol),bm=bestMidpoint(s,t,tol);
 let r={s,t,tol,uniformCert:u&&{cost:u.cost,bound:u.bound,...score(s,t,u.nodes)},adaptive:ad&&{cost:ad.cost,bound:ad.bound,segments:ad.segments,...score(s,t,ad.nodes)},finiteScan:bf&&{cost:bf.cost,...score(s,t,bf.nodes)},midpoint:bm};
 for(let k of ['uniformCert','adaptive'])if(r[k]&&r[k].continuousGridMax>r[k].bound+1e-11)throw Error('bound violated '+JSON.stringify(r));
 results.push(r)
}
const stableTests=[1e-18,1e-14,1e-9,1e-6,1,8].map(l=>({l,exact:exact(.5,1,l),naive:(Math.exp(-.5*l)-Math.exp(-l))/(.5*l)}));
console.log(JSON.stringify({results,stableTests},null,2));