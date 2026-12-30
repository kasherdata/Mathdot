
function run(){
const N=24,n=N*N,arr=(n,f)=>Array.from({length:n},(_,i)=>f(i)),zero=n=>arr(n,()=>0),norm=x=>Math.hypot(...x),dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0),add=(a,b)=>a.map((v,i)=>v+b[i]),sub=(a,b)=>a.map((v,i)=>v-b[i]),mul=(a,k)=>a.map(v=>v*k);
let seed=482147;const rnd=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
function graph(kind){let adj=arr(n,()=>[]),minX=Infinity,minY=Infinity,E=0;function edge(i,j,w,axis){adj[i].push([j,w]);adj[j].push([i,w]);E++;if(axis===0)minX=Math.min(minX,w);if(axis===1)minY=Math.min(minY,w);}
 for(let y=0;y<N;y++)for(let x=0;x<N;x++){let i=y*N+x;if(x+1<N){let w=kind==="grid"?1:kind==="barrier"&&x===11?.025:.7+.6*rnd();edge(i,i+1,w,0)}
 if(y+1<N){let w=kind==="grid"?1:kind==="anisotropic"?.06+.06*rnd():.7+.6*rnd();edge(i,i+N,w,1)}
 if(kind!=="grid"&&x+1<N&&y+1<N){let w=.17+.24*rnd();if((x+y)%2)edge(i+1,i+N,w,-1);else edge(i,i+N+1,w,-1);}}
 let maxD=Math.max(...adj.map(a=>a.reduce((s,z)=>s+z[1],0))),g=Math.min(minX,minY)*4*Math.sin(Math.PI/(2*N))**2;
 return {adj,E,maxD,g,minX,minY,apply(v){return v.map((x,i)=>adj[i].reduce((s,[j,w])=>s+w*(x-v[j]),0))}}
}
function chol(S){let k=S.length,L=arr(k,()=>zero(k));for(let i=0;i<k;i++)for(let j=0;j<=i;j++){let s=S[i][j];for(let m=0;m<j;m++)s-=L[i][m]*L[j][m];L[i][j]=i===j?Math.sqrt(s):s/L[j][j]}return L}
function lower(L,b){let x=b.slice();for(let i=0;i<L.length;i++){for(let j=0;j<i;j++)x[i]-=L[i][j]*x[j];x[i]/=L[i][i]}return x}
function transpose(A){return arr(A[0].length,i=>A.map(r=>r[i]))}
function mat(A,x){return A.map(r=>dot(r,x))}
function eig(A){let k=A.length,B=A.map(r=>r.slice()),Q=arr(k,i=>arr(k,j=>+(i===j))),sw=0;
 for(;sw<80;sw++){let peak=0;for(let p=0;p<k;p++)for(let q=p+1;q<k;q++){let b=B[p][q];peak=Math.max(peak,Math.abs(b));if(Math.abs(b)<1e-13)continue;
 let theta=.5*Math.atan2(2*b,B[q][q]-B[p][p]),c=Math.cos(theta),s=Math.sin(theta),a=B[p][p],d=B[q][q];
 for(let i=0;i<k;i++)if(i!==p&&i!==q){let x=B[i][p],y=B[i][q];B[i][p]=B[p][i]=c*x-s*y;B[i][q]=B[q][i]=s*x+c*y;}
 B[p][p]=c*c*a+s*s*d-2*c*s*b;B[q][q]=s*s*a+c*c*d+2*c*s*b;B[p][q]=B[q][p]=0;
 for(let i=0;i<k;i++){let x=Q[i][p],y=Q[i][q];Q[i][p]=c*x-s*y;Q[i][q]=s*x+c*y}
 }if(peak<1e-12)break;}
 let vals=B.map((r,i)=>r[i]),cols=transpose(Q),res=Math.max(...cols.map((q,i)=>norm(sub(mat(A,q),mul(q,vals[i])))));return {vals:vals.map(v=>Math.max(0,v)),Q,cols,res,sw}
}
function basis(kind,gr){
 let P,nnz=0;
 if(kind==="cosine9"){const q=3,k=q*q;P=arr(n,i=>arr(k,j=>{let x=i%N,y=Math.floor(i/N),u=j%q,v=Math.floor(j/q),c=(a,z)=>Math.sqrt(a===0?1/N:2/N)*Math.cos(Math.PI*a*(z+.5)/N);return c(u,x)*c(v,y)}));nnz=n*q+N*q*q;}else if(kind==="blocks"){let k=(N/4)**2;P=arr(n,i=>{let a=zero(k);a[Math.floor(Math.floor(i/N)/4)*(N/4)+Math.floor((i%N)/4)]=1;return a});nnz=n;}
 else {let grid=[0,4,8,12,16,20,23],k=grid.length**2;function weights(i){let j=0;while(j+1<grid.length-1&&i>grid[j+1])j++;let t=(i-grid[j])/(grid[j+1]-grid[j]);return [[j,1-t],[j+1,t]]}
 P=arr(n,i=>{let a=zero(k);for(let [x,u]of weights(i%N))for(let[y,v]of weights(Math.floor(i/N)))a[y*grid.length+x]+=u*v;return a});nnz=P.reduce((s,r)=>s+r.filter(v=>v!==0).length,0);}
 let k=P[0].length,PT=transpose(P),S=PT.map(a=>PT.map(b=>dot(a,b))),L=chol(S),R=P.map(p=>lower(L,p)),RT=transpose(R),AR=RT.map(v=>gr.apply(v)),Lc=RT.map(a=>AR.map(b=>dot(a,b))),eg=eig(Lc),Acols=eg.cols.map(q=>mat(R,q)),Fcols=eg.cols.map((q,i)=>sub(gr.apply(Acols[i]),mul(Acols[i],eg.vals[i]))),G=Fcols.map(a=>Fcols.map(b=>dot(a,b)));
 let orth=Math.max(...RT.flatMap((a,i)=>RT.map((b,j)=>Math.abs(dot(a,b)-+(i===j))))),constRes=norm(sub(arr(n,()=>1),mat(R,mat(RT,arr(n,()=>1))))),meanF=Math.max(...Fcols.map(f=>Math.abs(f.reduce((a,b)=>a+b,0))));
 let setup=2*n*k*k+2*k*(n+2*gr.E)+2*n*k*k+eg.sw*k*k*k;return {kind,R,RT,k,nnz,Lc,eg,G,Acols,Fcols,orth,constRes,meanF,setup};
}
const H=(z,a,b)=>z===0?1:Math.exp(-a*z)*(-Math.expm1(-(b-a)*z))/((b-a)*z);
function moment1(m,a,b){const dt=b-a,s=m*dt;if(s===0)return (a+b)/2;const phi=-Math.expm1(-s)/s;let psi;if(s<.5){let term=.5,sm=term;for(let j=1;j<40;j++){term*=(-s/j)*(j+1)/(j+2);sm+=term;if(Math.abs(term)<1e-18)break}psi=sm}else psi=(-Math.expm1(-s)-s*Math.exp(-s))/(s*s);return Math.exp(-m*a)*(a*phi+dt*psi)}
function Kint(g,z,a,b,M=128){let m=Math.min(g,z),d=Math.abs(g-z),fn=t=>d===0?t:-Math.expm1(-d*t)/d;
 let lo=0,hi=0,mid=0,dx=(b-a)/M;for(let i=0;i<M;i++){let l=a+i*dx,h=l+dx;lo+=Math.exp(-m*h)*fn(l);hi+=Math.exp(-m*l)*fn(h);let t=(l+h)*.5;mid+=Math.exp(-m*t)*fn(t)}
 let raw=[lo/M,hi/M,mid/M],Hm=H(m,a,b),M1=moment1(m,a,b);
 // h_d(t)≥t/(1+dt), h_d(t)≤t and increasing. Exact-real positive moment enclosure.
 let L=Math.max(raw[0],Hm*fn(a),M1/(1+d*b)),U=Math.min(raw[1],Hm*fn(b),M1);
 // Illustrative inflation for positive sum arithmetic; libm rounding/underflow still not certified.
 let mag=Math.max(Math.abs(L),Math.abs(U)),allow=32*(M+4)*Number.EPSILON*mag+Number.MIN_VALUE;
 return [Math.max(0,L-allow),U+allow,raw[2]];}
