// Deterministic independent endpoint spectral purification witness, no external dependencies.
let s=12345678;
function rng(){s=(Math.imul(s,1664525)+1013904223)>>>0;return s/4294967296}
const poly2=x=>x*x*(3-2*x),poly3=x=>x*x*x*(10+x*(-15+6*x));
const scalar=[];for(const e of [0.01,0.05,0.1,0.2,0.4,0.49]){
 let max=[0,0,0,0],sum=[0,0,0,0];
 for(let i=0;i<10000;i++){let y=i%2,x=y?1-e*rng():e*rng();let a=[x,x*x*x,poly2(x),poly3(x)];
 a.forEach((v,k)=>{let d=Math.abs(v-y);max[k]=Math.max(max[k],d);sum[k]+=d*d})}
 scalar.push({e,max,rmse:sum.map(x=>Math.sqrt(x/10000)),analytic:[e,e*(1+1-e+(1-e)**2),poly2(e),poly3(e)]})
}
s=0x913ab10; const n=8;
const id=()=>Array.from({length:n},(_,i)=>Array.from({length:n},(_,j)=>+(i===j)));
const mul=(a,b)=>a.map(r=>r.map((_,j)=>r.reduce((z,v,k)=>z+v*b[k][j],0)));
const tr=a=>a.map((r,i)=>r.map((v,j)=>a[j][i]));
const diag=a=>id().map((r,i)=>r.map(v=>v*a[i]));
const comb=(a,b,x,y)=>a.map((r,i)=>r.map((v,j)=>x*v+y*b[i][j]));
const inf=a=>Math.max(...a.map(r=>r.reduce((s,v)=>s+Math.abs(v),0)));
const fro=a=>Math.sqrt(a.flat().reduce((s,v)=>s+v*v,0));
const matrix=[];for(let ep of [.01,.05,.1,.2,.4,.49]){let acc=0,bad=0,improvement=0,baseerr=0,max=0;
for(let k=0;k<500;k++){
 let Q=id();for(let i=0;i<30;i++){let a=Math.floor(rng()*n),b=(a+1+Math.floor(rng()*(n-1)))%n,t=rng()*Math.PI,c=Math.cos(t),d=Math.sin(t);for(let j=0;j<n;j++){let x=Q[j][a],y=Q[j][b];Q[j][a]=c*x-d*y;Q[j][b]=d*x+c*y;}}
 let eig=Array.from({length:n},(_,i)=>i<4?ep*rng():1-ep*rng());
 let M=mul(mul(Q,diag(eig)),tr(Q)),P=mul(mul(Q,diag([0,0,0,0,1,1,1,1])),tr(Q)),M2=mul(M,M),M3=mul(M,M2),PM=comb(M2,M3,3,-2),delta=inf(comb(M2,M,1,-1));
 if(delta<.25){acc++;let e=(1-Math.sqrt(1-4*delta))/2,actual=Math.max(...eig.map((v,i)=>Math.abs(poly2(v)-(i<4?0:1))));
 if(actual>poly2(e)+1e-12)bad++;max=Math.max(max,actual);baseerr+=fro(comb(M,P,1,-1));improvement+=fro(comb(PM,P,1,-1))}
}
matrix.push({ep,acc,bad,baseMean:baseerr/acc,purifiedMean:improvement/acc,max})
}
const A=diag([1,0,0,0,0,0,0,0]),B=diag([0,1,0,0,0,0,0,0]),A2=mul(A,A),purifiedA=comb(A2,mul(A,A2),3,-2);
const negative={wrong_subspace_defect:inf(comb(A2,A,1,-1)),wrong_subspace_frobenius:fro(comb(purifiedA,B,1,-1)),soft_blend_before:.4,soft_blend_after:poly2(.4),ambiguous_defect:Math.abs(.5*.5-.5),outside_spectrum_refused:![-.01,1.01].every(x=>x>=0&&x<=1)};
if(negative.wrong_subspace_defect!==0||negative.wrong_subspace_frobenius!==Math.SQRT2||negative.ambiguous_defect!==.25||!negative.outside_spectrum_refused)throw Error("negative controls failed");
const result={scalar,matrix,negative};
if(matrix.some(x=>x.bad!==0))throw Error("analytic bound comparison failed");
console.log(JSON.stringify(result,null,2));
