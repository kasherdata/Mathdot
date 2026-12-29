import assert from 'node:assert/strict';
const G=64,N=12,MAX=5,TOL=10;
let seed=0x51ff1913;const rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296},r=()=>2*rand()-1;
const families=['plane','rolling','localized','stripes','checker','rough'];
function terrain(kind,k){
 const phase=rand()*6.28,offx=1+rand()*(N-2),offz=1+rand()*(N-2);
 return Array.from({length:N+1},(_,z)=>Array.from({length:N+1},(_,x)=>{
 let h=(kind==='plane'?150*x-85*z+300:
 kind==='rolling'?1000*Math.sin(x*.5+phase)*Math.cos(z*.5+phase):
 kind==='localized'?3500*Math.exp(-((x-offx)**2+(z-offz)**2)/2):
 kind==='stripes'?1000*Math.sin(x*.6+phase)+80*Math.cos(z*.6+phase)*Math.sin(x*.1):
 kind==='checker'?1000*((x+z)%2?1:-1):1800*r());return Math.round(h);}));
}
const key=(x,z)=>x+','+z;
function hnum(H,x,z){
 const ix=Math.min(N-1,Math.floor(x/G)),iz=Math.min(N-1,Math.floor(z/G)),u=x-ix*G,v=z-iz*G;
 return H[iz][ix]*(G-u)*(G-v)+H[iz][ix+1]*u*(G-v)+H[iz+1][ix]*(G-u)*v+H[iz+1][ix+1]*u*v;
}
function truth(H,x,z){return hnum(H,x,z)/(G*G)}
function dOf(H,i,j){return H[j+1][i+1]-H[j+1][i]-H[j][i+1]+H[j][i]}
function gradient(H,x,z,i,j){let u=x/G-i,v=z/G-j;let d=dOf(H,i,j);return [H[j][i+1]-H[j][i]+d*v,H[j+1][i]-H[j][i]+d*u]}
function partition(H,mode,tol,max=MAX){
 let leaves=[],refuse=0;
 function leaf(x,z,s,i,j,level){
 let D=Math.abs(dOf(H,i,j)),num=D*s*s;
 const coarse=num<=4*tol*G*G,fan=num<=16*tol*G*G;
 if(coarse||mode==='hybrid'&&fan){leaves.push({x,z,s,i,j,coarse});return;}
 if(level>=max){refuse++;return;}
 let h=s/2;for(let a=0;a<2;a++)for(let b=0;b<2;b++)leaf(x+a*h,z+b*h,h,i,j,level+1);
 }
 for(let j=0;j<N;j++)for(let i=0;i<N;i++)leaf(i*G,j*G,G,i,j,0);
 return {leaves,refuse};
}
function mesh(H,leaves){
 const xs=new Map(),zs=new Map(),points=new Map(),tri=[];
 function remember(X,Z){if(!xs.has(X))xs.set(X,new Set());xs.get(X).add(Z);if(!zs.has(Z))zs.set(Z,new Set());zs.get(Z).add(X);}
 for(const {x,z,s} of leaves)for(let a=0;a<2;a++)for(let b=0;b<2;b++)remember(x+a*s,z+b*s);
 const sorted=m=>new Map([...m].map(([k,v])=>[k,[...v].sort((a,b)=>a-b)]));const xx=sorted(xs),zz=sorted(zs);
 function P(x,z){const k=key(x,z);if(!points.has(k))points.set(k,[x,z,hnum(H,x,z)]);return points.get(k)}
 function emit(a,b,c,L,fan){tri.push({a,b,c,L,fan});}
 for(const L of leaves){let {x,z,s}=L;
 let bot=zz.get(z).filter(q=>q>=x&&q<x+s).map(q=>P(q,z));
 let right=xx.get(x+s).filter(q=>q>=z&&q<z+s).map(q=>P(x+s,q));
 let top=zz.get(z+s).filter(q=>q>x&&q<=x+s).reverse().map(q=>P(q,z+s));
 let left=xx.get(x).filter(q=>q>z&&q<=z+s).reverse().map(q=>P(x,q));
 let boundary=[...bot,...right,...top,...left];
 if(L.coarse&&boundary.length===4){let [a,b,c,d]=boundary;emit(a,b,d,L,false);emit(b,c,d,L,false);}
 else{const m=P(x+s/2,z+s/2);for(let i=0;i<boundary.length;i++)emit(m,boundary[i],boundary[(i+1)%boundary.length],L,true);}
 }
 return {points,tri};
}
const cross2=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
function audit(H,M,tol){
 let exactCount=0,exactViol=0,area=0,edges=new Map(),maxErr=0,maxBound=0,maxGradErr=0,maxGradBound=0,query=0,viol=0,gradViol=0,sq=0,q=0,coarse=0,fans=0;
 for(const {a,b,c,L,fan} of M.tri){
 const {x,z,s,i,j}=L;const A=cross2(a,b,c);assert(A>0);area+=A;
 for(const [p,v] of [[a,b],[b,c],[c,a]]){let kp=key(p[0],p[1]),kv=key(v[0],v[1]),k=kp<kv?kp+'|'+kv:kv+'|'+kp,e=edges.get(k)||[0,0,p,v];e[0]++;e[1]+=kp<kv?1:-1;edges.set(k,e);}
 const h=a[2]/(G*G),hb=b[2]/(G*G),hc=c[2]/(G*G);
 const gradX=((hb-h)*(c[1]-a[1])-(hc-h)*(b[1]-a[1]))*G/A;
 const gradZ=((b[0]-a[0])*(hc-h)-(c[0]-a[0])*(hb-h))*G/A;
 const D=Math.abs(dOf(H,i,j)),bound=D*(s/G)**2/(fan?16:4),gBound=D*(s/G)/(fan?2:1);
 maxBound=Math.max(maxBound,bound);maxGradBound=Math.max(maxGradBound,gBound);assert(bound<=tol+1e-10);
 if(fan)fans++;else coarse++;
 // Independently verify exact dyadic edge-midpoint height errors on a deterministic subset.
 if(exactCount<1536){for(const [u,v] of [[a,b],[b,c],[c,a]]){const px=BigInt(u[0]+v[0]),pz=BigInt(u[1]+v[1]),g=BigInt(2*G),ix=BigInt(i)*g,iz=BigInt(j)*g,dx=px-ix,dz=pz-iz;const actual=BigInt(H[j][i])*(g-dx)*(g-dz)+BigInt(H[j][i+1])*dx*(g-dz)+BigInt(H[j+1][i])*(g-dx)*dz+BigInt(H[j+1][i+1])*dx*dz;const linear=2n*BigInt(u[2]+v[2]);const diff=actual>linear?actual-linear:linear-actual;const den=BigInt(fan?16:4);if(diff*den>4n*BigInt(D*s*s))exactViol++;exactCount++;}}
 const points=[[1,0,0],[0,1,0],[0,0,1],[.5,.5,0],[.5,0,.5],[0,.5,.5],[1/3,1/3,1/3]];
 for(let k=0;k<5;k++){let u=rand(),v=rand();if(u+v>1){u=1-u;v=1-v;}points.push([u,v,1-u-v]);}
 for(const w of points){let px=w[0]*a[0]+w[1]*b[0]+w[2]*c[0],pz=w[0]*a[1]+w[1]*b[1]+w[2]*c[1],hv=w[0]*h+w[1]*hb+w[2]*hc,err=Math.abs(hv-truth(H,px,pz));
 const g=gradient(H,px,pz,i,j),ge=Math.hypot(g[0]-gradX,g[1]-gradZ);maxErr=Math.max(maxErr,err);maxGradErr=Math.max(maxGradErr,ge);viol+=Number(err>bound+1e-8);gradViol+=Number(ge>gBound+1e-8);query++;sq+=err*err;q++;}
 }
 assert.equal(area,2*(N*G)**2);
 let boundary=0,internal=0,edgeBad=0;
 for(const e of edges.values()){let [cnt,dir,p,v]=e;let isBoundary=(p[0]===v[0]&&(p[0]===0||p[0]===N*G))||(p[1]===v[1]&&(p[1]===0||p[1]===N*G));if(isBoundary){boundary++;if(cnt!==1)edgeBad++;}else{internal++;if(cnt!==2||dir!==0)edgeBad++;}}
 assert.equal(edgeBad,0);assert.equal(viol,0);assert.equal(gradViol,0);assert.equal(exactViol,0);
 return {points:M.points.size,triangles:M.tri.length,query,exactCount,exactViol,boundary,internal,edgeBad,maxErr,maxBound,maxGradErr,maxGradBound,viol,gradViol,coarse,fans,rmsSample:Math.sqrt(sq/q)};
}
const result={tolerance_mm:TOL,cells_per_side:N,families:[],totals:{terrains:0,hybridTriangles:0,adaptiveOrdinaryTriangles:0,uniformTriangles:0,queries:0,violations:0,gradientViolations:0,edgeViolations:0,exactQueries:0,exactViolations:0}};
for(let kind of families){let total={kind,terrains:0,rows:[],hybrid:0,adaptive:0,uniform:0,coarseMax:0,hybridMax:0};for(let k=0;k<4;k++){
 let H=terrain(kind,k),hy=partition(H,'hybrid',TOL),ad=partition(H,'ordinary',TOL);assert(!hy.refuse&&!ad.refuse);
 let mh=audit(H,mesh(H,hy.leaves),TOL),ma=audit(H,mesh(H,ad.leaves),TOL),Dmax=0;for(let j=0;j<N;j++)for(let i=0;i<N;i++)Dmax=Math.max(Dmax,Math.abs(dOf(H,i,j)));
 let d=0;while(Dmax>4*TOL*4**d)d++;
 const uniform=2*N*N*4**d;
 total.hybrid+=mh.triangles;total.adaptive+=ma.triangles;total.uniform+=uniform;total.coarseMax=Math.max(total.coarseMax,Dmax/4);total.hybridMax=Math.max(total.hybridMax,mh.maxErr);total.terrains++;total.rows.push({k,Dmax,coarseError:Dmax/4,uniformDepth:d,uniformTriangles:uniform,hybridLeaves:hy.leaves.length,adaptiveOrdinaryLeaves:ad.leaves.length,hybrid:mh,ordinaryAdaptive:ma});
 result.totals.terrains++;result.totals.hybridTriangles+=mh.triangles;result.totals.adaptiveOrdinaryTriangles+=ma.triangles;result.totals.uniformTriangles+=uniform;result.totals.queries+=mh.query+ma.query;result.totals.violations+=mh.viol+ma.viol;result.totals.gradientViolations+=mh.gradViol+ma.gradViol;result.totals.edgeViolations+=mh.edgeBad+ma.edgeBad;result.totals.exactQueries+=mh.exactCount+ma.exactCount;result.totals.exactViolations+=mh.exactViol+ma.exactViol;
 }result.families.push(total);}
const cap=partition(terrain('checker',9),'hybrid',0,0);assert(cap.refuse>0);result.budgetRefusedCells=cap.refuse;
result.hiddenBumpControl={corners:[0,0,0,0],bilinearHeight:0,actualAnalyticInteriorHeight:1000,interpretation:'No recovery of detail outside authored bilinear model.'};
console.log(JSON.stringify(result,null,2));