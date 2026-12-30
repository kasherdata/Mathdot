// Independent exact integer voxel-row parity and strong per-query BVH ray baseline.
const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const key=a=>a.join(","),map=(M,a)=>M.map(r=>dot(r,a)),det=M=>dot(M[0],cross(M[1],M[2]));
function mesh(cells,M){let V=[],T=[],lookup=new Map(),N=det(M);if(!N)throw Error("singular");function idx(a){let p=map(M,a.map(x=>x*4)),k=key(p);if(!lookup.has(k)){lookup.set(k,V.length);V.push(p);}return lookup.get(k);}
 for(let k of cells){let c=k.split(",").map(Number);for(let a=0;a<3;a++)for(let d of [-1,1]){let n=[...c];n[a]+=d;if(cells.has(key(n)))continue;let p=[...c];if(d>0)p[a]++;let u=[0,0,0],v=[0,0,0];u[(a+1)%3]=1;v[(a+2)%3]=1;let q=[p,add(p,u),add(add(p,u),v),add(p,v)].map(idx);if(d*N<0)q.reverse();if((c[0]+c[1]+c[2])%2)T.push([q[0],q[1],q[3]],[q[1],q[2],q[3]]);else T.push([q[0],q[1],q[2]],[q[0],q[2],q[3]]);}}
 return{V,T};}
function topology({V,T}){let E=new Map(),adj=Array.from({length:T.length},()=>[]),links=Array.from({length:V.length},()=>new Map()),seen=new Set();for(let [i,t]of T.entries()){if(t.some(x=>x<0||x>=V.length)||new Set(t).size!==3)return {ok:false,why:"indices"};let f=[...t].sort((a,b)=>a-b).join(",");if(seen.has(f))return{ok:false,why:"duplicate"};seen.add(f);if(!cross(sub(V[t[1]],V[t[0]]),sub(V[t[2]],V[t[0]])).some(x=>x!==0))return{ok:false,why:"degenerate"};for(let j=0;j<3;j++){let a=t[j],b=t[(j+1)%3],c=t[(j+2)%3],k=a<b?a+","+b:b+","+a,ls=E.get(k)||[];ls.push([a,b,i]);E.set(k,ls);let m=links[a];m.set(b,[...(m.get(b)||[]),c]);m.set(c,[...(m.get(c)||[]),b]);}}
 for(let e of E.values()){if(e.length!==2)return{ok:false,why:"not closed 2-manifold edge"};let[a,b]=e;if(a[0]!==b[1]||a[1]!==b[0])return{ok:false,why:"inconsistent orientation"};adj[a[2]].push(b[2]);adj[b[2]].push(a[2]);}
 for(let m of links){if(!m.size)continue;if([...m.values()].some(a=>a.length!==2))return{ok:false,why:"vertex degree"};let k=m.keys().next().value,s=new Set([k]),a=[k];for(let x of a)for(let y of m.get(x))if(!s.has(y)){s.add(y);a.push(y);}if(s.size!==m.size)return{ok:false,why:"split vertex link"};}
 let all=new Set(),components=0;for(let i=0;i<T.length;i++)if(!all.has(i)){components++;let a=[i];all.add(i);for(let x of a)for(let y of adj[x])if(!all.has(y)){all.add(y);a.push(y);}}
 return{ok:true,components};}
