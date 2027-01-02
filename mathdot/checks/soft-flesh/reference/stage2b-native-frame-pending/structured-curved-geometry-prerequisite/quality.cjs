// Structured curved pad geometry prerequisite (Node or V8); no dynamic FEM.
// F32 coordinates are converted to exact integers in units 2^-149.
// No external library, mesher, or environment required.
const R=.065, F=Math.fround, P=[[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]];
const dv=new DataView(new ArrayBuffer(4));
function exact(x){dv.setFloat32(0,x,false);let b=dv.getUint32(0,false),e=(b>>>23)&255,m=b&0x7fffff;if(e===255)throw Error("nonfinite");return (b>>>31?-1n:1n)*(e?BigInt(m|0x800000)<<BigInt(e-1):BigInt(m));}
const add=(a,b)=>a.map((x,i)=>x+b[i]), sub=(a,b)=>a.map((x,i)=>x-b[i]),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],len=a=>Math.hypot(...a);
const tetDet=(a,b,c,d)=>dot(sub(b,a),cross(sub(c,a),sub(d,a)));
function require(x,msg){if(!x)throw Error(msg)}
function faceKey(f){return f.slice().sort((a,b)=>a-b).join("/")}
function sign(f){let p=0;for(let i=0;i<f.length;i++)for(let j=i+1;j<f.length;j++)p+=f[i]>f[j];return p%2?-1:1}
function tetFaces([a,b,c,d]){return [[b,c,d],[a,d,c],[a,b,d],[a,c,b]]}
function metrics(v,tets){let minDet=Infinity,minScaled=Infinity,maxEdgeRatio=0,volume=0,inc=new Map,exactVolume=0n,ex=v.map(a=>a.map(exact));const seen=new Set;
 for(const f of tets){require(new Set(f).size===4&&f.every(i=>i>=0&&i<v.length),"tet index");let k=faceKey(f);require(!seen.has(k),"duplicate tetra");seen.add(k);let E=tetDet(...f.map(i=>ex[i]));require(E>0n,"exact tetra inversion");exactVolume+=E;let D=tetDet(...f.map(i=>v[i])),edges=[];volume+=D/6;minDet=Math.min(minDet,D);
 for(let a=0;a<4;a++){let e=f.filter((_,i)=>i!==a).map(j=>len(sub(v[j],v[f[a]])));minScaled=Math.min(minScaled,D/e.reduce((s,x)=>s*x,1));edges.push(...e)}
 maxEdgeRatio=Math.max(maxEdgeRatio,Math.max(...edges)/Math.min(...edges));for(const g of tetFaces(f)){let k=faceKey(g),old=inc.get(k);if(old){old.count++;old.sign+=sign(g)}else inc.set(k,{count:1,sign:sign(g),face:g})}}
 let boundary=[],bvol=0n;for(const q of inc.values()){if(q.count===1){boundary.push(q.face);bvol+=dot(ex[q.face[0]],cross(ex[q.face[1]],ex[q.face[2]]))}else require(q.count===2&&q.sign===0,"manifold oriented face pairing")}
 require(bvol===exactVolume,"exact signed volume closure");
 return {ex,boundary,volume,minDet,minScaled,maxEdgeRatio,exactVolumeClosed:true};
}
// Exact spherical orientation and winding certification. A local degree-one
// oriented spherical triangulation plus connected topological sphere yields a
// homeomorphism (covering argument). Cap planar positive/negative orientation
// and simple once-winding equator then gives a homeomorphic disk.
function sphereBoundary(ex,boundary){
 let dome=[],cap=[],link=new Map,edges=new Map,verts=new Map,mirror=new Map, next=ex.length;
 for(let f of boundary){if(f.every(i=>ex[i][2]===0n))cap.push(f);else dome.push(f)}
 for(let f of dome)for(let id of f){verts.set(id,ex[id]);if(!mirror.has(id)){if(ex[id][2]===0n)mirror.set(id,id);else{let m=next++;mirror.set(id,m);verts.set(m,[ex[id][0],ex[id][1],-ex[id][2]])}}}
 const doubled=[...dome,...dome.map(f=>[mirror.get(f[0]),mirror.get(f[2]),mirror.get(f[1])])];
 function edge(a,b){let k=a<b?a+"/"+b:b+"/"+a;let o=edges.get(k)||[0,0];o[0]++;o[1]+=a<b?1:-1;edges.set(k,o)}
 function arc(a,b,c){let m=link.get(a);if(!m){m=new Map;link.set(a,m)}require(!m.has(b),"repeated link edge");m.set(b,c)}
 for(let [a,b,c] of doubled){require(dot(verts.get(a),cross(verts.get(b),verts.get(c)))>0n,"exact dome ray orientation");edge(a,b);edge(b,c);edge(c,a);arc(a,b,c);arc(b,c,a);arc(c,a,b)}
 require(verts.size-edges.size+doubled.length===2,"sphere Euler");
 for(let [n,s] of edges.values())require(n===2&&s===0,"doubled sphere edge pairing");
 let visited=new Set, stack=[doubled[0][0]];while(stack.length){let a=stack.pop();if(visited.has(a))continue;visited.add(a);for(let b of link.get(a).keys())stack.push(b)}require(visited.size===verts.size,"doubled sphere connected");
 for(let [a,m] of link){let p=verts.get(a),axis=p[0]!==0n||p[1]!==0n?[0n,0n,1n]:[1n,0n,0n],U=cross(p,axis),V=cross(p,U);const proj=b=>[dot(verts.get(b),U),dot(verts.get(b),V)];let first=m.keys().next().value,b=first,seen=new Set,winding=0;
 do{require(!seen.has(b)&&m.has(b),"noncycle link");seen.add(b);let c=m.get(b),u=proj(b),v=proj(c);require(u[0]*v[1]-u[1]*v[0]>0n,"nonpositive spherical link wedge");if(u[1]<=0n&&v[1]>0n)winding++;b=c}while(b!==first);
 require(seen.size===m.size&&winding===1,"spherical star local degree not one")}
 // Cap triangle orientation; collect cap perimeter and validate its exactly
 // once-winding directed polygon from the rim shared with the dome.
 let ce=new Map;for(let [a,b,c] of cap){let u=sub(ex[b],ex[a]),w=sub(ex[c],ex[a]);require(u[0]*w[1]-u[1]*w[0]<0n,"cap inverted");for(let [i,j] of [[a,b],[b,c],[c,a]]){let k=i<j?i+"/"+j:j+"/"+i,o=ce.get(k)||{n:0,s:0,f:[i,j]};o.n++;o.s+=i<j?1:-1;ce.set(k,o)}}
 let nextRim=new Map,capVerts=new Set(cap.flat());let de=new Map;for(let f of dome)for(let [a,b] of [[f[0],f[1]],[f[1],f[2]],[f[2],f[0]]]){let k=a<b?a+"/"+b:b+"/"+a;de.set(k,(de.get(k)||0)+1)}
 for(let [k,o] of ce){if(o.n===1){let [a,b]=o.f;require(de.get(k)===1&&!nextRim.has(a),"cap/dome rim mismatch");nextRim.set(a,b)}else require(o.n===2&&o.s===0,"cap interior edge pairing")}
 require([...de.values()].filter(c=>c===1).length===nextRim.size,"all rim edges shared");
 require(capVerts.size-ce.size+cap.length===1,"cap disk Euler");
 let first=nextRim.keys().next().value,a=first,seen=new Set,winding=0;do{require(!seen.has(a)&&nextRim.has(a),"noncycle rim");seen.add(a);let b=nextRim.get(a),u=ex[a],w=ex[b];require(u[0]*w[1]-u[1]*w[0]<0n,"non-clockwise rim wedge");if(u[1]>=0n&&w[1]<0n)winding++;a=b}while(a!==first);
 require(seen.size===nextRim.size&&winding===1,"rim local degree");
 return {dome_faces:dome.length,cap_faces:cap.length,doubled_sphere_vertices:verts.size,one_winding_links:link.size,rim_winding:1,boundary_topological_certificate:true};
}
function structured(N,owner){
 const W=2*N+1,H=N+1,id=(i,j,k)=>((i+N)*W+j+N)*H+k,v=[],grid=[];
 for(let i=-N;i<=N;i++)for(let j=-N;j<=N;j++)for(let k=0;k<=N;k++){let p=[i/N,j/N,k/N],h=Math.max(...p.map(Math.abs)),l=len(p);grid.push([i,j,k]);v.push(p.map(x=>F(l?R*h*x/l:0)))}
 let tets=[];for(let sx of [-1,1])for(let sy of [-1,1])for(let i=0;i<N;i++)for(let j=0;j<N;j++)for(let k=0;k<N;k++)for(let p of P){let q=[i,j,k],f=[id(sx*q[0],sy*q[1],q[2])];for(let axis of p){q[axis]++;f.push(id(sx*q[0],sy*q[1],q[2]))}if(sign(p)*sx*sy<0)[f[2],f[3]]=[f[3],f[2]];require(tetDet(...f.map(i=>grid[i]))>0,"original grid inversion");tets.push(f)}
 const m=metrics(v,tets),top=sphereBoundary(m.ex,m.boundary),skin=[...new Set(m.boundary.flat())].sort((a,b)=>a-b),cap=skin.filter(i=>grid[i][2]===0);
 require(cap.length===W*W&&cap.every(i=>m.ex[i][2]===0n),"cap owner/planarity");
 require(skin.length===v.length-(W-2)*(W-2)*(H-2),"all boundary nodes present");
 require(tets.length===24*N**3&&m.boundary.length===32*N**2,"expected grid topology");
 for(let i of skin)if(grid[i][2]!==0||Math.max(Math.abs(grid[i][0]),Math.abs(grid[i][1]))===N)require(Math.abs(len(v[i])-R)<1e-8,"dome radius");
 const full=2*Math.PI*R**3/3,rel=Math.abs(m.volume-full)/full;
 return {v,tets,boundary:m.boundary,skin,cap,owner,summary:{N,owner,vertices:v.length,tets:tets.length,boundary:m.boundary.length,cap_nodes:cap.length,skin_nodes:skin.length,min_det:m.minDet,min_scaled_all_corners:m.minScaled,max_edge_ratio:m.maxEdgeRatio,volume_m3:m.volume,relative_hemisphere_error:rel,geometry_gate:rel<=.03,exact_volume_closed:m.exactVolumeClosed,...top}};
}
function fan(n,m){let v=[[0,0,F(R)]],faces=[],idx=(i,j)=>1+(i-1)*n+j%n;
 for(let i=1;i<=m;i++)for(let j=0;j<n;j++){let a=Math.PI*.5*i/m,az=2*Math.PI*j/n;v.push([R*Math.sin(a)*Math.cos(az),R*Math.sin(a)*Math.sin(az),i===m?0:R*Math.cos(a)].map(F))}
 let cap=v.length;v.push([0,0,0]);let apex=v.length;v.push([0,0,F(R/3)]);
 for(let j=0;j<n;j++)faces.push([0,idx(1,j),idx(1,j+1)]);
 for(let i=1;i<m;i++)for(let j=0;j<n;j++){let a=idx(i,j),b=idx(i,j+1),c=idx(i+1,j),d=idx(i+1,j+1);faces.push([a,b,d],[a,d,c])}
 for(let j=0;j<n;j++)faces.push([cap,idx(m,j),idx(m,j+1)]);
 let tets=faces.map(([a,b,c])=>tetDet(v[apex],v[a],v[b],v[c])>0?[apex,a,b,c]:[apex,a,c,b]),q=metrics(v,tets),full=2*Math.PI*R**3/3;
 return {tets:tets.length,boundary:q.boundary.length,min_scaled_all_corners:q.minScaled,max_edge_ratio:q.maxEdgeRatio,volume_m3:q.volume,relative_hemisphere_error:Math.abs(q.volume-full)/full,exact_volume_closed:q.exactVolumeClosed};
}
function run(){
 let cases=[];
 for(let N of [2,4,8,16]){let a=structured(N,100+N);let b=fan(8*N,2*N);
 require(a.summary.boundary===b.boundary,"equal boundary counts");
 require(a.summary.geometry_gate===(N>=4),"coarse error policy");
 cases.push({structured:a.summary,fan:b})}
 return {mode:"exact_f32_geometry_only",cases,nonoverlap_basis:"Lipman theorem 1 (boundary bijective + positive simplicial orientation). Exact doubled-spherical link degree and planar cap/rim degree certify boundary under standard manifold covering/degree argument. No dynamic/contact claim. Different own boundary from fan.",reference:"https://epubs.siam.org/doi/10.1137/130939754"};
}
if(typeof process!=="undefined"){
 const args=process.argv.slice(2);
 if(args[0]==="--export"){let N=Number(args[1]);require([2,4,8,16].includes(N),"N");let a=structured(N,100+N);console.log(JSON.stringify(a))}
 else console.log(JSON.stringify(run(),null,2))
}
