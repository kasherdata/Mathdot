// Original authored integer-coordinate lattice/ray test. All Numbers in model exact small integer arithmetic before sqrt.
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),sub=(a,b)=>a.map((x,i)=>x-b[i]),add=(a,b)=>a.map((x,i)=>x+b[i]),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],len=a=>Math.hypot(...a);
function gcd(a,b){a=Math.abs(a);b=Math.abs(b);while(b){let c=a%b;a=b;b=c;}return a}
const gcd3=n=>gcd(gcd(n[0],n[1]),n[2]),mod=(a,m)=>((a%m)+m)%m;
function mesh(name,v,f,convex=true){let key=new Set(v.map(x=>x.join(","))),edges=new Map,deg=0;
 for(let F of f){let N=cross(sub(v[F[1]],v[F[0]]),sub(v[F[2]],v[F[0]]));if(!len(N))deg++;for(let j=0;j<3;j++){let a=F[j],b=F[(j+1)%3],k=[Math.min(a,b),Math.max(a,b)].join(",");let x=edges.get(k)||{a,b,count:0};x.count++;edges.set(k,x)}}
 let valid=key.size===v.length&&!deg&&[...edges.values()].every(x=>x.count===2);return {name,v,f,edges:[...edges.values()],valid,deg,duplicate:v.length-key.size,convex};
}
const boxV=[[0,0,0],[64,0,0],[64,64,0],[0,64,0],[0,0,64],[64,0,64],[64,64,64],[0,64,64]],boxF=[[0,1,2],[0,2,3],[4,6,5],[4,7,6],[0,4,5],[0,5,1],[1,5,6],[1,6,2],[2,6,7],[2,7,3],[3,7,4],[3,4,0]];
const tetra=mesh("tetra",[[0,0,0],[64,0,0],[0,64,0],[0,0,64]],[[0,2,1],[0,1,3],[0,3,2],[1,2,3]]);
const octa=mesh("octa",[[32,32,8],[32,32,56],[8,32,32],[32,8,32],[56,32,32],[32,56,32]],[[0,2,3],[0,3,4],[0,4,5],[0,5,2],[1,3,2],[1,4,3],[1,5,4],[1,2,5]]);
function torus(M,N,R,r){let v=[],f=[];for(let i=0;i<M;i++)for(let j=0;j<N;j++){let a=2*Math.PI*i/M,b=2*Math.PI*j/N;v.push([Math.round(32+(R+r*Math.cos(b))*Math.cos(a)),Math.round(32+(R+r*Math.cos(b))*Math.sin(a)),Math.round(32+r*Math.sin(b))]);}
 for(let i=0;i<M;i++)for(let j=0;j<N;j++){let a=i*N+j,b=((i+1)%M)*N+j,c=((i+1)%M)*N+(j+1)%N,d=i*N+(j+1)%N;f.push([a,b,c],[a,c,d]);}return mesh("torus-"+M+"x"+N+"-"+R+"-"+r,v,f,false)}
