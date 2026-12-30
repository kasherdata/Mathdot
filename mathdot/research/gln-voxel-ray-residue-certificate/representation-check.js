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

function faceCert(M,o,S){let misses=0,min=Infinity;for(let f of M.f){let a=M.v[f[0]],n=cross(sub(M.v[f[1]],a),sub(M.v[f[2]],a)),g=gcd3(n),m=g*S,r=mod(dot(n,sub(a,o)),m),delta=Math.min(r,m-r);if(!delta)misses++;else min=Math.min(min,delta/len(n))}return {misses,min:min===Infinity?0:min}}
const buf=new ArrayBuffer(4),dv=new DataView(buf);
function dyad(x){dv.setFloat32(0,x);let b=dv.getUint32(0),sg=b>>>31?-1n:1n,e=(b>>>23)&255,m=BigInt(b&0x7fffff);if(e===255)throw Error("nonfinite");return e===0?[sg*m,-149]:[sg*(m+(1n<<23n)),e-150]}
const gcdB=(a,b)=>{if(a<0n)a=-a;if(b<0n)b=-b;while(b){let t=a%b;a=b;b=t}return a};
const dotB=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0n);
function modB(a,m){return (a%m+m)%m}
function dyadscaled(xs){let p=xs.map(dyad),e=Math.min(...p.map(x=>x[1]));return {e,x:p.map(([m,k])=>m<<BigInt(k-e))}}
let exact=0,collision=0,mismatch=0;for(let k=0;k<4000;k++){let shift=(k%2?1:-1)*2**(k%25),s=2**(-(k%16)),a=Math.floor(32*rnd()),b=a+1+Math.floor(32*rnd()),o=Math.floor(32*rnd());let vals=[a,b,o].map(x=>Math.fround(shift+s*x));if(vals[0]===vals[1]){collision++;continue}let z=dyadscaled(vals),X=z.x;for(let i=0;i<3;i++){if(Number(X[i])*2**z.e!==vals[i])mismatch++;exact++;}if(vals.every((x,i)=>x===shift+s*[a,b,o][i])){let r=dyadscaled([s,...vals]);let [S,A,B,O]=r.x;let aa=BigInt(a),bb=BigInt(b),oo=BigInt(o);let m=8n*gcdB(B-A,S*0n+S);if(m&&modB(A-O,m)!==modB(aa-oo,8n)*S)mismatch++;}}
let meshes=[mesh("axis-box",boxV,boxF),mesh("sheared-box",boxV.map(([x,y,z])=>[x+Math.round(y/4),y+Math.round(z/8),z]),boxF),tetra,octa,torus(12,8,20,8),torus(24,12,20,8)];
const result={exact,collision,mismatch,face:[]};for(let M of meshes)for(let o of [[4,4,4],[3,5,1],[0,0,0]])result.face.push({name:M.name,o,...faceCert(M,o,8)});
if(typeof console!=="undefined")console.log(JSON.stringify(result,null,2));
