// Finite weak-coupling reach witness; standalone Node.js.
const binom=(n,k)=>{if(k>n)return 0;let r=1;for(let j=1;j<=k;j++)r=r*(n-j+1)/j;return r};
const matrix=(n,eps,delta)=>Array.from({length:n},(_,i)=>Array.from({length:n},(_,j)=>i===j?1+delta:i===j+1?eps:0));
const mul=(A,v)=>A.map(row=>row.reduce((a,b,j)=>a+b*v[j],0));
const err=(v,d)=>Math.max(...v.map((x,i)=>Math.abs(x-(i===d?1:0))));
const rows=[];
for(const d of [1,2,4,8])for(const bits of [4,12,24,40]){
 const eps=2**(-bits),n=d+1,e0=[1,...Array(d).fill(0)],T=matrix(n,eps,0);
 const K=16, coeffL1=(2/eps)**d, boundedReach=binom(K,d)*eps**d;
 let v=e0.slice(), expanded=Array(n).fill(0);
 for(let j=0;j<=d;j++){
   const c=binom(d,j)*(-1)**(d-j)/eps**d;
   expanded=expanded.map((x,i)=>x+c*v[i]);v=mul(T,v);
 }
 const factored=(delta)=>{let a=e0.slice(),M=matrix(n,eps,delta);
  for(let j=0;j<d;j++){let b=mul(M,a);a=b.map((x,i)=>(x-a[i])/eps)} return a};
 const delta=2**-40;
 const expected=Math.max(...Array.from({length:d},(_,j)=>binom(d,j)*(delta/eps)**(d-j)));
 const row={d,bits,coeffL1,boundedReach,expandedError:err(expanded,d),factoredError:err(factored(0),d),deltaError:err(factored(delta),d),expected};
 if(row.factoredError!==0||Math.abs(row.deltaError-expected)>1e-10*Math.max(1,expected))throw Error(JSON.stringify(row));
 rows.push(row);
}
console.log(JSON.stringify(rows,null,2));