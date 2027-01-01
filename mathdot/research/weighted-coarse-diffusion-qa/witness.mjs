
function run(){
let seed=846741;const rand=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
const N=144,C=12,K=12,tau=.4,tol=.001;
const arr=(n,f)=>Array.from({length:n},(_,i)=>f(i));const zeros=n=>arr(n,()=>0);
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
const max=(a,b,m)=>Math.max(...a.map((x,i)=>Math.abs(x-b[i])/(m?m[i]:1)));
function graph(kind){
 const pattern=arr(K,()=>.25+rand()*1.75), scale=arr(C,()=>.5+rand()), m=arr(N,i=>kind.startsWith("paired")?pattern[i%K]*scale[Math.floor(i/K)]:.25+rand()*1.75), g=arr(N,()=>new Map());
 function add(i,j,w){g[i].set(j,(g[i].get(j)||0)+w);g[j].set(i,(g[j].get(i)||0)+w)}
 for(let a=0;a<C;a++){
  for(let i=a*K;i<(a+1)*K-1;i++)add(i,i+1,.3+2*rand());
  for(let b of [a%4<3?a+1:-1,a<8?a+4:-1])if(b>=0){
   const p={exact:0,weak:.0002,moderate:.02,strong:.5}[kind];
   if(kind.startsWith("paired"))for(let j=0;j<K;j++)add(a*K+j,b*K+j,pattern[j]*.8*(1+(kind==="paired_exact"?0:.0002)*(2*rand()-1)));
   else if(kind==="sparse")for(let j=0;j<K;j++)add(a*K+j,b*K+j,.1+2*rand());
   else for(let i=a*K;i<(a+1)*K;i++)for(let j=b*K;j<(b+1)*K;j++)add(i,j,.04*m[i]*m[j]*(1+p*(2*rand()-1)));
  }
 }
 return {m,g:g.map(x=>Array.from(x))};
}
function setup({m,g}){
 let M=zeros(C),Q=arr(C,()=>zeros(C)),qi=arr(N,()=>zeros(C));
 for(let i=0;i<N;i++){let a=Math.floor(i/K);M[a]+=m[i];for(let [j,w]of g[i]){let b=Math.floor(j/K);if(b!==a){Q[a][b]+=w;qi[i][b]+=w/m[i]}}}
 Q=Q.map((row,a)=>row.map(w=>w/M[a]));
 let lo=arr(C,()=>arr(C,()=>Infinity)),hi=arr(C,()=>arr(C,()=>-Infinity));
 for(let i=0;i<N;i++){let a=Math.floor(i/K);for(let b=0;b<C;b++){let e=qi[i][b]-Q[a][b];lo[a][b]=Math.min(lo[a][b],e);hi[a][b]=Math.max(hi[a][b],e)}}
 return {M,Q,lo,hi};
}
function op(g,x){return x.map((v,i)=>{let r=g.m[i]*v;for(let [j,w] of g.g[i])r+=tau*w*(v-x[j]);return r})}
function cop(s,x){return x.map((v,a)=>s.M[a]*(v+tau*s.Q[a].reduce((p,q,b)=>p+q*(v-x[b]),0)))}
function pcg(apply,b,diag,m,eps,start){
 let x=start.slice(),ax=apply(x),r=b.map((v,i)=>v-ax[i]),z=r.map((v,i)=>v/diag[i]),p=z.slice(),rz=dot(r,z),i=0;
 let zero=zeros(b.length);while(max(r,zero,m)>eps&&i<300){
  let ap=apply(p),a=rz/dot(p,ap);x=x.map((v,j)=>v+a*p[j]);r=r.map((v,j)=>v-a*ap[j]);z=r.map((v,j)=>v/diag[j]);let nr=dot(r,z),beta=nr/rz;p=z.map((v,j)=>v+beta*p[j]);rz=nr;i++;
 }
 return {x,i,work:i+2,residual:max(b,apply(x),m)};
}
let rows=[],violations=0;
for(let kind of ["exact","weak","moderate","strong","sparse","paired_exact","paired_weak"])for(let rep=0;rep<4;rep++){
 let g=graph(kind),s=setup(g),edges=g.g.reduce((a,v)=>a+v.length,0);
 const da=g.m.map((v,i)=>v+tau*g.g[i].reduce((s,[j,w])=>s+w,0)),dc=s.M.map((v,a)=>v*(1+tau*s.Q[a].reduce((s,w)=>s+w,0)));
 const cE=s.Q.reduce((z,v)=>z+v.filter(x=>x!==0).length,0);
 for(let mode of ["constant","smooth","rough","point"]){
  let initial=arr(N,i=>mode==="point"?(i===67?1:0):mode==="constant"?1:Math.sin(Math.floor(i/K)*.45)+(mode==="rough"?.2*(2*rand()-1):0));
  let x=initial.slice(),v=initial.slice(),cum=0;
  for(let t=0;t<10;t++){
   // reference & direct/warm baseline all use a previous-state initial guess where applicable.
   x=pcg(y=>op(g,y),x.map((z,i)=>z*g.m[i]),da,g.m,1e-11,x).x;
   let b=v.map((z,i)=>z*g.m[i]),bar=zeros(C);
   for(let i=0;i<N;i++)bar[Math.floor(i/K)]+=b[i];bar=bar.map((z,a)=>z/s.M[a]);
   let c=pcg(y=>cop(s,y),bar.map((z,a)=>z*s.M[a]),dc,s.M,1e-11,bar);
   let lift=arr(N,i=>c.x[Math.floor(i/K)]);
   let d=cop(s,c.x).map((z,a)=>bar[a]-z/s.M[a]),mx=arr(C,()=>-Infinity),mn=arr(C,()=>Infinity);
   for(let i=0;i<N;i++){let a=Math.floor(i/K),e=v[i]-bar[a];mx[a]=Math.max(mx[a],e);mn[a]=Math.min(mn[a],e)}
   let bound=0;for(let a=0;a<C;a++){let l=mn[a]+d[a],h=mx[a]+d[a];for(let j=0;j<C;j++){let f=-tau*(c.x[a]-c.x[j]),u=f*s.lo[a][j],w=f*s.hi[a][j];l+=Math.min(u,w);h+=Math.max(u,w)}bound=Math.max(bound,Math.abs(l),Math.abs(h))}
   let res=max(b,op(g,lift),g.m);if(res>bound+1e-10)violations++;
   let direct=pcg(y=>op(g,y),b,da,g.m,tol*.098,v),warm=pcg(y=>op(g,y),b,da,g.m,tol*.098,lift);
   let take=bound<=tol/10 && cum+bound<=tol;
   if(take){cum+=bound;v=lift}else{v=direct.x;cum+=direct.residual}
   let err=max(x,v);if(err>cum+1e-8)violations++;
   rows.push({kind,mode,t,bound,res,take,err,cum,base:direct.work,warm:warm.work,coarse:c.work,cE,edges,N,C});
  }
 }
}
return {rows,violations};
}