function kernelBound(bas,g,a,b){let k=bas.k,v=bas.eg.vals,diag=v.map(z=>Kint(g,z,a,b)),G=bas.G,U=arr(k,i=>arr(k,j=>Kint(g,v[i]+v[j],a,b))),K0=Kint(g,0,a,b),Fdiag=G.map((r,i)=>Math.sqrt(Math.max(0,r[i])));
 return function(alpha,e){let tri=0,q=0,mid=0,absQ=0;for(let i=0;i<k;i++){tri+=Math.abs(alpha[i])*Fdiag[i]*diag[i][1];for(let j=0;j<k;j++){let c=alpha[i]*alpha[j]*G[i][j];q+=c*(c>=0?U[i][j][1]:U[i][j][0]);mid+=c*U[i][j][2];absQ+=Math.abs(c)*U[i][j][1];}}
  let init=H(g,a,b)*e;return {bound:Math.min(init+tri,init+Math.sqrt(Math.max(0,q)*K0[1])),gram:init+Math.sqrt(Math.max(0,q)*K0[1]),mid:init+Math.sqrt(Math.max(0,mid)*K0[2]),tri:init+tri,q,midQ:mid,absQ};
 }
}
function coeffUniform(gr,a,b){let q=gr.maxD,lam=q*b,p=Math.exp(-lam),cum=p,m=0;while(1-cum>1e-13&&m<400){m++;p*=lam/m;cum+=p}let beta=zero(m+1),M=256;
 // Simpson positive quadrature, followed by independent scalar error validation. No strict outward certification.
 for(let k=0;k<=M;k++){let t=a+(b-a)*k/M,l=q*t,z=Math.exp(-l),w=(k===0||k===M?1:k%2?4:2)/(3*M);for(let j=0;j<=m;j++){beta[j]+=w*z;z*=l/(j+1)}}
 let err=0;for(let k=0;k<=2048;k++){let z=2*q*k/2048,p=1-z/q,s=0;for(let j=m;j>=0;j--)s=s*p+beta[j];err=Math.max(err,Math.abs(s-H(z,a,b)))}return {beta,m,err}
}
function applyUniform(gr,co,x){let v=x.slice(),out=mul(v,co.beta[0]);for(let i=1;i<=co.m;i++){v=sub(v,mul(gr.apply(v),1/gr.maxD));out=add(out,mul(v,co.beta[i]))}return out}
function coeffCheb(gr,a,b,eps=1e-7){let D=gr.maxD,M=160,cs=zero(100),samp=arr(M,i=>{let theta=Math.PI*(i+.5)/M;return [theta,H(D*(1+Math.cos(theta)),a,b)]});
 for(let j=0;j<cs.length;j++)cs[j]=samp.reduce((s,[theta,z])=>s+z*Math.cos(j*theta),0)*(j===0?1:2)/M;
 let E=zero(cs.length);for(let k=0;k<=2048;k++){let u=2*k/2048-1,z=D*(1+u),ref=H(z,a,b),t0=1,t1=u,s=cs[0];E[0]=Math.max(E[0],Math.abs(s-ref));s+=cs[1]*t1;E[1]=Math.max(E[1],Math.abs(s-ref));for(let j=2;j<cs.length;j++){let t=2*u*t1-t0;s+=cs[j]*t;E[j]=Math.max(E[j],Math.abs(s-ref));t0=t1;t1=t;}}
 let p=E.findIndex(e=>e<=eps);if(p<0)p=cs.length-1;return {cs:cs.slice(0,p+1),p,err:E[p]}
}
function applyCheb(gr,co,x){let u=x.slice(),out=mul(u,co.cs[0]);if(!co.p)return out;let v=sub(mul(gr.apply(u),1/gr.maxD),u);out=add(out,mul(v,co.cs[1]));for(let j=2;j<=co.p;j++){let t=sub(mul(sub(mul(gr.apply(v),1/gr.maxD),v),2),u);out=add(out,mul(t,co.cs[j]));u=v;v=t;}return out}

