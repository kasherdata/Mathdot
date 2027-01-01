function experiment(){
let seed=993438;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}
const P4=[[6,2],[14,6],[2,10],[10,14]],P8=[[9,5],[7,11],[13,9],[5,3],[3,13],[1,7],[11,15],[15,1]],P16=[[9,9],[7,5],[5,10],[12,7],[3,6],[10,13],[13,11],[11,3],[6,14],[8,1],[4,2],[2,12],[0,8],[15,4],[14,15],[1,0]];
const grid=(n)=>Array.from({length:n*n},(_,i)=>[(i%n+.5)*16/n,(Math.floor(i/n)+.5)*16/n]);
const P64=grid(8),P256=grid(16);
function merge(ints){let out=[];for(const a of ints.sort((x,y)=>x[0]-y[0])){const l=out.at(-1);if(l&&a[0]<=l[1])l[1]=Math.max(l[1],a[1]);else out.push(a.slice());}return out;}
function prep(ints){let p=0,m=0;return ints.map(([l,r])=>{let q=[l,r,p,m];p+=r-l;m+=(r-l)*(r+l)/2;return q})}
function pm(A,z){let l=0,r=A.length;while(l<r){let k=(l+r)>>>1;if(A[k][0]<=z)l=k+1;else r=k;}if(l===0)return [0,0];let [a,b,p,m]=A[l-1];let c=Math.min(z,b);return [p+c-a,m+(c-a)*(c+a)/2];}
function pref(A,q,nx,ny){const a=Math.max(Math.abs(nx),Math.abs(ny)),b=Math.min(Math.abs(nx),Math.abs(ny));const s=q-(a+b)/2;
if(b===0){return (pm(A,s+a)[0]-pm(A,s)[0])/a;}
const [P0,M0]=pm(A,s),[P1,M1]=pm(A,s+b),[P2,M2]=pm(A,s+a),[P3,M3]=pm(A,s+a+b);
return (M1-M0-s*(P1-P0))/(a*b)+(P2-P1)/a+((s+a+b)*(P3-P2)-(M3-M2))/(a*b);}
function clip(poly,nx,ny,off,sgn){let res=[];for(let i=0;i<poly.length;i++){const A=poly[i],B=poly[(i+1)%poly.length],da=sgn*(nx*A[0]+ny*A[1]-off),db=sgn*(nx*B[0]+ny*B[1]-off);if(da>=0)res.push(A);if((da<0&&db>0)||(da>0&&db<0)){const f=da/(da-db);res.push([A[0]+(B[0]-A[0])*f,A[1]+(B[1]-A[1])*f]);}}return res;}
function area(poly){let a=0;for(let i=0;i<poly.length;i++){const u=poly[i],v=poly[(i+1)%poly.length];a+=u[0]*v[1]-u[1]*v[0];}return Math.abs(a)/2;}
function oracle(ints,q,nx,ny){let C=0,range=(Math.abs(nx)+Math.abs(ny))/2;for(const [l,r]of ints){if(l>=q+range||r<=q-range)continue;C+=area(clip(clip([[-.5,-.5],[.5,-.5],[.5,.5],[-.5,.5]],nx,ny,l-q,1),nx,ny,r-q,-1));}return C;}
function inside(A,x){let l=0,r=A.length;while(l<r){let m=(l+r)>>>1;if(A[m][0]<=x)l=m+1;else r=m;}return l>0&&A[l-1][1]>=x?1:0;}
function sample(P,A,q,nx,ny){return P.reduce((tot,[x,y])=>tot+inside(A,q+nx*(x/16-.5)+ny*(y/16-.5)),0)/P.length;}
let stats={},nearAxis=0,rangeViolations=0,groups={};
function finiteUnionExact(raw,q,angle,tilts){
 // x-intervals at each slice y: choose normals with positive cos (below near y axis)
 let lines=[{m:0,c:-.5},{m:0,c:.5}],rows=[];
 for(let i=0;i<raw.length;i++){const [l,r]=raw[i],n=angle+tilts[i],nx=Math.cos(n),ny=Math.sin(n);let a=(l-q)/nx,b=(r-q)/nx;let L={m:-ny/nx,c:Math.min(a,b)},U={m:-ny/nx,c:Math.max(a,b)};rows.push([L,U]);lines.push(L,U);}
 let breaks=[-.5,.5];for(let i=0;i<lines.length;i++)for(let j=0;j<i;j++){const dm=lines[i].m-lines[j].m;if(dm!==0){const y=(lines[j].c-lines[i].c)/dm;if(y>-.5&&y<.5)breaks.push(y);}}
 breaks.sort((a,b)=>a-b);let sum=0;for(let i=1;i<breaks.length;i++){let a=breaks[i-1],b=breaks[i],y=(a+b)/2;let ints=[];for(const [L,U]of rows){let l=Math.max(-.5,L.c+L.m*y),r=Math.min(.5,U.c+U.m*y);if(r>l)ints.push([l,r]);}sum+=(b-a)*merge(ints).reduce((p,[l,r])=>p+r-l,0);}return sum;
}
function stress(){let groups={},viol=0,admit=0,N=0;function accum(g,e,br){let a=groups[g]??={n:0,sq:0,max:0,maxWidth:0,admit:0};a.n++;a.sq+=e*e;a.max=Math.max(a.max,Math.abs(e));a.maxWidth=Math.max(a.maxWidth,br);a.admit+=br<=.02;}
for(let k=0;k<300;k++){
 const n=[6,12,24][k%3],deg=[0,.25,1,3,5][Math.floor(k/3)%5],angle=.1+1.2*rand(),nx=Math.cos(angle),ny=Math.sin(angle),q=rand()-.5;
 let ints=[],tilts=[],pos=-(n-1)*.065;for(let i=0;i<n;i++){let w=.02+.18*rand();ints.push([pos-w/2,pos+w/2]);pos+=.045+.22*rand();tilts.push((2*rand()-1)*deg*Math.PI/180);}
 const raw=ints.map(x=>x.slice()),C=oracle(merge(ints),q,nx,ny),ref=finiteUnionExact(raw,q,angle,tilts);
 const e=Math.max(...tilts.map(dt=>.5*(Math.abs(Math.cos(angle+dt)-nx)+Math.abs(Math.sin(angle+dt)-ny))));
 const hi=oracle(merge(raw.map(([l,r])=>[l-e,r+e])),q,nx,ny),lo=oracle(merge(raw.map(([l,r])=>[l+e,r-e]).filter(([l,r])=>l<=r)),q,nx,ny);
 if(ref<lo-1e-10||ref>hi+1e-10)viol++;admit+=hi-lo<=.02;N++;accum(deg,C-ref,hi-lo);
}
return {N,viol,admit,groups:Object.fromEntries(Object.entries(groups).map(([g,v])=>[g,{n:v.n,rms:Math.sqrt(v.sq/v.n),max:v.max,maxWidth:v.maxWidth,admitted:v.admit}]))};}
return stress();

