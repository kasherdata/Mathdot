// Original deterministic ideal-real model of forward suffix sweeps. No engine execution.
const eps=1e-5, limit=2*Math.PI/180;
const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),scale=(a,t)=>a.map(x=>x*t),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),len=a=>Math.hypot(...a),unit=a=>scale(a,1/len(a)),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const mul=(a,b)=>{let c=cross(a.slice(0,3),b.slice(0,3));return [...c.map((x,i)=>x+a[3]*b[i]+b[3]*a[i]),a[3]*b[3]-dot(a.slice(0,3),b.slice(0,3))]};
const rot=(q,v)=>{let z=scale(cross(q.slice(0,3),v),2);return add(v,add(scale(z,q[3]),cross(q.slice(0,3),z)))};
function rotation(h,tip,dest){let v=sub(tip,h),axis=cross(v,sub(dest,tip)),s=dot(axis,axis);if(s<eps)return null;let a=Math.min(Math.sqrt(s)/Math.max(eps,dot(v,v)),limit);return {a,q:[...scale(unit(axis),Math.sin(a/2)),Math.cos(a/2)]}}
function full(inp,dest){let p=inp.map(x=>x.slice()),moves=0,skips=0,flips=0,attempts=0;let L=p.slice(1).map((x,i)=>len(sub(x,p[i])));
 for(let i=0;i<p.length-1;i++){let r=rotation(p[i],p.at(-1),dest);if(!r)continue;let h=p[i];
  for(let j=i+1;j<p.length;j++){attempts++;let old=p[j],y=add(h,rot(r.q,sub(old,h)));if(len(sub(old,y))<eps){skips++;continue;}
   if(j<p.length-1){let ov=unit(sub(p[j+1],old)),nv=unit(sub(p[j+1],y));if(Math.abs(dot(ov,nv)+1)<eps){flips++;p[j]=sub(p[j+1],scale(ov,L[j]));continue;}}
   p[j]=y;moves++;
  }
 }
 return {p,attempts,moves,skips,flips};
}
function lazy(inp,dest,guard=true){let E=inp.slice(1).map((x,i)=>sub(x,inp[i])),L=E.map(len),l=Math.min(...L),S=L.reduce((a,b)=>a+b,0),axis=unit(sub(inp.at(-1),inp[0])),c=Math.min(...E.map((e,i)=>dot(e,axis)/L[i])),cos2=2*c*c-1;
 if(guard&&(!(c>Math.SQRT1_2)||!(l>eps)))return {fail:"cone",rots:0,comps:0};
 let q=[0,0,0,1],h=inp[0],tip=inp.at(-1),p=[h],rots=0,comps=0;
 for(let i=0;i<E.length;i++){let r=rotation(h,tip,dest);
  if(r){let f=2*Math.sin(r.a/2);if(guard&&(!(f*l*cos2>4*eps)||!(f*S<.8*l)))return {fail:"move",rots,comps};tip=add(h,rot(r.q,sub(tip,h)));rots++;q=mul(r.q,q);q=scale(q,1/norm(q));comps++;}
  h=add(h,rot(q,E[i]));rots++;p.push(h);
 }
 return {p,rots,comps};
}
const norm=q=>Math.hypot(...q);let seed=56903;const rnd=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
function chain(n,bend,stretch=.1){let p=[[0,0,0]];for(let i=0;i<n;i++){let a=bend*(2*rnd()-1),b=bend*(2*rnd()-1),v=unit([Math.cos(a)*Math.cos(b),Math.sin(a)*Math.cos(b),Math.sin(b)]);p.push(add(p.at(-1),scale(v,stretch*(.8+.4*rnd()))));}return p}
function run(name,n,bend,target,stretch=.1){let N=100,ok=0,refuse={},error=0,naiveError=0,naiveDiff=0,skips=0,flips=0,attempts=0,rots=0,comps=0,saved=0,hybridRots=0,hybridComps=0,hybridRuns=0;
 for(let k=0;k<N;k++){let p=chain(n,bend,stretch),tip=p.at(-1),d=add(tip,[target*(rnd()-.5),target*(rnd()-.5),target*(rnd()-.5)]),a=full(p,d),b=lazy(p,d,true),c=lazy(p,d,false);
  const v=sub(tip,p[0]),ax=cross(v,sub(d,tip)),ratio=len(ax)/Math.max(eps,dot(v,v));const pre=n>=8&&n<=20&&dot(ax,ax)>=eps&&ratio>2*limit;if(pre){hybridRuns++;hybridRots+=b.rots+(b.fail?a.attempts:0);hybridComps+=b.comps;}else hybridRots+=a.attempts;
  skips+=a.skips;flips+=a.flips;attempts+=a.attempts;rots+=b.rots;comps+=b.comps;
  let ne=Math.max(...a.p.map((x,i)=>len(sub(x,c.p[i]))));naiveError=Math.max(ne,naiveError);if(ne>1e-9)naiveDiff++;
  if(b.fail){refuse[b.fail]=(refuse[b.fail]||0)+1;rots+=a.attempts;continue;}
  ok++;saved+=a.attempts-b.rots;error=Math.max(error,...a.p.map((x,i)=>len(sub(x,b.p[i]))));
 }
 return {name,n,N,ok,refuse,error,naiveError,naiveDiff,skips,flips,attempts,rots,comps,saved,hybridRuns,hybridRots,hybridComps};
}
const result=[run("short",3,.15,.03),run("straight-small",8,.12,.035),run("straight-medium",16,.16,.06),run("long-small",32,.12,.03),run("long-wide-target",32,.12,.5),run("medium-wide-target",16,.12,.5),run("eight-wide-target",8,.12,.5),run("medium-far-target",16,.1,2.0),run("bent",16,1.2,.09),run("tiny-step",16,.1,.0005),run("tiny-length",16,.1,.01,.002),run("wide-near-loop",16,3,.03)];
const witness=Array.from({length:33},(_,i)=>[i,0,0]); let W=full(witness,[32,.00012,0]), G=lazy(witness,[32,.00012,0],true), U=lazy(witness,[32,.00012,0],false);result.push({name:"epsilon-skip-witness",skips:W.skips,guard:G.fail,naiveError:Math.max(...W.p.map((x,i)=>len(sub(x,U.p[i]))))});
if(typeof console!=="undefined")console.log(JSON.stringify(result,null,2));
