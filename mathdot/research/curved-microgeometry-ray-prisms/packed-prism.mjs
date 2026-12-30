
const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,s)=>a.map(x=>x*s),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],unit=a=>mul(a,1/Math.sqrt(dot(a,a)));
const N=64, EPS=1e-10;
const midpoint=(a,b)=>[(a[0]+b[0])/2,(a[1]+b[1])/2];
let seed=162244;const rand=()=>((seed=Math.imul(seed,1664525)+1013904223|0)>>>0)/4294967296;
function surf(u,v,kind,patch){
 let a=(patch%4)*.34+(u-0.5)*.34,b=Math.floor(patch/4)*.34+(v-0.5)*.34;
 let env=Math.sin(Math.PI*u)*Math.sin(Math.PI*v)*Math.sin(Math.PI*(u+v));
 let hf=.014*Math.sin(2*Math.PI*(u*17+v*7))*Math.sin(2*Math.PI*v*13)*env;
 if(kind==="vault"){let t=(a-.4)*1.7;return [Math.sin(t)*1.8,b*1.5,Math.cos(t)*1.8+hf];}
 if(kind==="garment"){let t=(a-.4)*2.9;let rad=.76+.10*Math.cos(b*5)+.045*Math.sin(a*33+b*7)+hf;return [Math.sin(t)*rad,b*1.7,Math.cos(t)*rad];}
 if(kind==="fold"){let t=(a-.4)*2.9;let rad=.76+.10*Math.cos(b*5)+.045*Math.sin(a*33+b*7)+hf;return [Math.sin(t)*rad+.15*Math.sin(18*a)*env,b*1.7+.07*Math.cos(24*b)*env,Math.cos(t)*rad+.2*Math.sin(13*a+9*b)*env];}
 throw Error(kind)
}
function bounds(values){let lo=Infinity,hi=-Infinity;for(let x of values){lo=Math.min(lo,x);hi=Math.max(hi,x);}return [lo-EPS,hi+EPS];}
function frame(a,b,c){let x=unit(sub(b,a)),z=unit(cross(sub(b,a),sub(c,a))),y=cross(z,x);return [x,y,z]}
function chart(p,a,fr){return fr.map(d=>dot(sub(p,a),d))}
function make(kind,patch){
 const verts=new Map(); function P(ij){let key=ij.join(',');if(!verts.has(key))verts.set(key,surf(ij[0]/N,ij[1]/N,kind,patch));return verts.get(key)}
 const leafs=[];let rootFr=frame(P([0,0]),P([N,0]),P([0,N])),origin=P([0,0]);
 // Root shared (x,y,z) physically orthonormal. At node compute affine barycentric expression on x,y, and tilted height slab. 
 const rootB=chart(P([N,0]),origin,rootFr),rootC=chart(P([0,N]),origin,rootFr),rootDet=rootB[0]*rootC[1]-rootB[1]*rootC[0],rootU=[rootC[1]/rootDet,-rootC[0]/rootDet,0],rootV=[-rootB[1]/rootDet,rootB[0]/rootDet,0],rootS=add(rootU,rootV),sharedDirs=[rootU,rootV,rootS];
 function build(A,B,C){
  let p=[P(A),P(B),P(C)],loc=p.map(q=>chart(q,origin,rootFr)),[a,b,c]=loc;
  let ux=b[0]-a[0],uy=b[1]-a[1],vx=c[0]-a[0],vy=c[1]-a[1],det=ux*vy-uy*vx;
  let normal=frame(...p);let children=[],all;
  if(Math.max(...A.map((x,i)=>Math.abs(x-B[i])),...B.map((x,i)=>Math.abs(x-C[i])),...C.map((x,i)=>Math.abs(x-A[i])))===1){all=p;leafs.push(p);}
  else{let ab=midpoint(A,B),bc=midpoint(B,C),ca=midpoint(C,A);children=[[A,ab,ca],[ab,B,bc],[ca,bc,C],[ab,bc,ca]].map(x=>build(...x));all=children.flatMap(x=>x.all)}
  let aa=[0,1,2].map(i=>bounds(all.map(q=>q[i])));
  let ob=normal.map(d=>bounds(all.map(q=>dot(sub(q,p[0]),d))));
  let prism=null;
  if(Math.abs(det)>1e-13){
   let U=[vy/det,-vx/det,0],V=[-uy/det,ux/det,0],S=add(U,V);
   let W=sub([0,0,1],add(mul(U,b[2]-a[2]),mul(V,c[2]-a[2])));
   let dirs=[U,V,S,W],ranges=dirs.map(d=>bounds(all.map(q=>dot(sub(chart(q,origin,rootFr),a),d))));
   // Three coordinate strips u,v,u+v plus residual height, 8 planes, can drop redundant sided inequalities if stable but not done.
   prism={dirs,ranges,anchor:a};
  }
  let shared=null;if(prism){let W=prism.dirs[3];shared={W,ranges:[...sharedDirs.map(d=>bounds(all.map(q=>dot(chart(q,origin,rootFr),d)))),bounds(all.map(q=>dot(chart(q,origin,rootFr),W))) ]};}return {p,aa,ob,normal,prism,shared,children,all}
 }
 let root=build([0,0],[N,0],[0,N]);
 const rootRanges=sharedDirs.map(d=>bounds(root.all.map(q=>dot(chart(q,origin,rootFr),d))));
 const radius=Math.max(...root.all.map(q=>Math.sqrt(dot(sub(q,origin),sub(q,origin)))))+1e-8;
 const enc=(pair,range)=>{let step=(range[1]-range[0])/65535;
  let a=Math.max(0,Math.floor((pair[0]-range[0])/step)),b=Math.min(65535,Math.ceil((pair[1]-range[0])/step));
  let d=[range[0]+a*step-1e-12,range[0]+b*step+1e-12];if(d[0]>pair[0]||d[1]<pair[1])throw Error("not outward");return d};
 function pack(n){
  if(n.shared){let W=unit(n.shared.W).map(Math.fround),nn=Math.sqrt(dot(W,W));let span=[-radius*nn-1e-8,radius*nn+1e-8];
   let pair=bounds(n.all.map(q=>dot(chart(q,origin,rootFr),W)));
   n.qshared={W,ranges:[...n.shared.ranges.slice(0,3).map((p,i)=>enc(p,rootRanges[i])),enc(pair,span)]}}
  n.children.forEach(pack)
 }pack(root);
 return {root,leafs,rootFr,origin,kind,patch,sharedDirs};
}
function tri(o,d,p){let e1=sub(p[1],p[0]),e2=sub(p[2],p[0]),h=cross(d,e2),a=dot(e1,h);if(Math.abs(a)<1e-14)return Infinity;let f=1/a,s=sub(o,p[0]),u=f*dot(s,h);if(u < -1e-10||u>1+1e-10)return Infinity;let q=cross(s,e1),v=f*dot(d,q);if(v < -1e-10||u+v>1+1e-10)return Infinity;let t=f*dot(e2,q);return t>0?t:Infinity}
function clip(t,ov,dv,lo,hi){if(Math.abs(dv)<1e-15)return ov>=lo&&ov<=hi?t:null;let a=(lo-ov)/dv,b=(hi-ov)/dv;if(a>b)[a,b]=[b,a];let x=Math.max(t[0],a),y=Math.min(t[1],b);return x<=y?[x,y]:null}
function trace(mesh,o,d,mode,cap=Infinity){
 let stats={nodes:0,slabs:0,tri:0,leaf:0,prismRefuse:0};let best=cap;let hitNormal=null;
 const oc=chart(o,mesh.origin,mesh.rootFr),dc=mesh.rootFr.map(a=>dot(d,a));
 let os=mesh.sharedDirs.map(a=>dot(oc,a)),ds=mesh.sharedDirs.map(a=>dot(dc,a));
 function bound(n,interval){
  let t=interval;stats.nodes++;
  if(mode==="aabb" || !n.prism&&(mode==="prism"||mode==="shared"||mode==="qshared")) {if(mode==="prism")stats.prismRefuse++;for(let j=0;j<3;j++){stats.slabs++;t=clip(t,o[j],d[j],...n.aa[j]);if(!t)return null}}
  else if(mode==="obb"){for(let j=0;j<3;j++){stats.slabs++;let f=n.normal[j];t=clip(t,dot(sub(o,n.p[0]),f),dot(d,f),...n.ob[j]);if(!t)return null}}
  else if(mode==="shared"||mode==="qshared"){let p=mode==="shared"?n.shared:n.qshared;stats.slabs++;t=clip(t,dot(oc,p.W),dot(dc,p.W),...p.ranges[3]);if(!t)return null;for(let j of [0,1,2]){stats.slabs++;t=clip(t,os[j],ds[j],...p.ranges[j]);if(!t)return null}}
  else{let p=n.prism;
   // residual first could reduce number of slab tests, then triangular barycentric strips.
   for(let j of [3,0,1,2]){stats.slabs++;t=clip(t,dot(sub(oc,p.anchor),p.dirs[j]),dot(dc,p.dirs[j]),...p.ranges[j]);if(!t)return null}}
  return t;
 }
 function visit(n,t){if(t[0]>best)return;if(!n.children.length){stats.tri++;let z=tri(o,d,n.p);if(z<best){best=z;hitNormal=unit(cross(sub(n.p[1],n.p[0]),sub(n.p[2],n.p[0])));stats.leaf++}return}
  let cand=[];for(let ch of n.children){let c=bound(ch,[t[0],Math.min(t[1],best)]);if(c)cand.push([ch,c]);}
  cand.sort((a,b)=>a[1][0]-b[1][0]);for(let [ch,c] of cand)visit(ch,c);
 }
 let t=bound(mesh.root,[0,best]);if(t)visit(mesh.root,t);return {best,hitNormal,stats};
}
function run(){
 let result=[];
 for(const kind of ["vault","garment","fold"]){
  let meshes=Array.from({length:8},(_,i)=>make(kind,i));
  for(let theta of [0,.65,1.20]){
   let o=[3*Math.sin(theta),.45,3*Math.cos(theta)],target=[0,.45,.8],forward=unit(sub(target,o)),right=unit(cross(forward,[0,1,0])),up=cross(right,forward);
   let stats=Object.fromEntries(["aabb","obb","prism","shared","qshared"].map(m=>[m,{nodes:0,slabs:0,tri:0,leaf:0,prismRefuse:0,miss:0,maxDepthError:0,maxNormalErr:0}]));
   let hits=0,total=0; // exact brute force every 4th ray + cross all modes on full grid
   for(let y=0;y<26;y++)for(let x=0;x<40;x++){
    let d=unit(add(forward,add(mul(right,(x+.371-20)/40*.82),mul(up,(y+.531-13)/26*.54))));
    let r={};for(let mode of Object.keys(stats)){r[mode]={best:Infinity,hitNormal:null};for(let me of meshes){let z=trace(me,o,d,mode,r[mode].best);for(let k of ["nodes","slabs","tri","leaf","prismRefuse"])stats[mode][k]+=z.stats[k];if(z.best<r[mode].best)r[mode]=z;}}
    let ref=r.aabb.best,normal=r.aabb.hitNormal;
    if(x%41===0&&y%31===0){let exact=Infinity,nn=null;for(let me of meshes)for(let p of me.leafs){let t=tri(o,d,p);if(t<exact){exact=t;nn=unit(cross(sub(p[1],p[0]),sub(p[2],p[0])));}}if(exact!==ref&&Math.abs(exact-ref)>1e-8)throw Error("reference mismatch "+kind);total++;}
    if(Number.isFinite(ref))hits++;
    for(let mode of Object.keys(stats)){let z=r[mode].best;if(Number.isFinite(z)!==Number.isFinite(ref))stats[mode].miss++;else if(Number.isFinite(z)){stats[mode].maxDepthError=Math.max(stats[mode].maxDepthError,Math.abs(z-ref));stats[mode].maxNormalErr=Math.max(stats[mode].maxNormalErr,Math.sqrt(dot(sub(r[mode].hitNormal,normal),sub(r[mode].hitNormal,normal))));}}
   }
   result.push({kind,theta,rays:1040,hits,brute:total,stats});
  }
 }
 return result;
}
console.log(JSON.stringify(run()));