function primitive(d){let g=gcd3(d);return g?d.map(x=>x/g):null}
function unique(ds){let seen=new Set,out=[];for(let d of ds){d=primitive(d);if(!d)continue;if(d.find(x=>x!==0)<0)d=d.map(x=>-x);let k=d.join(",");if(!seen.has(k)){seen.add(k);out.push(d)}}return out}
const fibonacci=unique(Array.from({length:128},(_,i)=>{let z=(i+.5)/128,a=i*Math.PI*(3-Math.sqrt(5)),r=Math.sqrt(1-z*z);return [Math.round(24*r*Math.cos(a)),Math.round(24*r*Math.sin(a)),Math.round(24*z)]})).slice(0,64);
let seed=5531;const rnd=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296),random=unique(Array.from({length:128},()=>Array.from({length:3},()=>Math.floor(49*rnd())-24))).slice(0,64);
let cube=unique(Array.from({length:7**3},(_,i)=>[i%7-3,Math.floor(i/7)%7-3,Math.floor(i/49)-3])).sort((a,b)=>len(a)-len(b)).slice(0,64);
const moment=unique(Array.from({length:64},(_,i)=>[1,i+1,(i+1)**2]));
function certificate(M,d,o,S){let faceMin=Infinity,edgeMin=Infinity,unresolved=0,edgeRecords=[];
 for(let f of M.f){let a=M.v[f[0]],u=sub(M.v[f[1]],a),v=sub(M.v[f[2]],a),n=cross(u,v);faceMin=Math.min(faceMin,Math.abs(dot(n,d))/(len(u)*len(v)*len(d)));}
 for(let E of M.edges){let a=M.v[E.a],n=cross(sub(M.v[E.b],a),d),g=gcd3(n);let m=S*g,r=g?mod(dot(n,sub(a,o)),m):0,delta=Math.min(r,m-r),R=g?delta/len(n):0;if(!delta)unresolved++;else edgeMin=Math.min(edgeMin,R);edgeRecords.push({n,a,m,delta,R});}
 return {d,faceMin,unresolved,edgeMin:edgeMin===Infinity?0:edgeMin,edgeRecords};
}
function choose(M,ds,o,S,faceOnly=false){let C=ds.map(d=>certificate(M,d,o,S));C.sort((a,b)=>faceOnly?b.faceMin-a.faceMin:a.unresolved-b.unresolved||Math.min(b.edgeMin/S,b.faceMin)-Math.min(a.edgeMin/S,a.faceMin));return C[0]}
function parity(M,p,d){let count=0,edge=0,coplanar=0,on=0;
 for(let f of M.f){let a=M.v[f[0]],u=sub(M.v[f[1]],a),v=sub(M.v[f[2]],a),h=cross(d,v),D=dot(u,h),s=sub(p,a);if(!D){if(!dot(cross(u,v),s))coplanar++;continue;}
  let U=dot(s,h),q=cross(s,u),V=dot(d,q),T=dot(v,q);if(D<0){D=-D;U=-U;V=-V;T=-T}
  if(U<0||V<0||U+V>D||T<0)continue;if(T===0){on++;continue}if(U===0||V===0||U+V===D){edge++;continue}count++;
 }
 return {inside:count%2,err:edge||coplanar||on?1:0,edge,coplanar,on};
}
function insideConvex(M,p){let center=M.v.reduce(add,[0,0,0]);let boundary=false;for(let f of M.f){let a=M.v[f[0]],n=cross(sub(M.v[f[1]],a),sub(M.v[f[2]],a)),s=dot(n,sub(center,a.map(x=>x*M.v.length))),z=dot(n,sub(p,a));if(s*z<0)return 0;if(!z)boundary=true}return boundary?null:1}
function test(M,o,S){if(!M.valid)return {name:M.name,valid:false,duplicate:M.duplicate,deg:M.deg};
 let C=[["axis",certificate(M,[1,0,0],o,S)],["gridFace",choose(M,cube,o,S,true)],["gridJoint",choose(M,cube,o,S)],["fibFace",choose(M,fibonacci,o,S,true)],["fibJoint",choose(M,fibonacci,o,S)],["rndJoint",choose(M,random,o,S)],["momentJoint",choose(M,moment,o,S)]];
 let stats=C.map(([name,c])=>({name,d:c.d,faceMin:c.faceMin,unresolved:c.unresolved,edgeMin:c.edgeMin,queryRefused:0,edgeHits:0,on:0,coplanar:0,mismatch:0,accepted:0})),bounds=0,viol=0,bigChecks=0,bigMismatch=0,referenceUnknown=0,referenceDisagree=0,refDirs=[[17,9,23],[19,-13,7],[11,29,-17],[31,7,-19]];
 const B=x=>BigInt(x);
 for(let i=-1;i<=9;i++)for(let j=-1;j<=9;j++)for(let k=-1;k<=9;k++){
  let p=add(o,[S*i,S*j,S*k]),truth=M.convex?insideConvex(M,p):undefined;
  if(!M.convex){let a=refDirs.map(d=>parity(M,p,d)).filter(x=>!x.err);if(!a.length){truth=null;referenceUnknown++}else if(a.some(x=>x.inside!==a[0].inside)){truth=null;referenceDisagree++}else truth=a[0].inside;}
  for(let t=0;t<C.length;t++){let [_,c]=C[t],s=stats[t],r=parity(M,p,c.d);s.edgeHits+=r.edge;s.on+=r.on;s.coplanar+=r.coplanar;
   if(r.err||truth===null)s.queryRefused++;else{s.accepted++;if(r.inside!==truth)s.mismatch++;}
   if(t===2)for(let q of c.edgeRecords)if(q.delta){let x=dot(q.n,sub(p,q.a));bounds++;if(Math.abs(x)<q.delta)viol++;if((i+j+k)%7===0){let X=q.n.reduce((z,n,l)=>z+B(n)*(B(p[l])-B(q.a[l])),0n);bigChecks++;if(X!==B(x))bigMismatch++;}}
  }
 }
 return {name:M.name,o,S,faces:M.f.length,edges:M.edges.length,stats,bounds,viol,bigChecks,bigMismatch,referenceUnknown,referenceDisagree};
}

