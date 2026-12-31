// Original static opaque quad projection and draw-order CPU falsifier. node study.mjs
const W=160,H=112,F=105;
let seed=123456789;const rnd=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const mean=a=>a.reduce((s,x)=>s+x,0)/a.length,median=a=>[...a].sort((x,y)=>x-y)[Math.floor(a.length/2)];
function scene(name){
 seed=13917+name.charCodeAt(0);const o=[];let id=0;
 function rect(cx,cy,w,h,z,g){
  z+=id*1e-5;let xs=[cx-w/2,cx+w/2],ys=[cy-h/2,cy+h/2];let corners=[[xs[0],ys[0]],[xs[1],ys[0]],[xs[1],ys[1]],[xs[0],ys[1]]].map(([u,v])=>[(u-.5)*W*z/F,(.5-v)*H*z/F,z]);
  o.push({id:id++,shader:Math.floor(g/4),material:g,geometry:id%3,center:[(cx-.5)*W*z/F,(.5-cy)*H*z/F,z],corners});
 }
 if(name==="corridor"){
  for(let k=0;k<18;k++)rect(.5,.5,.95,.92,8+k*1.6,k%16);
  for(let k=0;k<90;k++)rect(rnd(),rnd(),.045+rnd()*.30,.12+rnd()*.6,3+rnd()*35,k%16);
 }else if(name==="courtyard"){
  for(let k=0;k<95;k++)rect(rnd(),rnd(),.02+rnd()*.13,.025+rnd()*.14,3+rnd()*55,k%16);
 }else if(name==="market"){
  for(let k=0;k<145;k++)rect(rnd(),rnd(),.05+rnd()*.42,.06+rnd()*.42,2+rnd()*50,k%20);
 }else{
  // Near tiny draw in every material bucket; larger distant panels compete for group order.
  for(let k=0;k<16;k++){
   rect(rnd(),rnd(),.018,.024,2+k*.13,k);
   rect(.5+(rnd()-.5)*.25,.5+(rnd()-.5)*.25,.65+rnd()*.3,.65+rnd()*.3,8+(15-k)*2,k);
   for(let j=0;j<4;j++)rect(rnd(),rnd(),.09+rnd()*.25,.09+rnd()*.25,4+rnd()*42,k);
  }
 }
 return o;
}
function project(o,cam){
 const [tx,ty,yaw]=cam,co=Math.cos(yaw),si=Math.sin(yaw);
 function tr(p){let x=p[0]-tx,y=p[1]-ty,z=p[2],a=co*x-si*z,b=si*x+co*z;return [W/2+F*a/b,H/2-F*y/b,b];}
 let v=o.corners.map(tr);if(v.some(x=>x[2]<=.1))return null;
 let bb=[Math.min(...v.map(x=>x[0])),Math.min(...v.map(x=>x[1])),Math.max(...v.map(x=>x[0])),Math.max(...v.map(x=>x[1]))];
 if(bb[2]<0||bb[3]<0||bb[0]>W||bb[1]>H)return null;
 const near=Math.min(...v.map(x=>x[2])),far=Math.max(...v.map(x=>x[2])),depth=Math.hypot(o.center[0]-tx,o.center[1]-ty,o.center[2]);
 return {...o,v,bb,near,far,depth,layer:Math.min(15,Math.max(0,Math.floor(depth*16/100)))};
}
const cross=(a,b,p)=>(b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]);
function invz(a,b,c,x,y){
 let p=[x,y],area=cross(a,b,c),u=cross(b,c,p)/area,v=cross(c,a,p)/area,w=1-u-v;
 if(Math.min(u,v,w)<-1e-11)return null;
 return u/a[2]+v/b[2]+w/c[2];
}
function hit(o,x,y){let [a,b,c,d]=o.v,z=invz(a,b,c,x,y);if(z===null)z=invz(a,c,d,x,y);return z===null?null:1/z;}
function inside(o,x,y){let p=[x,y],s=o.v.map((a,i)=>cross(a,o.v[(i+1)%4],p));return s.every(z=>z>1e-9)||s.every(z=>z< -1e-9);}
function raster(o){
 let pixels=[],depths=[];for(let y=clamp(Math.floor(o.bb[1]),0,H-1);y<=clamp(Math.ceil(o.bb[3]),0,H-1);y++)for(let x=clamp(Math.floor(o.bb[0]),0,W-1);x<=clamp(Math.ceil(o.bb[2]),0,W-1);x++){let z=hit(o,x+.5,y+.5);if(z!==null){pixels.push(y*W+x);depths.push(z);}}
 return {...o,pixels,depths};
}
const nativeCmp=(a,b)=>a.shader-b.shader||a.material-b.material||a.geometry-b.geometry||a.layer-b.layer||a.id-b.id;
function batches(order){
 let shader=0,material=0,geometry=0,repeats=0,last=null;
 for(let a of order){if(!last||a.shader!==last.shader)shader++;if(!last||a.material!==last.material)material++;if(!last||a.material!==last.material||a.geometry!==last.geometry)geometry++;if(!last||a.shader!==last.shader||a.material!==last.material||a.geometry!==last.geometry||a.layer!==last.layer)repeats++;last=a;}
 return{shader,material,geometry,repeat_runs:repeats};
}
function render(order){
 let z=new Float64Array(W*H).fill(Infinity),owner=new Int32Array(W*H).fill(-1),writes=0,total=0;
 for(let a of order){total+=a.pixels.length;for(let i=0;i<a.pixels.length;i++){let p=a.pixels[i],v=a.depths[i];if(v<=z[p]){writes++;z[p]=v;owner[p]=a.id;}}}
 return{z,owner,writes,total,visible:owner.reduce((s,a)=>s+Number(a>=0),0),...batches(order)};
}
function verifyColor(order,ref){
 let writes=0,owner=new Int32Array(W*H).fill(-1);
 for(let a of order)for(let i=0;i<a.pixels.length;i++){let p=a.pixels[i];if(a.depths[i]===ref.z[p]){writes++;owner[p]=a.id;}}
 return{writes,wrong:owner.reduce((s,a,i)=>s+Number(a!==ref.owner[i]),0)};
}
function tileMeta(groups,T){
 let X=Math.ceil(W/T),Y=Math.ceil(H/T),N=X*Y,check=0,viol=0,metadataChecks=0;
 for(let g of groups){g.full=new Float64Array(N).fill(Infinity);g.outer=new Float64Array(N).fill(Infinity);g.count=new Uint16Array(N);
  for(let a of g.a)for(let ty=0;ty<Y;ty++)for(let tx=0;tx<X;tx++){metadataChecks++;let l=tx*T,t=ty*T,r=Math.min(W,l+T),b=Math.min(H,t+T),k=ty*X+tx;if(a.bb[0]>=r||a.bb[2]<=l||a.bb[1]>=b||a.bb[3]<=t)continue;
   g.outer[k]=Math.min(g.outer[k],a.near);g.count[k]++;
   if([[l,t],[r,t],[r,b],[l,b]].every(([x,y])=>inside(a,x,y)))g.full[k]=Math.min(g.full[k],a.far);
  }
  // Independent actual raster sample support and depth validation for all claimed tiles.
  let nearest=new Float64Array(W*H).fill(Infinity);
  for(let a of g.a)for(let i=0;i<a.pixels.length;i++){let p=a.pixels[i],x=p%W,y=Math.floor(p/W),k=Math.floor(y/T)*X+Math.floor(x/T),d=a.depths[i];nearest[p]=Math.min(nearest[p],d);check++;if(!(g.count[k]>0&&g.outer[k]<=d+1e-8))viol++;}
  for(let ty=0;ty<Y;ty++)for(let tx=0;tx<X;tx++){let k=ty*X+tx;if(!Number.isFinite(g.full[k]))continue;for(let y=ty*T;y<Math.min(H,(ty+1)*T);y++)for(let x=tx*T;x<Math.min(W,(tx+1)*T);x++){check++;if(!(nearest[y*W+x]<=g.full[k]+1e-8))viol++;}}
 }
 const edge=groups.map((a,i)=>groups.map((b,j)=>{if(i===j)return 0;let benefit=0;for(let k=0;k<N;k++)if(Number.isFinite(a.full[k])&&a.full[k]+1e-7<b.outer[k]&&b.count[k]>0){let tx=k%X,ty=Math.floor(k/X);benefit+=b.count[k]*Math.min(T,W-tx*T)*Math.min(T,H-ty*T);}return benefit;}));
 return{edge,check,viol,metadataChecks,pairChecks:groups.length*(groups.length-1)*N};
}
function schedule(groups,edge,withinShader){
 let remain=groups.map((_,i)=>i),out=[];
 while(remain.length){let eligible=withinShader?remain.filter(i=>groups[i].shader===groups[remain[0]].shader):remain;let score=i=>eligible.reduce((sum,j)=>sum+edge[i][j]-edge[j][i],0);
  let best=eligible[0],bestscore=score(best);for(let i of eligible){let s=score(i);if(s>bestscore){best=i;bestscore=s;}}
  out.push(groups[best]);remain=remain.filter(i=>i!==best);
 }return out.flatMap(g=>g.a);
}
const cameras=[[0,0,0],[.5,.15,.08],[-.7,-.1,-.11],[1,.25,.16],[-1.1,.2,-.18]];
let results=[];
for(let name of ["corridor","courtyard","market","adversarial"])for(let cam of cameras){
 let a=scene(name).map(o=>project(o,cam)).filter(Boolean).map(raster).filter(o=>o.pixels.length).sort(nativeCmp);
 let groups=[];for(let item of a){let g=groups[groups.length-1];if(!g||g.material!==item.material){g={shader:item.shader,material:item.material,a:[]};groups.push(g);}g.a.push(item);}
 let ref=render(a),base={scene:name,camera:cam,draws:a.length,groups:groups.length,visible:ref.visible,total_covered:ref.total};
 const methods={native:a,depthCenter:[...a].sort((x,y)=>x.depth-y.depth||nativeCmp(x,y)),depthNear:[...a].sort((x,y)=>x.near-y.near||nativeCmp(x,y)),groupMin:[...groups].sort((x,y)=>Math.min(...x.a.map(o=>o.near))-Math.min(...y.a.map(o=>o.near))).flatMap(g=>g.a),groupMedian:[...groups].sort((x,y)=>median(x.a.map(o=>o.depth))-median(y.a.map(o=>o.depth))).flatMap(g=>g.a)};
 for(let T of [8,16]){let m=tileMeta(groups,T);base["meta"+T]={checks:m.check,viol:m.viol,metadataChecks:m.metadataChecks,pairChecks:m.pairChecks};methods["coverage"+T]=schedule(groups,m.edge,false);methods["shaderCoverage"+T]=schedule(groups,m.edge,true);}
 base.methods={};for(let [name,order] of Object.entries(methods)){
  let r=render(order),col=verifyColor(order,ref);
  base.methods[name]={depth_pass_writes:r.writes,no_prepass_passed_samples:r.writes,prepass_color_passed_samples:col.writes,owner_mismatch:r.owner.reduce((s,a,i)=>s+Number(a!==ref.owner[i]),0),prepass_color_owner_mismatch:col.wrong,shader:r.shader,material:r.material,geometry:r.geometry,repeat_runs:r.repeat_runs};
 }results.push(base);
}
// Explicit depth tie negative control: two coplanar different materials, depth compare <=/equal, last wins.
// A distant D24 reverse-depth quantization example: distinct world depth can become same stored depth.
const d24=z=>Math.round((.1/z)*((1<<24)-1));
function tieOwner(order,quant){let best=-Infinity;for(let o of order)best=Math.max(best,quant(o.z));let color=null,writes=0;for(let o of order)if(quant(o.z)===best){color=o.id;writes++;}return{color,writes,best};}
let coplanar=[{id:"A",z:10},{id:"B",z:10}],nearTie=[{id:"A",z:100},{id:"B",z:100.0001}];
const negative={coplanar_native:tieOwner(coplanar,z=>.1/z),coplanar_reordered:tieOwner([...coplanar].reverse(),z=>.1/z),d24_distinct_depth_native:tieOwner(nearTie,d24),d24_distinct_depth_reordered:tieOwner([...nearTie].reverse(),d24),unquantized_distinct_native:tieOwner(nearTie,z=>.1/z),unquantized_distinct_reordered:tieOwner([...nearTie].reverse(),z=>.1/z),strict_depth_order_required:true};
console.log(JSON.stringify({results,negative},null,2));