const data=run(), groups={};
for(const r of data.rows){
 let k=r.kind+"/"+r.mode;let s=groups[k]??={n:0,accepted:0,exactAuditAccepts:0,maxbound:0,maxerr:0,base:0,hybrid:0,warm:0,hybridSparseModel:0,warmSparseModel:0,setup:0};
 s.n++;s.accepted+=Number(r.take);s.exactAuditAccepts+=Number(r.res<=.0001);s.maxbound=Math.max(s.maxbound,r.bound);s.maxerr=Math.max(s.maxerr,r.err);
 let fine=r.edges+r.N,over=2*r.N+2*r.C*r.C;
 let c=r.coarse*(r.C*r.C+r.C)+over,cs=r.coarse*(r.cE+r.C)+over;
 s.base+=r.base*fine;s.hybrid+=c+(r.take?0:r.base*fine);s.warm+=c+r.warm*fine;s.hybridSparseModel+=cs+(r.take?0:r.base*fine);s.warmSparseModel+=cs+r.warm*fine;
 if(r.t===0)s.setup+=r.edges+r.N+2*r.N*r.C+r.C*r.C;
}
const result={cases:data.rows.length,violations:data.violations,accepted:data.rows.filter(x=>x.take).length,maxError:Math.max(...data.rows.map(x=>x.err)),maxCumulative:Math.max(...data.rows.map(x=>x.cum)),groups};
if(result.violations!==0||result.cases!==1120||result.maxCumulative>0.001)throw Error("unexpected result");
console.log(JSON.stringify(result,null,2));