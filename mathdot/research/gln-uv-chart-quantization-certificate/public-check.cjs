function decode64(s){let alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/",map=new Int16Array(128);map.fill(-1);for(let i=0;i<64;i++)map[alphabet.charCodeAt(i)]=i;let arr=[],v=0,bits=0;for(let c of s){let n=map[c.charCodeAt(0)];if(n===undefined||n<0)continue;v=(v<<6)|n;bits+=6;if(bits>=8){bits-=8;arr.push(v>>bits&255);}}return new Uint8Array(arr);}
function accessor(j,buf,i){let a=j.accessors[i],v=j.bufferViews[a.bufferView],n={5120:1,5121:1,5122:2,5123:2,5125:4,5126:4}[a.componentType],k={SCALAR:1,VEC2:2,VEC3:3,VEC4:4}[a.type],off=(v.byteOffset||0)+(a.byteOffset||0),stride=v.byteStride||n*k,D=new DataView(buf.buffer,buf.byteOffset,buf.byteLength);if(a.sparse)throw Error("sparse unsupported");let out=[];for(let idx=0;idx<a.count;idx++){let row=[];for(let x=0;x<k;x++){let o=off+idx*stride+x*n,y=a.componentType===5126?D.getFloat32(o,true):a.componentType===5123?D.getUint16(o,true):a.componentType===5121?D.getUint8(o):a.componentType===5125?D.getUint32(o,true):a.componentType===5122?D.getInt16(o,true):D.getInt8(o);if(a.normalized){if(a.componentType===5121)y/=255;else if(a.componentType===5123)y/=65535;else throw Error("unsupported normalized");}row.push(y);}out.push(row);}return out;}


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


function screen(j,bin){let out=[],buf=decode64(bin);for(let [mi,m]of j.meshes.entries())for(let [pi,p]of m.primitives.entries()){
 if(!("TEXCOORD_0"in p.attributes)||p.mode!==undefined&&p.mode!==4)continue;let pts=accessor(j,buf,p.attributes.TEXCOORD_0).map(q=>q.map(F)),idx=p.indices===undefined?Array.from({length:pts.length},(_,k)=>k):accessor(j,buf,p.indices).flat(),tri=Array.from({length:idx.length/3},(_,k)=>idx.slice(3*k,3*k+3));let lo=[0,1].map(k=>Math.min(...pts.map(q=>q[k]))),hi=[0,1].map(k=>Math.max(...pts.map(q=>q[k]))),entry={mi,pi,N:pts.length,T:tri.length,lo,hi,uv2:"TEXCOORD_1"in p.attributes};
 if(entry.uv2||pts.length>10000){entry.status="not tested: dual UV or size";out.push(entry);continue;}
 let base=certificate(pts,tri);entry.base=base;if(base.ok){entry.modes={};for(let kind of ["native","nearest","local","local-fma"]){let q=quant(pts,kind),top=certificate(q,tri),e=errors(pts,q,tri);entry.modes[kind]={top,...e,fine:top.ok&&base.sg===top.sg&&budget(pts,q,tri,1),relaxed:top.ok&&base.sg===top.sg&&budget(pts,q,tri,2)};}}out.push(entry);
 }return out;}
if(typeof module!=="undefined"&&require.main===module){let fs=require("node:fs"),path=require("node:path");for(let p of process.argv.slice(2)){let j=JSON.parse(fs.readFileSync(p,"utf8"));if(j.buffers.length!==1||!j.buffers[0].uri||j.buffers[0].uri.startsWith("data:"))throw Error("expected identified single external public bin");let bin=fs.readFileSync(path.join(path.dirname(p),j.buffers[0].uri)).toString("base64");console.log(JSON.stringify({file:path.basename(p),screen:screen(j,bin)},null,2));}}
