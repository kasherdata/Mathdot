const N=64,V=N+1,idx=(i,j)=>j*N+i,ix=(i,j)=>j*V+i,iy=(i,j)=>j*N+i;
const C=32,ri=10,ro=27;
const radial=(x,y)=>Math.max(Math.abs(x-C),Math.abs(y-C));
const mask=(x,y)=>{let t=Math.min(1,Math.max(0,(radial(x,y)-(ri+1))/(ro-ri-2)));return 1-t*t*(3-2*t)};
const ring=new Uint8Array(N*N);let rnodes=[];
for(let j=0;j<N;j++)for(let i=0;i<N;i++){let d=radial(i+.5,j+.5);if(d>ri&&d<ro){ring[idx(i,j)]=1;rnodes.push(idx(i,j));}}
function div(x,y){let d=new Float64Array(N*N);for(let j=0;j<N;j++)for(let i=0;i<N;i++)d[idx(i,j)]=x[ix(i+1,j)]-x[ix(i,j)]+y[iy(i,j+1)]-y[iy(i,j)];return d}
function neighbors(a){let i=a%N,j=Math.floor(a/N);return [[i+1,j],[i-1,j],[i,j+1],[i,j-1]].filter(([i,j])=>i>=0&&i<N&&j>=0&&j<N&&ring[idx(i,j)]).map(([i,j])=>idx(i,j))}
function addEdge(x,y,a,b,flux){let ai=a%N,aj=Math.floor(a/N),bi=b%N,bj=Math.floor(b/N);if(bi===ai+1)x[ix(bi,aj)]+=flux;else if(bi===ai-1)x[ix(ai,aj)]-=flux;else if(bj===aj+1)y[iy(ai,bj)]+=flux;else y[iy(ai,aj)]-=flux}
const par=new Int32Array(N*N).fill(-1),q=[rnodes[0]];par[q[0]]=q[0];for(let k=0;k<q.length;k++)for(let b of neighbors(q[k]))if(par[b]===-1){par[b]=q[k];q.push(b)}
const ne=rnodes.map(neighbors),dot=(a,b)=>rnodes.reduce((s,i)=>s+a[i]*b[i],0);
function lap(p){let a=new Float64Array(N*N);for(let k=0;k<rnodes.length;k++){let i=rnodes[k];for(let j of ne[k])a[i]+=p[i]-p[j];}return a;}
function stats(x,y){let d=div(x,y);let maxDiv=0,maxSpeed=0,ringSq=0,insideDiff=0,outside=0;for(let j=0;j<N;j++)for(let i=0;i<N;i++){let a=idx(i,j),fx=(x[ix(i,j)]+x[ix(i+1,j)])*.5,fy=(y[iy(i,j)]+y[iy(i,j+1)])*.5,spd=Math.hypot(fx,fy);maxDiv=Math.max(maxDiv,Math.abs(d[a]));maxSpeed=Math.max(maxSpeed,spd);if(ring[a])ringSq+=spd*spd;else if(radial(i+.5,j+.5)>=ro)outside=Math.max(outside,spd);}
return {maxDiv,maxSpeed,ringRms:Math.sqrt(ringSq/rnodes.length),outside}}
function run(seed){const psi=(i,j)=>{let a=i-C,b=j-C;return .7*b + (seed===0?0:.35*a*Math.sin(seed*.42)+2*Math.sin(.13*a+seed*.5)*Math.cos(.17*b+seed));};
let x=new Float64Array(N*V),y=new Float64Array(V*N),cx=new Float64Array(x.length),cy=new Float64Array(y.length);
for(let j=0;j<N;j++)for(let i=0;i<=N;i++){x[ix(i,j)]=(psi(i,j+1)-psi(i,j))*mask(i,j+.5);cx[ix(i,j)]=psi(i,j+1)*mask(i,j+1)-psi(i,j)*mask(i,j);}
for(let j=0;j<=N;j++)for(let i=0;i<N;i++){y[iy(i,j)]=-(psi(i+1,j)-psi(i,j))*mask(i+.5,j);cy[iy(i,j)]=-(psi(i+1,j)*mask(i+1,j)-psi(i,j)*mask(i,j));}
let d=div(x,y),rhs=new Float64Array(N*N);for(let a of rnodes)rhs[a]=-d[a];
let tx=x.slice(),ty=y.slice(),b=rhs.slice();for(let k=q.length-1;k>0;k--){let a=q[k],p=par[a];addEdge(tx,ty,a,p,b[a]);b[p]+=b[a]}
let px=x.slice(),py=y.slice(),p=new Float64Array(N*N),r=rhs.slice(),z=r.slice(),rr=dot(r,r),it=0;
for(;it<2000&&rr>1e-22;it++){let az=lap(z),al=rr/dot(z,az);for(let a of rnodes){p[a]+=al*z[a];r[a]-=al*az[a];}let nn=dot(r,r),bt=nn/rr;for(let a of rnodes)z[a]=r[a]+bt*z[a];rr=nn}
for(let a of rnodes)for(let b of neighbors(a))if(a<b)addEdge(px,py,a,b,p[a]-p[b]);
return {seed,masked:stats(x,y),tree:stats(tx,ty),curl:stats(cx,cy),projection:stats(px,py),cgIterations:it,rootResidual:b[q[0]]}}
let trials=Array.from({length:16},(_,i)=>run(i));const agg={ringCells:rnodes.length,trials:trials.length};
for(let k of ["masked","tree","curl","projection"]){agg[k]={maxDivergence:Math.max(...trials.map(a=>a[k].maxDiv)),meanRingRms:trials.reduce((s,a)=>s+a[k].ringRms,0)/trials.length,worstSpeed:Math.max(...trials.map(a=>a[k].maxSpeed)),outside:Math.max(...trials.map(a=>a[k].outside))}}
agg.cgRange=[Math.min(...trials.map(a=>a.cgIterations)),Math.max(...trials.map(a=>a.cgIterations))];console.log(JSON.stringify(agg,null,2));
