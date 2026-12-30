// Synthetic bounded chart comparison; no engine or GPU execution.
const F=Math.fround, V=new DataView(new ArrayBuffer(4));
function exactF(x){V.setFloat32(0,x);let b=V.getUint32(0),e=(b>>>23)&255,m=b&0x7fffff;if(e===255)throw Error("nonfinite");let v=BigInt(m+(e?0x800000:0)) << BigInt(e?e-1:0);return b>>>31?-v:v;}
const sign=x=>x>0n?1:x<0n?-1:0;
function orient(a,b,c){return sign((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]));}
function between(a,b,c){return (c[0]>=a[0]&&c[0]<=b[0]||c[0]>=b[0]&&c[0]<=a[0])&&(c[1]>=a[1]&&c[1]<=b[1]||c[1]>=b[1]&&c[1]<=a[1]);}
function contact(a,b,c,d){let o=orient(a,b,c),p=orient(a,b,d),q=orient(c,d,a),r=orient(c,d,b);return o*p<0&&q*r<0||!o&&between(a,b,c)||!p&&between(a,b,d)||!q&&between(c,d,a)||!r&&between(c,d,b);}
function certificate(pts,tri){
 let E=new Map(),links=Array.from({length:pts.length},()=>new Map()),seen=new Set(),used=new Set(),sg=0,face=Array.from({length:tri.length},()=>[]),big=pts.map(p=>p.map(exactF));
 for(let [i,t]of tri.entries()){
  if(new Set(t).size!==3||t.some(v=>v<0||v>=pts.length))return {ok:false,why:"indices"};let f=[...t].sort((a,b)=>a-b).join(",");if(seen.has(f))return {ok:false,why:"duplicate face"};seen.add(f);t.forEach(v=>used.add(v));let o=orient(...t.map(v=>big[v]));if(!o||sg&&o!==sg)return{ok:false,why:"orientation"};sg=o;
  for(let k=0;k<3;k++){let a=t[k],b=t[(k+1)%3],c=t[(k+2)%3],key=a<b?a+","+b:b+","+a;let v=E.get(key)||[];v.push([a,b,i]);E.set(key,v);let m=links[a];m.set(b,[...(m.get(b)||[]),c]);m.set(c,[...(m.get(c)||[]),b]);}
 }
 let next=new Map(),boundary=new Set();
 for(let e of E.values()){if(e.length>2)return{ok:false,why:"nonmanifold edge"};if(e.length===2){let [a,b]=e;if(a[0]!==b[1]||a[1]!==b[0])return{ok:false,why:"orientation seam"};face[a[2]].push(b[2]);face[b[2]].push(a[2]);}else{let[a,b]=e[0];if(next.has(a))return{ok:false,why:"boundary degree"};next.set(a,b);boundary.add(a);boundary.add(b);}}
 if(used.size-E.size+tri.length!==1||next.size!==boundary.size||!next.size)return{ok:false,why:"Euler/boundary"};
 let reached=new Set([0]),todo=[0];for(let v of todo)for(let w of face[v])if(!reached.has(w)){reached.add(w);todo.push(w);}if(reached.size!==tri.length)return{ok:false,why:"disconnected"};
 for(let v of used){let m=links[v],values=[...m.keys()],d1=values.filter(k=>m.get(k).length===1).length;if(values.some(k=>m.get(k).length>2)||d1!==(boundary.has(v)?2:0))return{ok:false,why:"vertex link degree"};let s=new Set([values[0]]),q=[values[0]];for(let k of q)for(let w of m.get(k))if(!s.has(w)){s.add(w);q.push(w);}if(s.size!==values.length)return{ok:false,why:"vertex link split"};}
 let first=next.keys().next().value,path=[first],v=next.get(first);while(v!==first){if(v===undefined||path.length>=next.size)return{ok:false,why:"boundary cycle"};path.push(v);v=next.get(v);}if(path.length!==next.size)return{ok:false,why:"multiple boundaries"};
 for(let i=0;i<path.length;i++)for(let j=i+1;j<path.length;j++){let a=big[path[i]],b=big[path[(i+1)%path.length]],c=big[path[j]],d=big[path[(j+1)%path.length]];if(j===i+1||i===0&&j===path.length-1){let shared=j===i+1?b:a,other=j===i+1?a:b,other2=j===i+1?d:c;if(!orient(other,shared,other2)&&(between(other,shared,other2)||between(shared,other2,other)))return{ok:false,why:"adjacent overlap"};continue;}if(contact(a,b,c,d))return{ok:false,why:"boundary contact"};}
 return{ok:true,sg,boundary:path.length};
}
function quant(pts,kind){
 let lo=[0,1].map(k=>Math.min(...pts.map(p=>p[k]))),hi=[0,1].map(k=>Math.max(...pts.map(p=>p[k]))),unit=lo.every(x=>x>=0)&&hi.every(x=>x<=1),scale=[0,1].map(k=>F(2*Math.max(Math.abs(lo[k]),Math.abs(hi[k])))),span=[0,1].map(k=>F(hi[k]-lo[k]));
 return pts.map(p=>p.map((x,k)=>{
  if(kind==="f32")return x;
  let n=kind.startsWith("local")?span[k]===0?0:F(F(x-lo[k])/span[k]):unit?x:scale[k]===0?0:F(F(x/scale[k])+.5);
  let y=F(n*65535),q=Math.min(65535,Math.max(0,kind==="native"?Math.trunc(y):Math.round(y))),t=F(q/65535);
  return kind.startsWith("local")?(kind==="local-fma"?F(t*span[k]+lo[k]):F(F(t*span[k])+lo[k])):unit?t:scale[k]===0?0:F(F(t-.5)*scale[k]);
 }));
}
function errors(O,Q,T){
 let abs=0,rel=0,ori=0;for(let i=0;i<O.length;i++)abs=Math.max(abs,Math.hypot(Q[i][0]-O[i][0],Q[i][1]-O[i][1]));
 for(let t of T){let [a,b,c]=t.map(i=>O[i]),[x,y,z]=t.map(i=>Q[i]),u=b[0]-a[0],v=c[0]-a[0],w=b[1]-a[1],s=c[1]-a[1],det=u*s-v*w;if(!det){rel=Infinity;continue;}let g=y[0]-x[0]-u,h=z[0]-x[0]-v,j=y[1]-x[1]-w,k=z[1]-x[1]-s;rel=Math.max(rel,Math.hypot(g*s-h*w,-g*v+h*u,j*s-k*w,-j*v+k*u)/Math.abs(det));let D=orient(...t.map(i=>O[i].map(exactF))),D2=orient(...t.map(i=>Q[i].map(exactF)));if(D!==D2)ori++;}
 return{maxUv:abs,maxTexels:abs*4096,derivative:rel,orientationChanges:ori};
}
function grid(n,ox,oy,sx,sy,warp,seed){
 let pts=[],tri=[];for(let y=0;y<=n;y++)for(let x=0;x<=n;x++){let u=x/n,v=y/n,W=warp*Math.sin((x+seed)*.8)*Math.sin((y+seed)*.6)*Math.sin(Math.PI*u)*Math.sin(Math.PI*v);pts.push([F(ox+sx*(u+.7*W)),F(oy+sy*(v+.5*W))]);}
 for(let y=0;y<n;y++)for(let x=0;x<n;x++){let a=y*(n+1)+x,b=a+1,c=a+n+1,d=c+1;if((x+y+seed)%2)tri.push([a,b,c],[b,d,c]);else tri.push([a,b,d],[a,d,c]);}return{pts,tri};
}
function budget(O,Q,T,tier){let X=O.map(p=>p.map(exactF)),Y=Q.map(p=>p.map(exactF)),den=1n<<149n,tex=tier===1?16384n:5120n,der=tier===1?100n:20n;
for(let i=0;i<X.length;i++){let x=Y[i][0]-X[i][0],y=Y[i][1]-X[i][1];if((x*x+y*y)*tex*tex>den*den)return false;}
for(let t of T){let [a,b,c]=t.map(i=>X[i]),[x,y,z]=t.map(i=>Y[i]),u=b[0]-a[0],v=c[0]-a[0],w=b[1]-a[1],s=c[1]-a[1],det=u*s-v*w;if(!det)return false;
let g=y[0]-x[0]-u,h=z[0]-x[0]-v,j=y[1]-x[1]-w,k=z[1]-x[1]-s,M=[g*s-h*w,-g*v+h*u,j*s-k*w,-j*v+k*u];if(M.reduce((a,z)=>a+z*z,0n)*der*der>det*det)return false;}return true;}

