const {generate,partition,pre,chol,solve}=require('./model.js');
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.hypot(...a),add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,s)=>a.map(x=>x*s),mv=(A,x)=>A.map(r=>dot(r,x));
function run(seed,n,kind,tol=.01,steps=240,forced=false,passiveGate=false){
 const G=generate(seed,n,kind),A=G.A,L=chol(A),B=pre(A,partition(A,16,'cut'),G.mu,G.D,1),h=1/60,K=A.map((r,i)=>r.map((v,j)=>(v-(i===j?1:0))/(h*h)));
 const rhs=G.rhs[0],force=G.rhs[1];let x=rhs.map((v,i)=>v*.002/(1+i)),v=rhs.map((v,i)=>v*.02/(1+i)),xa=x.slice(),va=v.slice(),admitted=0,maxX=0,maxV=0,maxRelative=0,refRise=0,appRise=0,maxRise=0,viol=0,passiveRefused=0,workViol=0;
 const energy=(x,v)=>(dot(v,v)+dot(x,mv(K,x)))/2;
 let e=energy(x,v),ea=energy(xa,va);
 for(let t=0;t<steps;t++){
  const f=forced?mul(force,5*Math.sin(t*.19)):force.map(()=>0);
  const b=add(sub(v,mul(mv(K,x),h)),mul(f,h)),ba=add(sub(va,mul(mv(K,xa),h)),mul(f,h));
  let y=B.apply(ba),cert=B.etaCheap<1?B.etaCheap/(1-B.etaCheap)*B.BE(y)/Math.sqrt(G.mu):Infinity;
  const truth=solve(L,ba),ben=B.BE(y)**2,passive=B.etaCheap*ben<=dot(sub(y,va),sub(y,va))+ben-dot(y,y)+1e-18;
  if(cert<=tol/(1+tol)*norm(y)&&passiveGate&&!passive)passiveRefused++;
  if(cert<=tol/(1+tol)*norm(y)&&(!passiveGate||passive)){admitted++;if(norm(sub(y,truth))>cert+1e-9)viol++;va=y;}else va=truth;
  v=solve(L,b);x=add(x,mul(v,h));xa=add(xa,mul(va,h));
  maxX=Math.max(maxX,norm(sub(x,xa)));maxV=Math.max(maxV,norm(sub(v,va)));maxRelative=Math.max(maxRelative,norm(sub(x,xa))/Math.max(1e-9,norm(x)));
  let en=energy(x,v),ean=energy(xa,va);if(ean-ea-h*dot(f,va)>1e-12)workViol++;if(!forced){if(en>e+1e-12)refRise++;if(ean>ea+1e-12){appRise++;maxRise=Math.max(maxRise,ean-ea);}}e=en;ea=ean;
 }
 return {seed,n,kind,tol,steps,forced,passiveGate,passiveRefused,workViol,eta:B.etaCheap,admitted,maxX,maxV,maxRelative,refRise,appRise,maxRise,viol};
}
function witness(eps=.001){
 const n=3,K=Array.from({length:n},()=>Array(n).fill(eps)),A=K.map((r,i)=>r.map((v,j)=>v+(i===j?1:0))),x=Array(n).fill(-1/3),v=Array(n).fill(1),b=sub(v,mv(K,x)),y=b.map(z=>z/(1+eps)),truth=solve(chol(A),b),B=pre(A,partition(A,1,'fixed'),1,[1,1,1],1);
 const energy=(x,v)=>(dot(v,v)+dot(x,mv(K,x)))/2;
 let cert=B.etaCheap/(1-B.etaCheap)*B.BE(y),ben=B.BE(y)**2,passive=B.etaCheap*ben<=dot(sub(y,v),sub(y,v))+ben-dot(y,y);
 return {eps,relativeError:norm(sub(y,truth))/norm(truth),relativeBound:cert/norm(y),accuracyGate:cert<=.01/1.01*norm(y),passiveGate:passive,approxEnergyRise:energy(add(x,y),y)-energy(x,v),exactEnergyRise:energy(add(x,truth),truth)-energy(x,v)};
}
if(typeof module!=='undefined')module.exports={run,witness};
