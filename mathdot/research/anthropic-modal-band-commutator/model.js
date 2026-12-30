// Original finite modal SPD block experiment. No engine solver code.
const zeros=n=>Array(n).fill(0),mat=n=>Array.from({length:n},()=>zeros(n)),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.hypot(...a),add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,s)=>a.map(x=>x*s),mv=(A,x)=>A.map(r=>dot(r,x));
function chol(A){
 const n=A.length,L=mat(n);for(let i=0;i<n;i++)for(let j=0;j<=i;j++){let v=A[i][j];for(let k=0;k<j;k++)v-=L[i][k]*L[j][k];if(i===j){if(!(v>0))throw Error('nonSPD');L[i][j]=Math.sqrt(v);}else L[i][j]=v/L[j][j];}return L;
}
function lower(L,b){let y=zeros(b.length);for(let i=0;i<b.length;i++){let z=b[i];for(let j=0;j<i;j++)z-=L[i][j]*y[j];y[i]=z/L[i][i];}return y;}
function solve(L,b){let y=lower(L,b),x=zeros(b.length);for(let i=b.length-1;i>=0;i--){let z=y[i];for(let j=i+1;j<b.length;j++)z-=L[j][i]*x[j];x[i]=z/L[i][i];}return x;}
function energy(L,x){return norm(x.map((_,i)=>x.slice(i).reduce((s,v,j)=>s+L[i+j][i]*v,0)));}
function generate(seed,n,kind){
 let s=seed;const rand=()=>((s=(Math.imul(s,1664525)+1013904223)>>>0)/4294967296),rr=()=>rand()-.5;
 let D=Array.from({length:n},(_,i)=>1+50*(i/(n-1))**2),H=mat(n);for(let i=0;i<n;i++)H[i][i]=1;
 const factors=[];const trueBands=[];for(let i=0;i<n;){let size=Math.min(n-i,3+Math.floor(rand()*9));trueBands.push([i,i+size]);i+=size;}
 function rank(v,w){factors.push({v:v.map(x=>x*Math.sqrt(Math.abs(w))),sign:Math.sign(w)});for(let i=0;i<n;i++)if(v[i]!==0)for(let j=0;j<n;j++)if(v[j]!==0)H[i][j]+=w*v[i]*v[j];}
 if(kind==='downdate'){let v=unit(zeros(n).map(rr));rank(v,-.998);}
 else if(kind==='broad'){for(let i=0;i<Math.ceil(n/4);i++)rank(unit(zeros(n).map(rr)),.7+.9*rand());}
 else if(kind==='attachment'){for(let i=0;i<4;i++){let x=.1+rand()*.5;rank(unit(zeros(n).map((_,j)=>Math.sin((j+1)*x))),2+5*rand());}}
 else{
  for(const [a,b] of trueBands){for(let k=0;k<3;k++){let v=zeros(n);for(let i=a;i<b;i++)v[i]=rr();rank(unit(v),.1+.8*rand());}}
  if(kind==='weak'||kind==='moderate'||kind==='strong'){const w=kind==='weak'?.0015:kind==='moderate'?.025:.2;for(let k=0;k<6;k++)rank(unit(zeros(n).map(rr)),w);}
 }
 const A=H.map((r,i)=>r.map((v,j)=>v*Math.sqrt(D[i]*D[j]))),rhs=Array.from({length:4},(_,k)=>zeros(n).map((_,j)=>k===0?rr():k===1?(j<n/4?rr():0):k===2?(j>3*n/4?rr():0):Math.sin(j*.34)*rr()));
 return {A,D,H,trueBands,rhs,factors,mu:Math.min(...D)*(kind==='downdate'?.002:1)};
}
const unit=a=>mul(a,1/norm(a));
// H normalized to actual diagonal to compare coordinate scales; all ordered finite coefficients.
function weights(A){const n=A.length;return A.map((r,i)=>r.map((v,j)=>i===j?0:v*v/(A[i][i]*A[j][j])));}
function partition(A,K,mode){
 const n=A.length,W=weights(A),cut=zeros(n+1),within=Array.from({length:n},()=>zeros(n+1));
 const diff=zeros(n+2);for(let i=0;i<n;i++)for(let j=i+1;j<n;j++){diff[i+1]+=2*W[i][j];diff[j+1]-=2*W[i][j];}for(let k=1;k<=n;k++)cut[k]=cut[k-1]+diff[k];for(let k=1;k<n;k++)if(cut[k]<1e-12){let z=0;for(let i=0;i<k;i++)for(let j=k;j<n;j++)z+=2*W[i][j];cut[k]=z;}
 for(let a=0;a<n;a++){let v=0;for(let b=a+1;b<=Math.min(n,a+K);b++){for(let i=a;i<b-1;i++)v+=2*W[i][b-1];within[a][b]=v;}}
 if(mode==='fixed'){let p=[];for(let i=0;i<n;i+=K)p.push([i,Math.min(n,i+K)]);return {p,cut,W};}
 let dp=Array(n+1).fill(Infinity),tie=Array(n+1).fill(Infinity),prev=zeros(n+1);dp[0]=0;tie[0]=0;
 for(let b=1;b<=n;b++)for(let a=Math.max(0,b-K);a<b;a++){let cost=dp[a]+(mode==='cut'?cut[a]:-within[a][b]),work=tie[a]+(b-a)**2;if(cost<dp[b]-1e-15||(Math.abs(cost-dp[b])<=1e-15&&work<tie[b])){dp[b]=cost;tie[b]=work;prev[b]=a;}}
 let p=[];for(let b=n;b>0;){let a=prev[b];p.unshift([a,b]);b=a;}return {p,cut,W};
}
function pre(A,P,mu,D,alpha=1){
 const n=A.length,blocks=P.p.map(([a,b])=>({a,b,L:chol(A.slice(a,b).map(r=>r.slice(a,b)))})),invId=zeros(n);
 for(let k=0;k<blocks.length;k++)for(let i=blocks[k].a;i<blocks[k].b;i++)invId[i]=k;
 const rowSum=zeros(n),cheapRows=zeros(n);let cheapSq=0,whitenedSq=0,plainSq=0,weightedGapSq=0,cutSq=P.p.slice(1).reduce((s,[a])=>s+P.cut[a],0);
 for(let i=0;i<n;i++)for(let j=0;j<n;j++)if(invId[i]!==invId[j]){plainSq+=P.W[i][j];weightedGapSq+=P.W[i][j]*Math.abs(invId[i]-invId[j]);const v=Math.abs(A[i][j])/(alpha*Math.sqrt(D[i]*D[j]));cheapSq+=v*v;cheapRows[i]+=v;}
 // C=L^-1 (A-B) L^-T off-block rectangular triangular whitening.
 for(let i=0;i<blocks.length;i++)for(let j=i+1;j<blocks.length;j++){
  let u=blocks[i],v=blocks[j],Z=Array.from({length:u.b-u.a},()=>zeros(v.b-v.a));
  for(let k=v.a;k<v.b;k++){let z=lower(u.L,A.slice(u.a,u.b).map(r=>r[k]));for(let l=0;l<z.length;l++)Z[l][k-v.a]=z[l];}
  for(let k=0;k<Z.length;k++){let y=lower(v.L,Z[k]);whitenedSq+=2*dot(y,y);for(let l=0;l<y.length;l++){rowSum[u.a+k]+=Math.abs(y[l]);rowSum[v.a+l]+=Math.abs(y[l]);}}
 }
 const apply=b=>{let out=zeros(n);for(const u of blocks){let x=solve(u.L,b.slice(u.a,u.b));x.forEach((v,i)=>out[u.a+i]=v);}return out;};
 const BE=x=>Math.sqrt(blocks.reduce((s,u)=>s+energy(u.L,x.slice(u.a,u.b))**2,0));
 const preNorm=r=>Math.sqrt(blocks.reduce((s,u)=>s+norm(lower(u.L,r.slice(u.a,u.b)))**2,0));
 const frob=Math.sqrt(whitenedSq),rowMax=Math.max(...rowSum),eta=Math.min(frob,rowMax),etaCheap=Math.min(Math.sqrt(cheapSq),Math.max(...cheapRows)),factorOps=blocks.reduce((s,u)=>s+(u.b-u.a)**3/3,0),solveOps=blocks.reduce((s,u)=>s+(u.b-u.a)**2*2,0);
 return {blocks,apply,BE,preNorm,eta,etaCheap,frob,rowMax,plainSq,cutSq,weightedGapSq,factorOps,solveOps,mu};
}
function pcg(A,b,precond,mu,tol,ref){
 let x=zeros(b.length),r=b.slice(),z=precond(r),p=z.slice(),rz=dot(r,z),it=0,cert=Infinity,normref=norm(ref);let ok=false;
 for(;it<4*b.length;it++){
  cert=norm(r)/mu;if(cert<=tol/(1+tol)*norm(x)){ok=true;break;}
  const q=mv(A,p),den=dot(p,q);if(!(den>0)||!(rz>0))break;
  let alpha=rz/den;x=add(x,mul(p,alpha));r=sub(b,mv(A,x)); // actual direct residual each iteration for auditable certification
  z=precond(r);const rzNext=dot(r,z);p=add(z,mul(p,rzNext/rz));rz=rzNext;
 }
 return {iterations:it,ok,cert,error:norm(sub(x,ref))};
}
function woodbury(G){
 const n=G.D.length,U=G.factors.map(x=>x.v),k=U.length,C=U.map((a,i)=>U.map((b,j)=>dot(a,b)+(i===j?G.factors[i].sign:0)));
 const positive=G.factors.every(x=>x.sign===1),L=positive?chol(C):null;
 if(!positive&&k!==1)return null;
 function apply(b){const y=b.map((v,i)=>v/Math.sqrt(G.D[i])),r=U.map(u=>dot(u,y)),t=positive?solve(L,r):[r[0]/C[0][0]],z=y.map((v,i)=>v-U.reduce((s,u,j)=>s+u[i]*t[j],0));return z.map((v,i)=>v/Math.sqrt(G.D[i]));}
 return {apply,k,setupOps:k*k*n+k*k*k/3,solveOps:4*n*k+2*k*k+2*n};
}
function run(seed,n,kind){
 const G=generate(seed,n,kind),A=G.A,L=chol(A),X=G.rhs.map(b=>solve(L,b));let rows=[],cases=[];
 for(const K of [1,4,8,16,24])for(const mode of K===1?['fixed']:['fixed','cut','exact']){
  const P=partition(A,K,mode),B=pre(A,P,G.mu,G.D,kind==='downdate'?.002:1);cases.push({K,mode,blocks:P.p.map(([a,b])=>b-a),eta:B.eta,etaCheap:B.etaCheap,frob:B.frob,rowMax:B.rowMax,plainSq:B.plainSq,cutSq:B.cutSq,weightedGapSq:B.weightedGapSq,factorOps:B.factorOps,solveOps:B.solveOps});
  for(let i=0;i<G.rhs.length;i++){
   let b=G.rhs[i],ref=X[i],x=B.apply(b),r=sub(b,mv(A,x)),e=sub(ref,x),be=B.BE(e),xb=B.BE(x);
   let aCert=B.eta<1?B.eta/(1-B.eta)*xb:Infinity,cheapCert=B.etaCheap<1?B.etaCheap/(1-B.etaCheap)*xb:Infinity,rCert=B.eta<1?B.preNorm(r)/(1-B.eta):Infinity,euCert=norm(r)/G.mu;
   let abs=norm(e),rel=abs/norm(ref);
   let p1=pcg(A,b,B.apply,G.mu,.001,ref);
   rows.push({K,mode,i,eta:B.eta,be,xb,rel,abs,aCert:isFinite(aCert)?aCert:null,cheapCert:isFinite(cheapCert)?cheapCert:null,rCert:isFinite(rCert)?rCert:null,euCert,errorCertViol:be>aCert+1e-9||be>cheapCert+1e-9||be>rCert+1e-9||abs>euCert+1e-9,admitCheap001:cheapCert/Math.sqrt(G.mu)<=.001/1.001*norm(x),admitCheap01:cheapCert/Math.sqrt(G.mu)<=.01/1.01*norm(x),admitA001:aCert/Math.sqrt(G.mu)<=.001/1.001*norm(x),admitA01:aCert/Math.sqrt(G.mu)<=.01/1.01*norm(x),admitR001:Math.min(rCert/Math.sqrt(G.mu),euCert)<=.001/1.001*norm(x),admitR01:Math.min(rCert/Math.sqrt(G.mu),euCert)<=.01/1.01*norm(x),pcg:p1,solveOps:B.solveOps,factorOps:B.factorOps});
  }
 }
 let cg=G.rhs.map((b,i)=>pcg(A,b,r=>r.slice(),G.mu,.001,X[i]));const W=woodbury(G),wood=W?{k:W.k,setupOps:W.setupOps,solveOps:W.solveOps,errors:G.rhs.map((b,i)=>norm(sub(W.apply(b),X[i]))/norm(X[i]))}:null;
 return {seed,n,kind,mu:G.mu,trueBands:G.trueBands.map(([a,b])=>b-a),cases,rows,cg,wood,direct:{factorOps:n**3/3,solveOps:2*n*n}};
}
if(typeof module!=='undefined')module.exports={run,generate,partition,pre,chol,solve,pcg};
