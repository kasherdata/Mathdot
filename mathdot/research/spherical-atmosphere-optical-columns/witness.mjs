const R=6360, T=6460, H=Math.sqrt((T-R)*(T+R));
const hs=[8.4,1.25];
const B=[[[.0058,.0135,.0331],[.0044,.0044,.0044]],[[.06,.081,.12],[.0217*.69,.0217*.729,.0217*.812]],[[.0058,.0135,.0331],[.035,.045,.065]],[[.003,.001,.009],[.001,.002,.001]]];
const gx=[.1834346424956498,.525532409916329,.7966664774136267,.9602898564975363];
const gw=[.362683783378362,.3137066458778873,.2223810344533745,.1012285362903763];
function ray(r,mu){const q=r*mu,delta=(T-r)*(T+r),s=Math.sqrt(Math.max(0,q*q+delta));let d=q>=0?(delta===0?0:delta/(s+q)):s-q;return {r,q,d};}
function geom(u,v){const rho=v*H,r=Math.hypot(R,rho),lo=T-r,hi=rho+H,d=lo+(hi-lo)*u;if(d===0)return ray(r,1);return {r,q:((T-r)*(T+r)-d*d)/(2*d),d};}
function height(a,t){const v=(a.r-R)*(a.r+R)+2*a.q*t+t*t;const rad=Math.sqrt(Math.max(0,R*R+v));return [v/(rad+R),(a.q+t)/rad];}
function trans(c,b){return b[0].map((v,i)=>Math.exp(-v*c[0]-b[1][i]*c[1]));}
function integrate(a,hs= [8.4,1.25],N=32){let c=hs.map(()=>0);for(let i=0;i<N;i++){let lo=a.d*i/N,hi=a.d*(i+1)/N,m=(lo+hi)/2,h=(hi-lo)/2;for(let j=0;j<4;j++){let p=height(a,m-h*gx[j])[0],q=height(a,m+h*gx[j])[0];for(let k=0;k<hs.length;k++)c[k]+=h*gw[j]*(Math.exp(-p/hs[k])+Math.exp(-q/hs[k]));}}return c;}
function expLine(x,y,L){let diff=Math.abs(x-y);return L*Math.exp(Math.max(x,y))*(diff===0?1:-Math.expm1(-diff)/diff);}
function cell(a,l,r,hs){const mid=(l+r)/2,L=r-l,h0=height(a,l)[0],h1=height(a,r)[0],[hm,s]=height(a,mid);let low=[],high=[];for(let H of hs){let lo=expLine(-h0/H,-h1/H,L),hi=Math.min(L,expLine(-(hm-s*L/2)/H,-(hm+s*L/2)/H,L));low.push(Math.min(lo,hi));high.push(Math.max(lo,hi));}return {l,r,low,high};}
function enclosed(a,b,eps,maxCells=256,hs=[8.4,1.25]){let cs=[cell(a,0,a.d,hs)];const turn=-a.q;if(turn>0&&turn<a.d)cs=[cell(a,0,turn,hs),cell(a,turn,a.d,hs)];let lo=[0,0],hi=[0,0];for(let c of cs)for(let j=0;j<2;j++){lo[j]+=c.low[j];hi[j]+=c.high[j];}
const widths=()=>{let tl=trans(hi,b),th=trans(lo,b);return [tl,th,Math.max(...tl.map((x,i)=>th[i]-x))];};let evals=cs.length*3;
while(cs.length<maxCells&&widths()[2]>2*eps){let idx=0,mx=-1;for(let i=0;i<cs.length;i++){let c=cs[i],w=(c.high[0]-c.low[0])*Math.max(...b[0])+(c.high[1]-c.low[1])*Math.max(...b[1]);if(w>mx){mx=w;idx=i;}}
let c=cs[idx],m=(c.l+c.r)/2,n=cell(a,c.l,m,hs),k=cell(a,m,c.r,hs);evals+=6;cs[idx]=n;cs.push(k);for(let j=0;j<2;j++){lo[j]+=n.low[j]+k.low[j]-c.low[j];hi[j]+=n.high[j]+k.high[j]-c.high[j];}}
let [tl,th,width]=widths();return {lo,hi,tl,th,width,cells:cs.length,evals,accept:width<=2*eps};}
function half(x){if(x===0)return x;let ex=Math.floor(Math.log2(Math.abs(x))),step=2**Math.max(-24,ex-10),v=x/step;let n=Math.floor(v),f=v-n;let k=f===.5?(n%2===0?n:n+1):Math.round(v);return k*step;}
function Lut(w,h){this.w=w;this.h=h;this.c=new Float64Array(w*h*2);this.q=new Float64Array(w*h*2);this.log=new Float64Array(w*h*2);this.direct=B.map(()=>new Float64Array(w*h*3));this.direct32=B.map(()=>new Float32Array(w*h*3));for(let y=0;y<h;y++)for(let x=0;x<w;x++){let i=y*w+x,a=geom(x/(w-1),y/(h-1)),c=integrate(a,hs,32);for(let j=0;j<2;j++){this.c[2*i+j]=c[j];this.q[2*i+j]=half(c[j]);this.log[2*i+j]=half(Math.log1p(c[j]/hs[j]));}for(let k=0;k<B.length;k++){let t=trans(c,B[k]);for(let j=0;j<3;j++){this.direct[k][3*i+j]=half(t[j]);this.direct32[k][3*i+j]=t[j];}}}}
function sample(lut,a,n,u,v){let s=u*(lut.w-1),t=v*(lut.h-1),x=Math.floor(s),y=Math.floor(t);let xx=Math.min(x+1,lut.w-1),yy=Math.min(y+1,lut.h-1),fx=s-x,fy=t-y;let out=[];for(let j=0;j<n;j++){const g=(x,y)=>a[(y*lut.w+x)*n+j];out.push((1-fy)*((1-fx)*g(x,y)+fx*g(xx,y))+fy*((1-fx)*g(x,yy)+fx*g(xx,yy)));}return out;}
function uv(a){let rho=Math.sqrt(Math.max(0,(a.r-R)*(a.r+R))),lo=T-a.r,hi=rho+H;return [Math.max(0,Math.min(1,(a.d-lo)/(hi-lo))),Math.max(0,Math.min(1,rho/H))];}
let seed=208198;function rng(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}
function stat(){return {n:0,mean:0,max:0,large:0};}function add(s,a,b){for(let i=0;i<a.length;i++){let e=Math.abs(a[i]-b[i]);s.n++;s.mean+=e;s.max=Math.max(s.max,e);s.large+=e>.001;}}
function done(s){return {...s,mean:s.mean/s.n};}
function makeQueries(){let q=[];for(let i=0;i<3000;i++){let u=rng(),v=rng();q.push({u,v,kind:'uniform-map'});}for(let i=0;i<2000;i++){let r=R+100*rng()**3,limit=-Math.sqrt(Math.max(0,1-(R/r)**2)),mu=limit+(1-limit)*rng(),a=ray(r,mu),[u,v]=uv(a);q.push({u,v,kind:'physical'});}for(let i=0;i<2000;i++){let r=R+100*rng()**3,limit=-Math.sqrt(Math.max(0,1-(R/r)**2)),mu=Math.min(1,limit+(1-limit)*rng()**5),a=ray(r,mu),[u,v]=uv(a);q.push({u,v,kind:'horizon'});}for(let i=0;i<1024;i++){let a=ray(R,i/1023),[u,v]=uv(a);q.push({u,v,kind:'ground'});}return q;}
function main(){
let queries=makeQueries(),ref=queries.map(q=>integrate(geom(q.u,q.v),hs,64));
let conv=stat(),native=stat(),nativeHorizon=stat(),species=[stat(),stat()],bounds={n:0,accepted:0,viol:0,refinementViol:0,cells:0,evals:0,maxcells:0,maxwidth:0},tol=1e-4;
for(let i=0;i<queries.length;i++){let q=queries[i],a=geom(q.u,q.v),g=ref[i],g2=integrate(a,hs,32);add(conv,g,g2);if(q.kind==='ground'){let mu=a.q/a.r,mass=1/(Math.max(0,mu)+.15*(3.885+54.5*Math.max(0,mu))**-1.253),c=hs.map(h=>mass*h);
for(let j=0;j<2;j++)add(species[j],[c[j]],[g[j]]);add(native,trans(c,B[1]),trans(g,B[1]));if(mu<.05)add(nativeHorizon,trans(c,B[1]),trans(g,B[1]));}
if(i%4===0){let b=B[i%4===0?Math.floor(i/4)%B.length:0],en=enclosed(a,b,tol),gt=trans(g,b);bounds.n++;bounds.accepted+=en.accept;bounds.cells+=en.cells;bounds.evals+=en.evals;bounds.maxcells=Math.max(bounds.maxcells,en.cells);bounds.maxwidth=Math.max(bounds.maxwidth,en.width);for(let j=0;j<2;j++)bounds.refinementViol+=g[j]<en.lo[j]-1e-7||g[j]>en.hi[j]+1e-7;for(let j=0;j<3;j++)bounds.viol+=gt[j]<en.tl[j]-1e-10||gt[j]>en.th[j]+1e-10;}}
console.log(JSON.stringify({queries:queries.length,referenceConvergence:done(conv),godotGround:done(native),godotNearHorizon:done(nativeHorizon),groundSpecies:species.map(done),bounds:{...bounds,meanCells:bounds.cells/bounds.n,meanEvaluations:bounds.evals/bounds.n}}));
for(let [w,h] of [[64,16],[128,32],[256,64]]){let l=new Lut(w,h),stats={};for(let i=0;i<queries.length;i++){let q=queries[i],g=ref[i];let C=sample(l,l.c,2,q.u,q.v),Q=sample(l,l.q,2,q.u,q.v),L=sample(l,l.log,2,q.u,q.v).map((x,j)=>Math.expm1(x)*hs[j]);for(let k=0;k<B.length;k++){let b=B[k],truth=trans(g,b),d=sample(l,l.direct[k],3,q.u,q.v),d32=sample(l,l.direct32[k],3,q.u,q.v),c=trans(C,b),r=trans(Q,b),log=trans(L,b);let key=q.kind+' '+k;if(!stats[key])stats[key]=[stat(),stat(),stat(),stat(),stat()];[d,d32,c,r,log].forEach((v,j)=>add(stats[key][j],v,truth));}}console.log(JSON.stringify({w,h,stats:Object.fromEntries(Object.entries(stats).map(([key,s])=>[key,s.map(done)]))}));}
}
main();
function stress(){
 let summary=[];let q=makeQueries();
 for(let hs2 of [[8.4,1.25],[8.4,.08],[20,3],[.2,.08]])for(let cap of [8,32,256]){
 let z={hs:hs2,cap,n:0,accept:0,viol:0,columnViol:0,referenceDifference:0,maxWidth:0,meanLeaves:0,maxLeaves:0};
 for(let i=0;i<q.length;i+=23){let p=q[i],a=geom(p.u,p.v),b=B[i%B.length],g=integrate(a,hs2,512),g0=integrate(a,hs2,256),t=trans(g,b),en=enclosed(a,b,1e-4,cap,hs2);
 z.n++;z.accept+=en.accept;z.meanLeaves+=en.cells;z.maxLeaves=Math.max(z.maxLeaves,en.cells);z.maxWidth=Math.max(z.maxWidth,en.width);
 for(let j=0;j<2;j++){z.referenceDifference=Math.max(z.referenceDifference,Math.abs(g[j]-g0[j]));z.columnViol+=g[j]<en.lo[j]-1e-7||g[j]>en.hi[j]+1e-7;}
 for(let j=0;j<3;j++)z.viol+=t[j]<en.tl[j]-1e-10||t[j]>en.th[j]+1e-10;}
 z.meanLeaves/=z.n;summary.push(z);
 }
 console.log(JSON.stringify({adversarial:summary}));
}
stress();
function skyProxy(){
 const l=new Lut(256,64),results=[stat(),stat(),stat(),stat()],rel=[stat(),stat(),stat(),stat()],outer=stat();let blocked=0,nearTangent=0,corrected=0,worse=0,queries=0;
 function compute(r,mu,smu,phi,k,N){
 let a=ray(r,mu),vx=Math.sqrt(Math.max(0,1-mu*mu)),sx=Math.sqrt(Math.max(0,1-smu*smu))*Math.cos(phi),costheta=mu*smu+vx*sx,pr=3/(16*Math.PI)*(1+costheta*costheta),g=.8,pm=(1-g*g)/(4*Math.PI*(1+g*g-2*g*costheta)**1.5),b=B[k],acc=Array.from({length:5},()=>[0,0,0]);
 for(let i=0;i<N;i++){let lo=a.d*i/N,hi=a.d*(i+1)/N,m=(lo+hi)/2,hh=(hi-lo)/2;for(let j=0;j<4;j++)for(let sign of [-1,1]){let t=m+sign*hh*gx[j],heightS=height(a,t)[0],rr=R+heightS,qs=(r+mu*t)*smu+vx*t*sx,impactDelta=(rr-R)*(rr+R)-qs*qs;
 if(qs<0&&Math.abs(impactDelta)<1e-7){nearTangent++;continue;}
 if(qs<0&&impactDelta<0){blocked++;continue;}
 const sun=ray(rr,qs/rr),[u,v]=uv(sun),sunTruth=trans(integrate(sun,hs,32),b),sunDirect=sample(l,l.direct[k],3,u,v),sun32=sample(l,l.direct32[k],3,u,v),sunCol=trans(sample(l,l.q,2,u,v),b),sunLog=trans(sample(l,l.log,2,u,v).map((x,j)=>Math.expm1(x)*hs[j]),b),view=trans(integrate({...a,d:t},hs,16),b);
 const rho=hs.map(h=>Math.exp(-heightS/h)),w=hh*gw[j];
 [sunTruth,sunDirect,sun32,sunCol,sunLog].forEach((sv,v)=>{for(let c=0;c<3;c++)acc[v][c]+=w*view[c]*sv[c]*(b[0][c]*rho[0]*pr+b[1][c]*rho[1]*pm);});}}
 return acc;}
 for(let altitude of [0,1,10,50])for(let mu of [.005,.03,.15,.5,.9,1])for(let smu of [-.08,.01,.12,.8])for(let phi of [0,Math.PI*.7])for(let k of [0,2]){
 let a=compute(R+altitude,mu,smu,phi,k,8);queries++;
 for(let j=1;j<5;j++){add(results[j-1],a[j],a[0]);let denom=Math.max(...a[0],1e-8);add(rel[j-1],a[j].map(x=>x/denom),a[0].map(x=>x/denom));}
 let e1=Math.max(...a[1].map((x,i)=>Math.abs(x-a[0][i]))),e4=Math.max(...a[4].map((x,i)=>Math.abs(x-a[0][i])));corrected+=e4<e1;worse+=e4>e1;
 if(queries%16===0){let b=compute(R+altitude,mu,smu,phi,k,32);add(outer,b[0],a[0]);}
 }
 console.log(JSON.stringify({singleScattering:{queries,blocked,nearTangent,absolute:results.map(done),normalized:rel.map(done),outerCheck:done(outer),logBetter:corrected,logWorse:worse}}))
}
skyProxy();
function equalBudget(){seed=208198;let q=makeQueries(),g=q.map(p=>integrate(geom(p.u,p.v),hs,64));let out=[];for(let [w,h] of [[384,64],[256,96],[512,64]]){let l=new Lut(w,h),s=[stat(),stat(),stat()];for(let i=0;i<q.length;i++){let p=q[i],q0=sample(l,l.q,2,p.u,p.v),q1=sample(l,l.log,2,p.u,p.v).map((x,j)=>Math.expm1(x)*hs[j]);for(let k=0;k<B.length;k++){let truth=trans(g[i],B[k]);add(s[0],sample(l,l.direct[k],3,p.u,p.v),truth);add(s[1],trans(q0,B[k]),truth);add(s[2],trans(q1,B[k]),truth);}}out.push({w,h,bytes:w*h*4,stats:s.map(done)});}console.log(JSON.stringify({equalBudget:out}));}
equalBudget();