const neg=a=>a.map(x=>-x),lex=(x,c)=>x?Math.sign(x):Math.sign(c.find(v=>v!==0)||0);
function boundary(M,p){for(let f of M.f){let a=M.v[f[0]],u=sub(M.v[f[1]],a),v=sub(M.v[f[2]],a),N=cross(u,v),s=sub(p,a);if(dot(N,s)!==0)continue;let uu=dot(u,u),vv=dot(v,v),uv=dot(u,v),su=dot(s,u),sv=dot(s,v),D=uu*vv-uv*uv,U=su*vv-sv*uv,V=sv*uu-su*uv;if(U>=0&&V>=0&&U+V<=D)return true}return false}
function symbolic(M,p,d){let count=0,ties=0;for(let f of M.f){let a=M.v[f[0]],u=sub(M.v[f[1]],a),v=sub(M.v[f[2]],a),h=cross(d,v),s=sub(p,a),D=dot(u,h);if(!D)continue;
 let U=dot(s,h),vc=cross(u,d),tc=cross(u,v),V=dot(s,vc),T=dot(s,tc);if(D<0){D=-D;U=-U;V=-V;T=-T;h=neg(h);vc=neg(vc);tc=neg(tc);}
 let W=D-U-V;if(U<0||V<0||W<0||T<0)continue;if(!U||!V||!W||!T)ties++;
 if(lex(U,h)>0&&lex(V,vc)>0&&lex(W,neg(add(h,vc)))>0&&lex(T,tc)>0)count++;
}return {inside:count%2,ties}}
function winding(M,p){let s=0;for(let f of M.f){let a=sub(M.v[f[0]],p),b=sub(M.v[f[1]],p),c=sub(M.v[f[2]],p),la=len(a),lb=len(b),lc=len(c);s+=2*Math.atan2(dot(a,cross(b,c)),la*lb*lc+dot(a,b)*lc+dot(b,c)*la+dot(c,a)*lb)}return Math.abs(s)/(4*Math.PI)}
// Boundary predicate separate from tie comparator, all small integer exact.
function check(M,o){let S=8,c=choose(M,random,o,S),result={name:M.name,o,certUnresolved:c.unresolved,faceMin:c.faceMin,edgeMin:c.edgeMin,queries:0,boundary:0,axisTies:0,chosenTies:0,axisChosenMismatch:0,windingMismatch:0,analyticMismatch:0,maxWindingIntegerError:0};
 for(let i=-1;i<=9;i++)for(let j=-1;j<=9;j++)for(let k=-1;k<=9;k++){let p=add(o,[S*i,S*j,S*k]);if(boundary(M,p)){result.boundary++;continue;}result.queries++;
  let a=symbolic(M,p,[1,0,0]),b=symbolic(M,p,c.d),w=winding(M,p);result.axisTies+=a.ties;result.chosenTies+=b.ties;if(a.inside!==b.inside)result.axisChosenMismatch++;if(a.inside!==+(w>.5))result.windingMismatch++;result.maxWindingIntegerError=Math.max(result.maxWindingIntegerError,Math.abs(w-Math.round(w)));if(M.convex&&a.inside!==insideConvex(M,p))result.analyticMismatch++;
 }return result;}
const result=[];for(let M of [mesh("axis-box",boxV,boxF),octa,torus(12,8,20,8)])for(let o of [[4,4,4],[3,5,1],[0,0,0]])result.push(check(M,o));
if(typeof console!=="undefined")console.log(JSON.stringify(result,null,2));