let regimes=[["full_unit",0,0,1,1],["small_unit",.49,.71,.012,.018],["tile_near8",8.13,11.3,.012,.018],["tile_near64",64.13,-64.3,.03,.05],["tile_near256",256.13,256.3,.06,.08],["tile_large",1024.13,-1024.3,.12,.16],["wide_tiled",-4,-3,8,6],["anisotropic",64.13,-2.3,.03,3],["subpixel",.44,.51,.0001,.0002],["tiny_large",1024.13,1024.3,.0001,.0002]];
let rows=[];for(let [label,ox,oy,sx,sy]of regimes)for(let n of [8,24])for(let seed=0;seed<6;seed++){
 let {pts,tri}=grid(n,ox,oy,sx,sy,.035,seed),base=certificate(pts,tri);for(let kind of ["native","nearest","local","local-fma","f32"]){let q=quant(pts,kind),e=errors(pts,q,tri),top=certificate(q,tri),fine=base.ok&&top.ok&&base.sg===top.sg&&budget(pts,q,tri,1),relaxed=base.ok&&top.ok&&base.sg===top.sg&&budget(pts,q,tri,2);rows.push({label,n,seed,kind,base,top,...e,fine,relaxed});}}
let negative=[];let add=(label,pts,tri)=>negative.push({label,...certificate(pts.map(p=>p.map(F)),tri)});
add("duplicate face",[[0,0],[1,0],[0,1]],[[0,1,2],[0,1,2]]);
add("disconnected",[[0,0],[1,0],[0,1],[2,0],[3,0],[2,1]],[[0,1,2],[3,4,5]]);
add("same direction shared edge",[[0,0],[1,0],[0,1],[1,1]],[[0,1,2],[0,1,3]]);
add("pinched vertex",[[0,0],[1,0],[0,1],[-1,0],[0,-1]],[[0,1,2],[0,3,4]]);
add("bowtie",[[0,0],[1,1],[1,0],[0,1]],[[0,1,3],[1,2,3]]);
let diskPts=[[0,0]];for(let i=0;i<7;i++){let a=4*Math.PI*i/7;diskPts.push([Math.cos(a),Math.sin(a)]);}let diskT=Array.from({length:7},(_,i)=>[0,i+1,(i+1)%7+1]);add("twice wound fan",diskPts,diskT);
let summary={rows:rows.length,groups:{},negative};for(let [label]of regimes)for(let kind of ["native","nearest","local","local-fma","f32"]){let a=rows.filter(r=>r.label===label&&r.kind===kind),k=label+" "+kind;summary.groups[k]={validBase:a.filter(r=>r.base.ok).length,validDecoded:a.filter(r=>r.top.ok).length,fine:a.filter(r=>r.fine).length,relaxed:a.filter(r=>r.relaxed).length,worstTexels:Math.max(...a.map(r=>r.maxTexels)),worstDerivative:Math.max(...a.map(r=>r.derivative)),orientationChanges:a.reduce((s,r)=>s+r.orientationChanges,0)};}
summary.joint={};for(let [label]of regimes){let a=rows.filter(r=>r.label===label&&r.kind==="local"),b=rows.filter(r=>r.label===label&&r.kind==="local-fma");summary.joint[label]={fine:a.filter((r,i)=>r.fine&&b[i].fine).length,relaxed:a.filter((r,i)=>r.relaxed&&b[i].relaxed).length};}
if(typeof module!=="undefined"){console.log(JSON.stringify(summary,null,2));}else{store("uvChartSummary",summary);text(summary.joint);}