function positiveCheb(gr,a,b,eps=.01,M=4096){let q=gr.maxD,lam=q*b,p0=Math.exp(-lam),cum=p0,m=0;while(1-cum>1e-14&&m<400){m++;p0*=lam/m;cum+=p0}let beta=zero(m+1),l=zero(m+1),h=zero(m+1);
 function probs(t,row){let z=q*t,v=Math.exp(-z);for(let j=0;j<=m;j++){row[j]=v;v*=z/(j+1)}}
 probs(a,l);for(let k=0;k<M;k++){probs(a+(b-a)*(k+1)/M,h);for(let j=0;j<=m;j++)beta[j]+=Math.min(l[j],h[j])/M;[l,h]=[h,l]}
 // lower Poisson interval coefficients; illustrative F64 positive arithmetic deflation, not libm proof.
 beta=beta.map(v=>Math.max(0,v*(1-64*(M+m+2)*Number.EPSILON)));
 let amp=zero(m+1),dist=zero(2*m+1);dist[m]=1;
 for(let j=0;j<=m;j++){for(let k=0;k<=j;k++)amp[k]+=beta[j]*(k===0?dist[m]:dist[m+k]+dist[m-k]);if(j<m){let d=zero(2*m+1);for(let k=m-j;k<=m+j;k++){d[k-1]+=.5*dist[k];d[k+1]+=.5*dist[k]}dist=d;}}
 amp=amp.map(v=>Math.max(0,v*(1-64*(m+2)*Number.EPSILON)));let retained=0,degree=-1,tail=1;
 for(let j=0;j<=m;j++){retained+=amp[j];tail=Math.min(1,Math.max(0,1-retained+64*(j+2)*Number.EPSILON));if(tail<=eps){degree=j;break;}}
 if(degree<0)return {p:null,tail,missing:1-beta.reduce((a,b)=>a+b,0)};
 return {p:degree,tail,cs:amp.slice(0,degree+1).map((v,i)=>i%2?-v:v),missing:1-beta.reduce((a,b)=>a+b,0)};
}