function analytic(cells,M,p){let D=det(M),A=[cross(M[1],M[2]),cross(M[2],M[0]),cross(M[0],M[1])],num=[0,1,2].map(k=>A.reduce((s,a,i)=>s+p[i]*a[k],0));if(D<0){D=-D;num=num.map(x=>-x);}let lists=num.map(n=>{let b=Math.floor(n/(4*D));return n%(4*D)===0?[b-1,b]:[b];});let yes=0,no=0;for(let a of lists[0])for(let b of lists[1])for(let c of lists[2])if(cells.has(key([a,b,c])))yes++;else no++;return yes&&no?"surface":yes?"inside":"outside";}
function triang(mesh){return mesh.T.map(t=>t.map(i=>mesh.V[i]));}
function build(T,ids=T.map((_,i)=>i)){let lo=[0,1,2].map(k=>Math.min(...ids.flatMap(i=>T[i].map(p=>p[k])))),hi=[0,1,2].map(k=>Math.max(...ids.flatMap(i=>T[i].map(p=>p[k]))));if(ids.length<=4)return{lo,hi,ids};let a=hi.map((x,k)=>x-lo[k]).reduce((i,x,k,z)=>x>z[i]?k:i,0),q=[...ids].sort((i,j)=>T[i].reduce((s,p)=>s+p[a],0)-T[j].reduce((s,p)=>s+p[a],0)),n=q.length>>1;return{lo,hi,ch:[build(T,q.slice(0,n)),build(T,q.slice(n))]};}
function proj(p,a){return[p[(a+1)%3],p[(a+2)%3]];}
const or=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
const edge=(a,b)=>b[1]>a[1]||b[1]===a[1]&&b[0]<a[0]; // half-open top-left, exact here integers
const on=(a,b,q)=>or(a,b,q)===0&&[0,1].every(i=>q[i]>=Math.min(a[i],b[i])&&q[i]<=Math.max(a[i],b[i]));
function hit(T,p,a){let t=T.map(v=>proj(v,a)),q=proj(p,a),s=or(...t);if(!s){if([0,1,2].some(i=>on(t[i],t[(i+1)%3],q)))return{deg:true};return null;}
 let P=T;if(s<0){t=[t[0],t[2],t[1]];P=[T[0],T[2],T[1]];s=-s;}
 let w=[or(t[1],t[2],q),or(t[2],t[0],q),or(t[0],t[1],q)];
 if(w.some(v=>v<0))return null;let crossing=!w.some((v,i)=>v===0&&!edge(t[(i+1)%3],t[(i+2)%3]));
 let n=w.reduce((r,v,i)=>r+BigInt(v)*BigInt(P[i][a]),0n);return {n,d:BigInt(s),crossing};}
function collect(node,T,p,a,full,stats,out){stats.nodes++;if([0,1,2].some(k=>k!==a&&(p[k]<node.lo[k]||p[k]>node.hi[k]))||!full&&p[a]>node.hi[a])return;
 if(node.ids){for(let i of node.ids){stats.tris++;let h=hit(T[i],p,a);if(h){if(h.deg){if(full||Math.max(...T[i].map(v=>v[a]))>=p[a])out.deg=true;}else if(full||h.n>=BigInt(p[a])*h.d){out.contacts.push(h);if(h.crossing)out.hits.push(h);}}}}else for(let ch of node.ch)collect(ch,T,p,a,full,stats,out);}
function onTriangle(T,p){let [a,b,c]=T,n=cross(sub(b,a),sub(c,a));if(dot(n,sub(p,a))!==0)return false;let axis=n.map(Math.abs).reduce((i,x,k,z)=>x>z[i]?k:i,0),t=T.map(v=>proj(v,axis)),q=proj(p,axis),o=or(...t);return [0,1,2].every(i=>or(t[i],t[(i+1)%3],q)*Math.sign(o)>=0);}
function onMesh(b,T,p,stats){stats.nodes++;if(p.some((x,k)=>x<b.lo[k]||x>b.hi[k]))return false;if(b.ids){for(let i of b.ids){stats.tris++;if(onTriangle(T[i],p))return true;}return false;}return b.ch.some(ch=>onMesh(ch,T,p,stats));}

