/* Research-only V8 fixture. Synthetic nonnegative symmetric conductance graphs. */
const run = ()=>{
const R=seed=>{let x=seed|0;return()=>{x^=x<<13;x^=x>>>17;x^=x<<5;return(x>>>0)/4294967296}};
const F=['point_weak','cluster_medium','signed_medium','stiff_local','dense','heldout'], EPS=1e-4;
function setup(fam,seed){
let rng=R(seed+7919*(F.indexOf(fam)+1)),held=fam==='heldout',W=held?37:48,H=held?53:48,N=W*H,tau=fam==='point_weak'?.15:fam==='cluster_medium'?.6:fam==='signed_medium'?1.5:fam==='stiff_local'?25:fam==='dense'?.6:1.2,M=Float64Array.from({length:N},()=>held?.5+1.5*rng():1),adj=Array.from({length:N},()=>[]),D=Float64Array.from(M),edges=0;
function edge(i,j,w){w*=tau;adj[i].push([j,w]);adj[j].push([i,w]);D[i]+=w;D[j]+=w;edges+=2}
for(let y=0;y<H;y++)for(let x=0;x<W;x++){let i=y*W+x;if(x+1<W)edge(i,i+1,(held?.15:.25)+(held?.25:1.5)*rng());if(y+1<H)edge(i,i+W,(held?1.8:.25)+(held?1.8:1.5)*rng());if(held&&x+1<W&&y+1<H&&rng()<.35)edge(i,i+W+1,.1+rng())}
let b=new Float64Array(N),sx=Math.floor(rng()*(W-12))+6,sy=Math.floor(rng()*(H-12))+6,put=(x,y,v)=>b[y*W+x]+=M[y*W+x]*v;
if(fam==='dense'){for(let i=0;i<N;i++)b[i]=M[i]*(2*rng()-1)}
else if(fam==='signed_medium'){for(let k=0;k<20;k++)put(Math.floor(rng()*W),Math.floor(rng()*H),2*rng()-1)}
else if(fam==='point_weak'||fam==='stiff_local'){put(sx,sy,1)}
else {let n=held?12:7;for(let k=0;k<n;k++)put(sx+Math.floor(7*rng())-3,sy+Math.floor(7*rng())-3,2*rng()-1)}
let support=[];for(let i=0;i<N;i++)if(b[i]!==0)support.push(i);
let rho=0;for(let i=0;i<N;i++)rho=Math.max(rho,(D[i]-M[i])/D[i]);return{N,W,H,M,D,adj,b,support,edges,rho}}
function ax(g,x){let y=new Float64Array(g.N);for(let i=0;i<g.N;i++){let s=g.M[i]*x[i];for(let [j,w]of g.adj[i])s+=w*(x[i]-x[j]);y[i]=s}return y}
function rnorm(g,x){let a=ax(g,x),r=0;for(let i=0;i<g.N;i++)r=Math.max(r,Math.abs(g.b[i]-a[i])/g.M[i]);return r}
function diff(a,b){let d=0;for(let i=0;i<a.length;i++)d=Math.max(d,Math.abs(a[i]-b[i]));return d}
function pcg(g,tol){
let {N,M,D,b,edges}=g,x=new Float64Array(N),r=Float64Array.from(b),z=Float64Array.from(r,(v,i)=>v/D[i]),p=Float64Array.from(z),rz=0,work=0,it=0;
for(let i=0;i<N;i++)rz+=r[i]*z[i];for(let k=0;k<2000;k++){let rm=0;for(let i=0;i<N;i++)rm=Math.max(rm,Math.abs(r[i])/M[i]);if(rm<=tol*.98){let rr=rnorm(g,x);work+=edges;if(rr<=tol)return{x,work,it,r:rr};let a=ax(g,x);work+=edges;for(let i=0;i<N;i++){r[i]=b[i]-a[i];z[i]=r[i]/D[i];p[i]=z[i]}rz=0;for(let i=0;i<N;i++)rz+=r[i]*z[i]}
let u=ax(g,p);work+=edges;let pu=0;for(let i=0;i<N;i++)pu+=p[i]*u[i];if(!(pu>0))throw Error('PCG broken');let alpha=rz/pu,newrz=0;for(let i=0;i<N;i++){x[i]+=alpha*p[i];r[i]-=alpha*u[i];z[i]=r[i]/D[i];newrz+=r[i]*z[i]}let beta=newrz/rz;for(let i=0;i<N;i++)p[i]=z[i]+beta*p[i];rz=newrz;it++}throw Error('PCG iteration cap')}
function push(g,tol,{force=false,cap=8*g.edges}={}){
let {N,M,D,b,adj,support,edges,rho}=g;if(!force&&(support.length>N/8||rho>.98))return{accepted:false,why:'precheck',work:0};let x=new Float64Array(N),r=Float64Array.from(b),queued=new Uint8Array(N),Q=[],work=0,updates=0,h=0,threshold=.95*tol;
if(!force&&support.length>1){let seen=new Uint8Array(N),pending=new Set(support);let queue=[[support[0],0]],head=0;seen[support[0]]=1;pending.delete(support[0]);while(head<queue.length&&pending.size){let [i,d]=queue[head++];if(d===12)continue;work+=adj[i].length;for(let [j]of adj[i])if(!seen[j]){seen[j]=1;pending.delete(j);queue.push([j,d+1])}}if(pending.size)return{accepted:false,why:'locality',work}}
function enqueue(i){if(!queued[i]&&Math.abs(r[i])/M[i]>threshold){queued[i]=1;Q.push(i)}}
for(let i of support)enqueue(i);
while(h<Q.length){let i=Q[h++];queued[i]=0;if(Math.abs(r[i])/M[i]<=threshold)continue;let count=adj[i].length;if(work+count+edges>cap)return{accepted:false,why:'budget',work,updates};let d=r[i]/D[i];x[i]+=d;r[i]=0;updates++;work+=count;for(let [j,w]of adj[i]){r[j]+=w*d;enqueue(j)}}
let actual=rnorm(g,x);work+=edges;if(actual>tol)return{accepted:false,why:'audit',work,updates,r:actual};return{accepted:true,x,work,updates,r:actual}}
let rows={},violations=0;for(let fam of F){let s={tested:0,accepted:0,precheck:0,budget:0,audit:0,locality:0,localWork:0,pcgWork:0,totalHybridWork:0,pcgOnAccepted:0,localWorkOnAccepted:0,localMaxR:0,localMaxE:0,pcgMaxR:0,pcgMaxE:0,refMaxR:0,forcedWork:0,forcedPCGWork:0,forcedCases:0,forcedAccepted:0,forcedMaxError:0};for(let seed=1;seed<=24;seed++){let g=setup(fam,seed),ref=pcg(g,1e-11),b=pcg(g,EPS),p=push(g,EPS);s.tested++;s.refMaxR=Math.max(s.refMaxR,ref.r);s.pcgWork+=b.work;s.pcgMaxR=Math.max(s.pcgMaxR,b.r);let be=diff(b.x,ref.x);s.pcgMaxE=Math.max(s.pcgMaxE,be);if(be>b.r+ref.r+1e-10)violations++;s.localWork+=p.work;if(p.accepted){s.accepted++;s.localWorkOnAccepted+=p.work;s.pcgOnAccepted+=b.work;s.totalHybridWork+=p.work;s.localMaxR=Math.max(s.localMaxR,p.r);let e=diff(p.x,ref.x);s.localMaxE=Math.max(s.localMaxE,e);if(e>p.r+ref.r+1e-10||e>EPS+1e-10)violations++}else{s[p.why]++;s.totalHybridWork+=p.work+b.work}
if((fam==='stiff_local'||fam==='dense')&&seed<=3){let f=push(g,EPS,{force:true,cap:200*g.edges});s.forcedCases++;s.forcedWork+=f.work;s.forcedPCGWork+=b.work;if(f.accepted){s.forcedAccepted++;let e=diff(f.x,ref.x);s.forcedMaxError=Math.max(s.forcedMaxError,e);if(e>f.r+ref.r+1e-10)violations++}}
}rows[fam]={...s,workRatio:s.totalHybridWork/s.pcgWork,acceptedRatio:s.localWorkOnAccepted/s.pcgOnAccepted,forcedRatio:s.forcedWork/s.forcedPCGWork}}
let W=48,H=48,N=W*H,M=new Float64Array(N).fill(1),D=new Float64Array(N).fill(3.4),b=new Float64Array(N).fill(1),adj=Array.from({length:N},(_,i)=>{let x=i%W,y=i/W|0;return [[y*W+(x+1)%W,.6],[y*W+(x+W-1)%W,.6],[((y+1)%H)*W+x,.6],[((y+H-1)%H)*W+x,.6]]}),flat={N,M,D,b,adj,support:Array.from({length:N},(_,i)=>i),edges:4*N,rho:2.4/3.4};let flatPCG=pcg(flat,EPS),flatForce=push(flat,EPS,{force:true,cap:200*flat.edges}),flatGate=push(flat,EPS);let flatControl={pcgWork:flatPCG.work,forcedAccepted:flatForce.accepted,forcedWork:flatForce.work,forcedRatio:flatForce.work/flatPCG.work,forcedErr:flatForce.accepted?diff(flatForce.x,b):null,gated:flatGate.why};return{summary:{violations,flatControl,negativeWeightCounterexample:{A:[[.6,.4],[.4,.6]],r:[1,-1],solution:[5,-5],rowSum:1,residualLInf:1,errorLInf:5},eps:EPS},rows}
};
const report = run();
console.log(JSON.stringify(report, null, 2));
if (report.summary.violations !== 0 || report.summary.flatControl.gated !== 'precheck') process.exitCode = 1;