const intervals=[[0,.1],[.05,.25],[.2,1],[1,4],[4,8],[8,16]];
let rows=[],graphs=[],bad=0,negative=0,certMaxRatio=0,maxFineDifference=0;
for(let kind of ["grid","tri","anisotropic","barrier"]){
 let gr=graph(kind),bases=["blocks","tents","cosine9"].map(b=>basis(b,gr)),meta={kind,n,E:gr.E,g:gr.g,D:gr.maxD,bases:bases.map(b=>({kind:b.kind,k:b.k,setup:b.setup,nnz:b.nnz,orth:b.orth,constRes:b.constRes,meanF:b.meanF,eigResidual:b.eg.res,sw:b.eg.sw})),intervals:[]};
 for(let [a,b]of intervals){
  let co=coeffCheb(gr,a,b),pc=positiveCheb(gr,a,b),loose=coeffCheb(gr,a,b,.001),c5=coeffCheb(gr,a,b,.005),c10=coeffCheb(gr,a,b,.01),un=coeffUniform(gr,a,b),bounds=bases.map(bas=>[kernelBound(bas,gr.g,a,b),kernelBound(bas,0,a,b)]);meta.intervals.push({a,b,cheb:co.p,chebErr:co.err,looseCheb:loose.p,looseErr:loose.err,cheb5:c5.p,cheb10:c10.p,positiveDegree:pc.p,positiveTail:pc.tail,positiveMissing:pc.missing,uniform:un.m,uniformErr:un.err});
  let channels=[];for(let mode of ["constant","smooth","moderate","edge","impulse","random","coarseBlock","coarseTent"]){
   let x=arr(n,i=>{let xx=i%N,yy=Math.floor(i/N);if(mode==="constant")return 1;if(mode==="smooth")return .6*Math.cos(Math.PI*(xx+.5)/N)+.35*Math.cos(Math.PI*(yy+.5)/N);if(mode==="moderate")return .8*Math.cos(3*Math.PI*(xx+.5)/N)*Math.cos(2*Math.PI*(yy+.5)/N)+.025*(2*rnd()-1);if(mode==="edge")return xx<N/2?1:0;if(mode==="impulse")return i===N*11+9?1:0;if(mode==="random")return 2*rnd()-1;if(mode==="coarseBlock")return Math.sin(Math.floor(xx/4)*.5)+.3*Math.cos(Math.floor(yy/4)*.5);return Math.sin(xx*.05)+.3*Math.cos(yy*.05)});
   // Project constructed smooth tent control into target span; ordinary fields above remain unmodified.
   if(mode==="coarseTent")x=mat(bases[1].R,mat(bases[1].RT,x));
   let ref=applyUniform(gr,un,x),fine=applyCheb(gr,co,x),fineLoose=applyCheb(gr,loose,x),finePositive=pc.p===null?null:applyCheb(gr,pc,x),xn=norm(x),dif=norm(sub(ref,fine))/xn;maxFineDifference=Math.max(maxFineDifference,dif);
   for(let j=0;j<bases.length;j++){let bas=bases[j],y=mat(bas.RT,x),e=norm(sub(x,mat(bas.R,y))),alpha=bas.eg.cols.map(q=>dot(q,y)),out=arr(n,i=>bas.Acols.reduce((s,c,k)=>s+c[i]*alpha[k]*H(bas.eg.vals[k],a,b),0)),error=norm(sub(ref,out)),q=bounds[j][0](alpha,e),q0=bounds[j][1](alpha,e),tol=.01*xn;
    if(q.q < -1e-12*Math.max(1,q.absQ)){negative++}if(error>q.bound+1e-7*xn+un.err*xn)bad++;
    let fineWork=co.p*(2*gr.E+5*n),looseWork=loose.p*(2*gr.E+5*n),uniformWork=un.m*(2*gr.E+3*n);
    // Two sparse P projections/lifts (including explicit residual), triangular transforms, eigen-projection/filter and Gram quadratic.
    let coarseWork=3*bas.nnz+5*bas.k*bas.k+2*n;
    rows.push({kind,basis:bas.kind,a,b,mode,error:error/xn,bound:q.bound/xn,bound0:q0.bound/xn,mid:q.mid/xn,gram:q.gram/xn,tri:q.tri/xn,accepted:q.bound<=tol,accepted0:q0.bound<=tol,eligible:error<=tol,initial:e/xn,coarseWork,fineWork,looseWork,work5:c5.p*(2*gr.E+5*n),work10:c10.p*(2*gr.E+5*n),uniformWork,positiveWork:pc.p===null?null:pc.p*(2*gr.E+5*n),positiveError:finePositive===null?null:norm(sub(ref,finePositive))/xn,positiveTail:pc.tail,fineLooseError:norm(sub(ref,fineLoose))/xn,setup:bas.setup,q:q.q});
   }
  }
 }
 graphs.push(meta);
}
let stable={cases:0,naiveBad:0,naiveZero:0,naiveNegative:0,intervalViol:0,maxNaiveRelative:0,maxWidthRelative:0};
for(let m of [0,1e-12,1e-6,.01,1,100,1e5])for(let dd of [0,1e-16,1e-12,1e-8,1e-4,.1,10])for(let [a,b] of [[0,1e-5],[0,.1],[.1,1],[1,10],[10,100]]){let g=m,z=m+dd,hm=H(g,a,b),hz=H(z,a,b),ref;if(g===z)ref=moment1(g,a,b);else if(Math.abs(hm-hz)>1e-4*Math.max(hm,hz))ref=(hz-hm)/(g-z);else{let scl=1/Math.max(g,1/(b-a)),U=Math.min((b-a)/scl,50),M=8192,sum=0;for(let i=0;i<=M;i++){let u=U*i/M,t=a+scl*u,fn=z===g?t:-Math.expm1(-(z-g)*t)/(z-g);sum+=(i===0||i===M?1:i%2?4:2)*Math.exp(-g*scl*u)*fn;}ref=Math.exp(-g*a)*scl/(b-a)*U/(3*M)*sum;}let k=Kint(g,z,a,b,128);if(k[0]>ref+1e-14*Math.max(1,ref)||k[1]<ref-1e-14*Math.max(1,ref))stable.intervalViol++;if(ref>1e-280){stable.maxWidthRelative=Math.max(stable.maxWidthRelative,(k[1]-k[0])/ref);if(g!==z){let v=(H(z,a,b)-H(g,a,b))/(g-z),e=Math.abs(v-ref)/ref;stable.maxNaiveRelative=Math.max(stable.maxNaiveRelative,e);if(v===0)stable.naiveZero++;if(v<0)stable.naiveNegative++;if(e>1e-5)stable.naiveBad++;stable.cases++;}}}
return {N,n,graphs,rows,bad,negative,maxFineDifference,stable};
}
const result=run();if(result.bad||result.negative||result.stable.intervalViol||result.rows.some(r=>r.positiveError!==null&&r.positiveError>r.positiveTail+1e-8))throw Error("unexpected witness discrepancy");console.log(JSON.stringify(result,null,2));