function collectray(node,T,p,a,stats){let o={hits:[],contacts:[],deg:false};collect(node,T,p,a,false,stats,o);if(o.contacts.some(h=>h.n===BigInt(p[a])*h.d))return "surface";if(o.deg)return onMesh(node,T,p,stats)?"surface":null;return o.hits.length%2?"inside":"outside";}
function fallback(node,T,p,stats){for(let a of [1,2,0]){let v=collectray(node,T,p,a,stats);if(v!==null)return v;}return null;}
function raybaseline(node,T,p,stats){for(let a of [0,1,2]){let v=collectray(node,T,p,a,stats);if(v!==null)return v;}return null;}
function winding(T,p){let s=0;for(let f of T){let[a,b,c]=f.map(v=>sub(v,p)),la=Math.hypot(...a),lb=Math.hypot(...b),lc=Math.hypot(...c);s+=2*Math.atan2(dot(a,cross(b,c)),la*lb*lc+dot(a,b)*lc+dot(a,c)*lb+dot(b,c)*la);}return s/(4*Math.PI);}
function pointTriangle(p,[a,b,c]){let ab=sub(b,a),ac=sub(c,a),ap=sub(p,a),d1=dot(ab,ap),d2=dot(ac,ap);if(d1<=0&&d2<=0)return dot(ap,ap);let bp=sub(p,b),d3=dot(ab,bp),d4=dot(ac,bp);if(d3>=0&&d4<=d3)return dot(bp,bp);let vc=d1*d4-d3*d2;if(vc<=0&&d1>=0&&d3<=0){let d=sub(ap,ab.map(x=>x*d1/(d1-d3)));return dot(d,d);}let cp=sub(p,c),d5=dot(ab,cp),d6=dot(ac,cp);if(d6>=0&&d5<=d6)return dot(cp,cp);let vb=d5*d2-d1*d6;if(vb<=0&&d2>=0&&d6<=0){let d=sub(ap,ac.map(x=>x*d2/(d2-d6)));return dot(d,d);}let va=d3*d6-d5*d4;if(va<=0&&(d4-d3)>=0&&(d5-d6)>=0){let bc=sub(c,b),d=sub(bp,bc.map(x=>x*(d4-d3)/(d4-d3+d5-d6)));return dot(d,d);}let n=cross(ab,ac);return dot(n,ap)**2/dot(n,n);}
function lower(p,n){return p.reduce((s,v,k)=>s+Math.max(n.lo[k]-v,v-n.hi[k],0)**2,0);}
function nearest(n,T,p,st,best=Infinity){st.nodes++;if(lower(p,n)>best)return best;if(n.ids){for(let i of n.ids){st.tris++;best=Math.min(best,pointTriangle(p,T[i]));}}else{let q=[...n.ch].sort((a,b)=>lower(p,a)-lower(p,b));for(let ch of q)best=nearest(ch,T,p,st,best);}return best;}
function make(label){let s=new Set();for(let x=0;x<7;x++)for(let y=0;y<7;y++)for(let z=0;z<7;z++){let take=label==="box"||label==="L"&&(x<3||y<3)&&z<5||label==="ring"&&(x<2||x>=5||y<2||y>=5)&&z<4||label==="cavity"&&!(x>=2&&x<5&&y>=2&&y<5&&z>=2&&z<5)||label==="disjoint"&&(x<2&&y<2&&z<2||x>=5&&y>=5&&z>=5);if(take)s.add(key([x,y,z]));}return s;}
let matrices=[["axis",[[1,0,0],[0,1,0],[0,0,1]]],["skew",[[1,1,0],[0,1,1],[1,1,1]]],["mirror_aniso",[[-2,1,0],[0,1,0],[0,0,2]]]];
function rasterEvents(T,gr){let ys=gr[1],zs=gr[2],dy=ys.length>1?ys[1]-ys[0]:1,dz=zs.length>1?zs[1]-zs[0]:1,out=Array.from({length:ys.length*zs.length},()=>({hits:[],contacts:[],deg:false})),tests=0;
for(let t of T){let lo=[1,2].map(k=>Math.min(...t.map(v=>v[k]))),hi=[1,2].map(k=>Math.max(...t.map(v=>v[k]))),iy0=Math.max(0,Math.ceil((lo[0]-ys[0])/dy)),iy1=Math.min(ys.length-1,Math.floor((hi[0]-ys[0])/dy)),iz0=Math.max(0,Math.ceil((lo[1]-zs[0])/dz)),iz1=Math.min(zs.length-1,Math.floor((hi[1]-zs[0])/dz));for(let iy=iy0;iy<=iy1;iy++)for(let iz=iz0;iz<=iz1;iz++){tests++;let h=hit(t,[0,ys[iy],zs[iz]],0);if(!h)continue;let o=out[iy*zs.length+iz];if(h.deg)o.deg=true;else{o.contacts.push(h);if(h.crossing)o.hits.push(h);}}}
return{out,tests};}
function canonical(o){let a=o.hits.map(h=>h.n+"/"+h.d).sort(),b=o.contacts.map(h=>h.n+"/"+h.d).sort();return JSON.stringify([o.deg,a,b]);}

