// Original scalar CPU witness, no engine or external dependencies.
const L=81, waves=Array.from({length:L},(_,i)=>380+5*i), dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0), norm=a=>Math.sqrt(dot(a,a)), sum=a=>a.reduce((s,x)=>s+x,0), sinc=x=>Math.abs(x)<1e-10?1:Math.sin(Math.PI*x)/(Math.PI*x);
const specs=[
 ["warm-red",610,48,1],["day-green",550,48,0],["cool-blue",460,40,-1],["broad-white",550,120,0],["two-line",0,0,0]
];
function spectrum([name,mu,sigma,slope]){let p=waves.map(l=>name==="two-line"?Math.exp(-(((l-445)/3)**2))+.65*Math.exp(-(((l-615)/3)**2)):Math.exp(-.5*((l-mu)/sigma)**2)*(1+slope*.001*(l-550)));let s=sum(p);return p.map(x=>x/s)}
// Pixel integrated separable sinc squared, normalized to continuous infinite-domain unit flux.
function axis(l,n,scale,off=0){let width=scale*l/550;return Array.from({length:n},(_,i)=>{let x=i-(n-1)/2+off;let z=0;for(let j=0;j<8;j++)z+=sinc((x+(j+.5)/8-.5)/width)**2/width/8;return z})}
function atoms(ls,n,a,b,off=0){return ls.map(l=>[axis(l,n,a,off),axis(l,n,b,-off)])}
const gram=K=>K.map(A=>K.map(B=>dot(A[0],B[0])*dot(A[1],B[1])));
function fit(G,p,K){let g=G.map(row=>dot(row,p)), chosen=[],w=Array(L).fill(0),hist=[];
 for(let k=0;k<K;k++){let grad=G.map((row,i)=>dot(row,w)-g[i]),ix=-1,best=Infinity;for(let i=0;i<L;i++)if(!chosen.includes(i)){let c=k?grad[i]:G[i][i]-2*g[i];if(c<best){best=c;ix=i}}
  chosen.push(ix);if(k===0)w[ix]=1;
  for(let t=0;t<400;t++){let d=G.map((row,i)=>dot(row,w)-g[i]),lo=chosen.reduce((i,j)=>d[i]<=d[j]?i:j),hi=chosen.filter(i=>w[i]>1e-15).reduce((i,j)=>d[i]>=d[j]?i:j);if(lo===hi||d[hi]-d[lo]<1e-15)break;let z=G[lo][lo]+G[hi][hi]-2*G[lo][hi];let step=Math.min(w[hi],(d[hi]-d[lo])/Math.max(1e-30,z));w[hi]-=step;w[lo]+=step;}
  hist.push(chosen.map(i=>[waves[i],w[i]]).filter(x=>x[1]>1e-12))
 }
 return hist;
}
// Positive Gaussian quadrature of discrete wavelength probability: Lanczos, then Jacobi diagonalization.
function gauss(p,k){let q=p.map(Math.sqrt),prev=Array(L).fill(0),alpha=[],beta=[],last=0;
 for(let i=0;i<k;i++){let v=q.map((x,j)=>waves[j]*x-last*prev[j]);let a=dot(q,v);alpha.push(a);v=v.map((x,j)=>x-a*q[j]);let b=norm(v);if(i===k-1||b<1e-8)break;beta.push(b);prev=q;q=v.map(x=>x/b);last=b}
 let n=alpha.length,A=Array.from({length:n},(_,i)=>Array.from({length:n},(_,j)=>i===j?alpha[i]:Math.abs(i-j)===1?beta[Math.min(i,j)]:0)),U=Array.from({length:n},(_,i)=>Array.from({length:n},(_,j)=>+(i===j)));
 for(let t=0;t<1000;t++){let a=0,b=0,m=0;for(let i=0;i<n;i++)for(let j=i+1;j<n;j++)if(Math.abs(A[i][j])>m){m=Math.abs(A[i][j]);a=i;b=j}if(m<1e-10)break;let th=.5*Math.atan2(2*A[a][b],A[b][b]-A[a][a]),c=Math.cos(th),s=Math.sin(th);
  for(let i=0;i<n;i++){let x=A[i][a],y=A[i][b];A[i][a]=c*x-s*y;A[i][b]=s*x+c*y;let u=U[i][a],v=U[i][b];U[i][a]=c*u-s*v;U[i][b]=s*u+c*v}
  for(let j=0;j<n;j++){let x=A[a][j],y=A[b][j];A[a][j]=c*x-s*y;A[b][j]=s*x+c*y}
 }
 return alpha.map((_,i)=>[A[i][i],U[0][i]**2]);
}
function kernel(K,p){let n=K[0][0].length,out=new Float64Array(n*n);for(let k=0;k<K.length;k++){if(p[k]===0)continue;let [x,y]=K[k];for(let i=0;i<n;i++)for(let j=0;j<n;j++)out[i*n+j]+=p[k]*x[i]*y[j]}return Array.from(out)}
function err(A,B){let D=A.map((x,i)=>x-B[i]),s=sum(A);return {L1:sum(D.map(Math.abs))/s,max:Math.max(...D.map(Math.abs)),relL2:norm(D)/norm(A),massErr:Math.abs(sum(D))/s,negative:sum(B.map(x=>Math.max(0,-x)))/s}}
function svd(A,n,k){let R=A.slice(),B=Array(n*n).fill(0);for(let l=0;l<k;l++){let v=Array.from({length:n},(_,i)=>Math.cos((i+1)*(l+1)*.73)+.1);
 for(let it=0;it<35;it++){let u=Array.from({length:n},(_,i)=>dot(R.slice(i*n,(i+1)*n),v));let z=Array.from({length:n},(_,j)=>u.reduce((s,x,i)=>s+x*R[i*n+j],0)),nz=norm(z);if(nz<1e-30)break;v=z.map(x=>x/nz)}
 let u=Array.from({length:n},(_,i)=>dot(R.slice(i*n,(i+1)*n),v));for(let i=0;i<n;i++)for(let j=0;j<n;j++){let x=u[i]*v[j];B[i*n+j]+=x;R[i*n+j]-=x}
 }return B;}