function add(g,k,e){let x=((stats[g]??={})[k]??={count:0,sq:0,max:0});x.count++;x.sq+=e*e;x.max=Math.max(x.max,Math.abs(e));}
for(let k=0;k<80;k++){
 let ints=[],N=[3,6,12,24,48][k%5],pos=-(N-1)*.09;
 for(let i=0;i<N;i++){let w=.02+.26*rand();ints.push([pos-w/2,pos+w/2]);pos+=.045+.315*rand();}
 const raw=ints.length;ints=merge(ints);const A=prep(ints);let base=rand()*Math.PI/2,angle=k%20===0?0:k%20===1?1e-5:base;
 let nx=Math.cos(angle),ny=Math.sin(angle),speed=.015+.14*rand(),off=rand()-.5;
 let last=Array(16).fill(null);
 for(let t=0;t<16;t++)for(let u=0;u<16;u++){
  let x=u%4-1.5,y=Math.floor(u/4)-1.5;
  let q=x*nx+y*ny+off+t*speed;
  const ref=oracle(ints,q,nx,ny);
  const b=Math.min(Math.abs(nx),Math.abs(ny));
  const rawP=pref(A,q,nx,ny),safe=b===0||b>=.001?rawP:ref;
  if(b>0&&b<.001)nearAxis++;
  if(rawP< -1e-10||rawP>1+1e-10)rangeViolations++;
  const vals={prefixRaw:rawP,prefixGuarded:safe,MSAA4:sample(P4,A,q,nx,ny),MSAA8:sample(P8,A,q,nx,ny),MSAA16:sample(P16,A,q,nx,ny),SS64:sample(P64,A,q,nx,ny),SS256:sample(P256,A,q,nx,ny),idealA2C8:Math.round(ref*8)/8};
  // optimistic local geometry-known accumulation of 64 distinct samples, exact reprojection and no history errors; not stock TAA.
  const qv=(a)=>{let s=0;while(a){s+=.5*(a&1);a>>>=1;s*=1;}return s}; // unused, use Hammersley below
  const revbits=(i)=>{let r=0;for(let j=0;j<6;j++){r=(r<<1)|(i&1);i>>>=1;}return r;};
  const H=Array.from({length:64},(_,i)=>[(i+.5)/4,(revbits(i)+.5)/4]);vals.idealTemporal64=sample(H,A,q,nx,ny);
  // moving pixel coverage is sampled independently at current geometry. MSAA/tap values are no lighting, no renderer.
  const prev=last[u],g=ref>1e-5&&ref<1-1e-5?"mixed":"unmixed";
  groups[g]=(groups[g]??0)+1;
  for(const gg of ["all",g]){
   for(const [name,v]of Object.entries(vals)){add(gg,name,v-ref);if(prev)add(gg,name+"motion",(v-prev.vals[name])-(ref-prev.ref));}
  }
  last[u]={ref,vals};
 }
}
return {groups,nearAxis,rangeViolations,stats:Object.fromEntries(Object.entries(stats).map(([k,v])=>[k,Object.fromEntries(Object.entries(v).map(([n,q])=>[n,{n:q.count,rms:Math.sqrt(q.sq/q.count),max:q.max}]))]))};
}

console.log(JSON.stringify(experiment(),null,2));