let results=[],total=0,wrong=0,refWrong=0,windingWrong=0;
for(let label of ["box","L","ring","cavity","disjoint"])for(let [transform,M]of matrices){
 let cells=make(label),ms=mesh(cells,M),top=topology(ms);if(!top.ok)throw Error("bad generated fixture "+label);let T=triang(ms),b=build(T),stat={nodes:0,tris:0},base={nodes:0,tris:0},dst={nodes:0,tris:0},lineCount=0,degLines=0,unknown=0,baseUnknown=0,boundary=0,wrongLocal=0,baselineWrong=0,queryCount=0,windCount=0,windErr=0,windLocalWrong=0,distCount=0,distError=0,boundaryDisagree=0,actualInside=0;
 let step=[2,3,2],gr=[0,1,2].map(k=>{let a=[];for(let x=b.lo[k]-3;x<=b.hi[k]+3;x+=step[k])a.push(x);return a;});
 let raster=rasterEvents(T,gr),rasterDiff=0,rasterDeg=0,rowi=0,initialTri=0;for(let y of gr[1])for(let z of gr[2]){
  lineCount++;let p=[gr[0][0],y,z],o={deg:false,hits:[],contacts:[]};let prev=stat.tris;collect(b,T,p,0,true,stat,o);initialTri+=stat.tris-prev;if(canonical(o)!==canonical(raster.out[rowi++]))rasterDiff++;let odd=o.hits.length%2;
  if(o.deg||odd)degLines++;let A=o.hits.sort((u,v)=>{let d=u.n*v.d-v.n*u.d;return d<0n?-1:d>0n?1:0;}),i=0,par=0;
  for(let x of gr[0]){p=[x,y,z];queryCount++;let truth=analytic(cells,M,p);if(truth==="inside")actualInside++;let q=null;
   if(o.deg||odd){q=onMesh(b,T,p,stat)?"surface":fallback(b,T,p,stat);}else{while(i<A.length&&A[i].n<BigInt(x)*A[i].d){i++;par^=1;}if(o.contacts.some(h=>h.n===BigInt(x)*h.d))q="surface";else q=par?"inside":"outside";}
   let ref=raybaseline(b,T,p,base);
   if(truth==="surface"){boundary++;if(q!=="surface")boundaryDisagree++;continue;}
   if(q===null)unknown++;else if(q!==truth)wrongLocal++;
   if(ref===null)baseUnknown++;else if(ref!==truth)baselineWrong++;
   if(queryCount%97===0){let w=winding(T,p);windCount++;windErr=Math.max(windErr,Math.abs(w-(truth==="inside"?1:0)));if((w>.5?"inside":"outside")!==truth)windLocalWrong++;}
   if(queryCount%53===0){distCount++;let d=Math.sqrt(nearest(b,T,p,dst));if(label==="box"&&transform==="axis"){let expected=truth==="inside"?Math.min(...p.map((x,k)=>Math.min(x-b.lo[k],b.hi[k]-x))):Math.sqrt(lower(p,b));distError=Math.max(distError,Math.abs(d-expected));}}
  }
 }
 total+=queryCount-boundary;wrong+=wrongLocal;refWrong+=baselineWrong;windingWrong+=windLocalWrong;results.push({label,transform,vertices:ms.V.length,triangles:T.length,top,grid:gr.map(a=>a.length),queries:queryCount,actualInside,boundary,boundaryDisagree,lineCount,degLines,rasterDiff,rasterInitialTris:raster.tests,bvhInitialTris:initialTri,rasterTotalTris:raster.tests+stat.tris-initialTri,unknown,baseUnknown,wrongLocal,baselineWrong,windCount,windErr,windLocalWrong,distCount,distError,stat,base,dst,triReduction:1-stat.tris/base.tris,nodeReduction:1-stat.nodes/base.nodes,estimatedCombinedTriReduction:1-(stat.tris+dst.tris/distCount*(queryCount-boundary))/(base.tris+dst.tris/distCount*(queryCount-boundary))});
}
let baseMesh=mesh(make("box"),matrices[0][1]),negative=[];function neg(label,m,provenance){negative.push({label,top:topology(m),geometricProvenance:provenance,eligible:topology(m).ok&&provenance});}
neg("open", {...baseMesh,T:baseMesh.T.slice(1)},false);neg("duplicate",{...baseMesh,T:[...baseMesh.T,baseMesh.T[0]]},false);neg("flipped",{...baseMesh,T:[[...baseMesh.T[0]].reverse(),...baseMesh.T.slice(1)]},false);let pinch=new Set(["0,0,0","1,1,1"]);neg("pinched vertex",mesh(pinch,matrices[0][1]),false);
let m2={V:[...baseMesh.V,...baseMesh.V.map(v=>add(v,[2,2,2]))],T:[...baseMesh.T,...baseMesh.T.map(t=>t.map(i=>i+baseMesh.V.length))]};neg("overlap of two watertight closed shells",m2,false);
function shellModel(T,p,th){let best=Infinity;for(let f of T){let [a,b,c]=f,u=sub(b,a),v=sub(c,a),n0=cross(u,v),ln=Math.hypot(...n0),n=n0.map(x=>x/ln),d=dot(n,sub(p,a));if(d<0&&d>-th){let pp=sub(p,n.map(x=>x*d)),inside=[0,1,2].every(i=>dot(n,cross(sub(f[(i+1)%3],f[i]),sub(pp,f[i])))>=-1e-12);let e=Math.min(...[0,1,2].map(i=>{let q=f[i],v=sub(f[(i+1)%3],q),k=Math.max(0,Math.min(1,dot(sub(pp,q),v)/dot(v,v)));return Math.hypot(...sub(sub(pp,q),v.map(x=>x*k)));}));best=Math.min(best,inside?Math.max(-e,d,-(th+d)):e);}else{let pt=d<0?sub(p,n.map(x=>x*th)):p;best=Math.min(best,Math.sqrt(pointTriangle(pt,f)));}}return best;}
let shellControl=[];let TT=triang(baseMesh);for(let x of [-3,-.5,.5,1,2.5,6,14,21,25.5,27,27.5,28.5,31]){let p=[x,13.2,15.1],s=x<0?-x:x>28?x-28:-Math.min(x,28-x,13.2,28-13.2,15.1,28-15.1),h=shellModel(TT,p,2);shellControl.push({p,solid:s,hollowPrismSourceModel:h});}
function boxDistance(p,lo,hi){let ext=p.map((x,i)=>Math.max(lo[i]-x,x-hi[i],0));if(ext.some(x=>x>0))return Math.hypot(...ext);return -Math.min(...p.map((x,i)=>Math.min(x-lo[i],hi[i]-x)));}
let thin={lo:[-.1,-2,-2],hi:[.1,2,2],samples:[-.5,.5].map(x=>boxDistance([x,0,0],[-.1,-2,-2],[.1,2,2])),center:boxDistance([0,0,0],[-.1,-2,-2],[.1,2,2]),interpolatedCenter:.4};
let gradientAtBoxCenter=[0,1,2].map(k=>{let a=[0,0,0],b=[0,0,0];a[k]=.01;b[k]=-.01;return(boxDistance(a,[-1,-1,-1],[1,1,1])-boxDistance(b,[-1,-1,-1],[1,1,1]))/.02;});
let envelope={shellControl,thin,gradientAtBoxCenter,total,wrong,refWrong,windingWrong,negative,results};
if(typeof module!=="undefined"){console.log(JSON.stringify(envelope,null,2));}else{store("solidResults",envelope);text(envelope);}
