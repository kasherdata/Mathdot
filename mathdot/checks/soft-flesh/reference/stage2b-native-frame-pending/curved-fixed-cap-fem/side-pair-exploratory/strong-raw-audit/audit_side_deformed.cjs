// Independent exact deformed-surface checker for pinned N4 structured pad (512 triangles).
// Usage: node deformed_exact_audit.cjs base.json frames.json
// base = exact previous exporter structured(4,104); frames = [{label, positions:[[x,y,z],...]}, ...].
// Optional --controls runs synthetic negative controls. No dynamics, tuning, smoothing.
// All calculations use represented IEEE-754 binary64 values, exact dyadic integers.
const assert=(p,s)=>{if(!p)throw Error(s)},dv=new DataView(new ArrayBuffer(8));
function unpack(x){assert(Number.isFinite(x),"nonfinite coordinate");dv.setFloat64(0,x,false);let b=dv.getBigUint64(0,false),e=Number((b>>52n)&2047n),m=b&((1n<<52n)-1n);return {m:(b>>63n?-1n:1n)*(e?m+(1n<<52n):m),e:e?e-1075:-1074}}
function integers(v){let u=v.map(a=>{assert(a.length===3,"position width");return a.map(unpack)});let e=Infinity;for(let a of u)for(let x of a)if(x.m!==0n)e=Math.min(e,x.e);assert(Number.isFinite(e),"zero cloud");return u.map(a=>a.map(x=>x.m===0n?0n:x.m<<BigInt(x.e-e)))}
const sub=(a,b)=>a.map((x,i)=>x-b[i]),add=(a,b)=>a.map((x,i)=>x+b[i]),mul=(a,s)=>a.map(x=>x*s),dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],zero=a=>a.every(x=>x===0n);
const orientation=(a,b,c,d)=>dot(sub(b,a),cross(sub(c,a),sub(d,a))),normal=t=>cross(sub(t[1],t[0]),sub(t[2],t[0]));
function rational(n,d=1n){assert(d!==0n,"zero denominator");return d<0n?{n:mul(n,-1n),d:-d}:{n,d}}
function fromVertex(v){return rational(v)}
function samePoint(p,v){return zero(sub(p.n,mul(v,p.d)))}
function withinSegment(p,a,b){let u=sub(p.n,mul(a,p.d)),w=sub(b,a);return zero(cross(u,w))&&dot(u,w)>=0n&&dot(u,w)<=p.d*dot(w,w)}
function withinTriangle(p,t,n){let q=sub(p.n,mul(t[0],p.d));if(dot(q,n)!==0n)return false;for(let i=0;i<3;i++)if(dot(cross(sub(t[(i+1)%3],t[i]),sub(p.n,mul(t[i],p.d))),n)<0n)return false;return true}
const cross2=(a,b)=>a[0]*b[1]-a[1]*b[0];
function projected(v,drop){return v.filter((_,i)=>i!==drop)}
// Exact intersection vertices: contained input vertices + proper segment-plane
// intersections in each direction; coplanar edge crossings in a nondegenerate
// 2D projection. Collinear overlaps contribute their endpoints via containment.
// Intersection is convex; these enumerate every extreme point, including
// single-point contacts and all endpoints of coincident intersection segments.
function extremePoints(A,B,na,nb){
 let out=[];
 for(let v of A){let p=fromVertex(v);if(withinTriangle(p,B,nb))out.push(p)}
 for(let v of B){let p=fromVertex(v);if(withinTriangle(p,A,na))out.push(p)}
 let parallel=zero(cross(na,nb));
 if(!parallel){
  function edgesToPlane(X,Y,ny){for(let i=0;i<3;i++){let a=X[i],b=X[(i+1)%3],d0=dot(sub(a,Y[0]),ny),d1=dot(sub(b,Y[0]),ny);if((d0<0n&&d1>0n)||(d0>0n&&d1<0n)){let p=rational(sub(mul(a,d1),mul(b,d0)),d1-d0);if(withinTriangle(p,Y,ny))out.push(p)}}}
  edgesToPlane(A,B,nb);edgesToPlane(B,A,na);
 }else if(dot(sub(B[0],A[0]),na)===0n){
  let drop=na.findIndex(x=>x!==0n);assert(drop>=0,"zero normal");
  for(let i=0;i<3;i++)for(let j=0;j<3;j++){
   let a=A[i],b=A[(i+1)%3],c=B[j],d=B[(j+1)%3],u=projected(sub(b,a),drop),v=projected(sub(d,c),drop),delta=projected(sub(c,a),drop),den=cross2(u,v);
   if(den===0n)continue;let s=cross2(delta,v),t=cross2(delta,u);
   if(den<0n){den=-den;s=-s;t=-t}
   if(s>=0n&&s<=den&&t>=0n&&t<=den)out.push(rational(add(mul(a,den),mul(sub(b,a),s)),den))
  }
 }
 return out;
}
function pair(ex,fa,fb){let ids=fa.filter(i=>fb.includes(i));assert(ids.length<3,"duplicate face");let A=fa.map(i=>ex[i]),B=fb.map(i=>ex[i]),na=normal(A),nb=normal(B);assert(!zero(na)&&!zero(nb),"degenerate triangle");let points=extremePoints(A,B,na,nb);
 let permitted=p=>ids.length===1?samePoint(p,ex[ids[0]]):ids.length===2?withinSegment(p,ex[ids[0]],ex[ids[1]]):false;
 if(ids.length)assert(points.length>0,"missing required common simplex");
 return !points.some(p=>!permitted(p));
}
function box(v,f){let p=f.map(i=>v[i]);return {lo:[0,1,2].map(k=>Math.min(...p.map(a=>a[k]))),hi:[0,1,2].map(k=>Math.max(...p.map(a=>a[k])))}}
function separated(a,b){return [0,1,2].some(k=>a.hi[k]<b.lo[k]||b.hi[k]<a.lo[k])}
function controls(){
 let checks=0;
 function c(label,points,a,b,want){let got=pair(integers(points),a,b);assert(got===want,label+" got "+got);checks++}
 let A=[[0,0,0],[2,0,0],[0,2,0]];
 c("disjoint",A.concat([[3,0,0],[4,0,0],[3,1,0]]),[0,1,2],[3,4,5],true);
 c("nonincident coplanar interior overlap",A.concat([[.2,.2,0],[1,.2,0],[.2,1,0]]),[0,1,2],[3,4,5],false);
 c("nonincident coplanar edge crossings no vertices inside",A.concat([[1,-1,0],[2,1,0],[-1,1,0]]),[0,1,2],[3,4,5],false);
 c("nonincident tangent point",A.concat([[.5,.5,0],[.5,.5,1],[1,.5,1]]),[0,1,2],[3,4,5],false);
 c("nonincident tangent edge",A.concat([[.2,.2,0],[1,.2,0],[.2,.2,1]]),[0,1,2],[3,4,5],false);
 c("nonincident transverse crossing",A.concat([[.5,.5,-1],[.5,.5,1],[1,.5,1]]),[0,1,2],[3,4,5],false);
 c("coincident geometric vertices with different IDs",A.concat([[0,0,0],[-1,0,0],[0,-1,0]]),[0,1,2],[3,4,5],false);
 c("incident shared edge valid",A.concat([[0,-1,0]]),[0,1,2],[1,0,3],true);
 c("incident shared edge angled valid",A.concat([[0,0,1]]),[0,1,2],[1,0,3],true);
 c("incident shared edge invalid overlap",A.concat([[.5,.5,0]]),[0,1,2],[1,0,3],false);
 c("incident shared vertex only valid",A.concat([[-1,0,0],[0,-1,0]]),[0,1,2],[0,3,4],true);
 c("incident shared vertex extra overlap",A.concat([[1,1,0],[-1,1,0]]),[0,1,2],[0,3,4],false);
 c("incident shared vertex plus transverse crossing",A.concat([[1,1,-1],[1,1,1]]),[0,1,2],[0,3,4],false);
 // Parallel, distinct representable planes must not become false tangency.
 c("one subnormal separation",A.concat([[0,0,Number.MIN_VALUE],[2,0,Number.MIN_VALUE],[0,2,Number.MIN_VALUE]]),[0,1,2],[3,4,5],true);
 return {controls:checks,all_pass:true}
}
function faceKey(f){return f.slice().sort((a,b)=>a-b).join("/")}
function orientSign(f){let p=0;for(let i=0;i<3;i++)for(let j=i+1;j<3;j++)p+=f[i]>f[j];return p%2?-1:1}
function tetFaces([a,b,c,d]){return [[b,c,d],[a,d,c],[a,b,d],[a,c,b]]}
function baseTopology(base){
 assert(base.summary.N===4&&base.v.length===405&&base.boundary.length===512&&base.tets.length===1536&&base.cap.length===81,"exact N4 size gate");
 assert(base.summary.boundary_topological_certificate===true&&base.summary.exact_volume_closed===true,"previous exact oracle required");
 let inc=new Map;for(let t of base.tets){assert(t.length===4&&new Set(t).size===4&&t.every(i=>Number.isInteger(i)&&i>=0&&i<base.v.length),"tet topology");for(let f of tetFaces(t)){let k=faceKey(f),old=inc.get(k)||{count:0,sign:0};old.count++;old.sign+=orientSign(f);inc.set(k,old)}}
 let outer=new Map;for(let [k,o] of inc){if(o.count===1)outer.set(k,o.sign);else assert(o.count===2&&o.sign===0,"invalid oriented interior pairing")}
 assert(outer.size===base.boundary.length,"boundary count");
 for(let f of base.boundary){let k=faceKey(f);assert(outer.get(k)===orientSign(f),"boundary identity/winding");outer.delete(k)}
 assert(outer.size===0,"missing boundary");
 // Source topology/input identity must be pinned by caller (CLI hashes below).
}
function frameAudit(base,pos,label){
 assert(Array.isArray(pos)&&pos.length===base.v.length,"all vertex positions mandatory");
 for(let i of base.cap){assert(pos[i][2]===base.v[i][2],"cap normal moved");assert(Math.abs(pos[i][0]-base.v[i][0])<=1.10*.065&&Math.abs(pos[i][1]-base.v[i][1])<=1.10*.065,"cap per-axis slip exceeded");}
 let ex=integers(pos),tetVolume=0n;for(let t of base.tets){let D=orientation(...t.map(i=>ex[i]));assert(D>0n,"nonpositive represented tetra orientation");tetVolume+=D}
 let boundaryVolume=0n;for(let f of base.boundary){let t=f.map(i=>ex[i]);assert(!zero(normal(t)),"degenerate boundary triangle");boundaryVolume+=dot(t[0],cross(t[1],t[2]))}
 assert(tetVolume===boundaryVolume,"exact deformed volume closure mismatch");
 let boxes=base.boundary.map(f=>box(pos,f)),pruned=0,examined=0,adjacent=0;
 for(let i=0;i<base.boundary.length;i++)for(let j=i+1;j<base.boundary.length;j++){
  if(separated(boxes[i],boxes[j])){pruned++;continue}
  examined++;let fa=base.boundary[i],fb=base.boundary[j];if(fa.some(x=>fb.includes(x)))adjacent++;
  assert(pair(ex,fa,fb),"surface intersection beyond shared simplex "+label+" "+i+"/"+j)
 }
 assert(pruned+examined===512*511/2,"pair denominator");
 return {label,tets:1536,boundary_faces:512,pruned,exact_pairs:examined,adjacent_exact_pairs:adjacent,exact_positive_tets:true,exact_volume_closed:true,embedded_boundary:true,global_pl_injective_by_Lipman_Theorem1:true};
}
function run(base,frames){
 baseTopology(base);assert(Array.isArray(frames)&&frames.length>0&&frames.length<=1000,"bounded frame count");
 let results=[],labels=new Set;for(let row of frames){assert(typeof row.label==="string"&&!labels.has(row.label),"unique frame labels");labels.add(row.label);results.push(frameAudit(base,row.positions,row.label))}
 return {mode:"represented_geometry_only",controls:controls(),frames:results,limits:["Only sampled frame states, no continuous swept collision or physics validity","Solver input and output fixture hashes must match expected provenance, no tuning/no shape modification","Global PL injectivity by orientation-preserving nondegenerate map of original compact manifold with bijective boundary (Lipman Theorem 1, https://epubs.siam.org/doi/10.1137/130939754)"]};
}
if(typeof process!=="undefined"){const fs=require("node:fs"),crypto=require("node:crypto"),args=process.argv.slice(2);if(args[0]==="--controls")console.log(JSON.stringify(controls()));else{assert(args.length===4,"expected base.json frames.json expected_base_sha256 expected_frames_sha256");let a=fs.readFileSync(args[0]),b=fs.readFileSync(args[1]),ha=crypto.createHash("sha256").update(a).digest("hex"),hb=crypto.createHash("sha256").update(b).digest("hex");assert(ha===args[2]&&hb===args[3],"input SHA mismatch");console.log(JSON.stringify({...run(JSON.parse(a),JSON.parse(b)),base_sha256:ha,frames_sha256:hb},null,2))}}