function synth(ls,n,a,b,off){return kernel(atoms(ls.map(x=>x[0]),n,a,b,off),ls.map(x=>x[1]))}
function run(name,a,b,spec){let p=spectrum(spec),K=atoms(waves,65,a,b),G=gram(K),ref=kernel(K,p),f=fit(G,p,6),out=[];
 for(let k of [2,3,4,6]){
 let A=f[k-1],B=gauss(p,k);let R=svd(ref,65,k);
 let fin=err(ref,synth(A,65,a,b,0)),gau=err(ref,synth(B,65,a,b,0));
 let ext=kernel(atoms(waves,129,a,b,.37),p);
 out.push({k,fit:fin,gauss:gau,svd:err(ref,R),shiftFit:err(ext,synth(A,129,a,b,.37)),shiftGauss:err(ext,synth(B,129,a,b,.37)),fitW:A,gaussW:B});
 }
 return {name,a,b,spec:spec[0],refMass:sum(ref),out};
}

function axisRef(l,n,scale,off=0,count=64){let width=scale*l/550;return Array.from({length:n},(_,i)=>{let x=i-(n-1)/2+off,z=0;for(let j=0;j<count;j++)z+=sinc((x+(j+.5)/count-.5)/width)**2/width/count;return z})}
function exact(ls,p,n,a,b,off,count){return kernel(ls.map(l=>[axisRef(l,n,a,off,count),axisRef(l,n,b,-off,count)]),p)}
const result=[];for(let [name,a,b] of [["wide-square",4,4],["slit",2,8]])for(let spec of [specs[3],specs[4]]){let p=spectrum(spec),r8=exact(waves,p,65,a,b,.0,8),r64=exact(waves,p,65,a,b,0,64),r256=exact(waves,p,65,a,b,0,256);let g=gauss(p,6),g64=exact(g.map(x=>x[0]),g.map(x=>x[1]),65,a,b,0,64);result.push({name,spec:spec[0],mid8:err(r256,r8),mid64:err(r256,r64),gauss6Refined:err(r256,g64),svd6Refined:err(r256,svd(r256,65,6))})}if(typeof console!=="undefined")console.log(JSON.stringify(result,null,2));
