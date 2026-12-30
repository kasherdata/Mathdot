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

function monoCert(s,t,L,p,tol,maxCells=1000000){
 let stack=[[0,L,exact(s,t,0),exact(s,t,L),q(p,0),q(p,L)]],evals=2,cells=0,top=0,maxDepth=0;
 // F64 margin is numerical preflight, not outward-rounded transcendental proof.
 const margin=1e-12;
 while(stack.length){
  let [lo,hi,ha,hb,qa,qb,depth=0]=stack.pop();cells++;maxDepth=Math.max(maxDepth,depth);
  if(cells>maxCells)return {pass:false,reason:'budget',cells,evals,top,maxDepth};
  if(Math.max(Math.abs(ha-qa),Math.abs(hb-qb))>tol-margin)return {pass:false,reason:'witness',cells,evals,top,maxDepth};
  // H and Q each nonincreasing for positive quadrature.
  let upper=Math.max(ha-qb,qa-hb)+margin;
  if(upper<=tol){top=Math.max(top,upper);continue}
  let mid=(lo+hi)/2;if(mid===lo||mid===hi||depth>60)return {pass:false,reason:'precision',cells,evals,top,maxDepth};
  let h=exact(s,t,mid),v=q(p,mid);evals++;
  if(Math.abs(h-v)>tol-margin)return {pass:false,reason:'witness',cells,evals,top,maxDepth};
  stack.push([lo,mid,ha,h,qa,v,depth+1],[mid,hi,h,hb,v,qb,depth+1]);
 }
 return {pass:true,cells,evals,upper:top,maxDepth}
}
let all=[];
for(let [s,t] of [[0,.05],[0,.5],[0,2],[0,8],[0,64],[.5,.6],[.5,1],[.5,2],[.5,8],[.01,64],[4,8],[16,64]])for(let tol of [.01,.001,.0001]){
 let got=null,firstFail=[];
 for(let n=1;n<=32;n++){
  let r=monoCert(s,t,8,nodes(n,s,t),tol,200000);
  if(r.pass){got={cost:n,...r};break}
  firstFail.push({n,...r});
 }
 all.push({s,t,tol,result:got,failed:firstFail});
}
console.log(JSON.stringify(all,null,2));