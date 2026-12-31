// Original weak-hypothesis counterexamples with exact positive maps.
const cross=(a,b)=>a[0]*b[1]-a[1]*b[0];
function tri(A,B,C,U,V){let [p,q]=U,[r,s]=V,w=[A,B,C].map(x=>[q*x[0]-p*x[2],s*x[1]-r]);let z=w.map((a,i)=>cross(a,w[(i+1)%3]));return z.every(x=>x>0n)||z.every(x=>x<0n)}
function torusFan(){let c=[0n,0n,10n],boundary=[[-10n,-10n,10n],[10n,-10n,10n],[10n,10n,10n],[-10n,10n,10n]],v=[c,...boundary,...boundary.map(x=>x.slice())],faces=Array.from({length:8},(_,i)=>[0,i+1,(i+1)%8+1]);let query=0,twice=0,once=0;for(let i=-9;i<=9;i++)for(let j=-9;j<=9;j++){if(Math.abs(i)===Math.abs(j))continue;let U=[BigInt(i),10n],V=[BigInt(j),1n],n=faces.filter(f=>tri(...f.map(k=>v[k]),U,V)).length;query++;if(n===2)twice++;if(n===1)once++}return {query,twice,once,V:9,E:16,F:8,chi:1,allLocalPositive:faces.every(f=>{let A=v[f[0]],B=v[f[1]],C=v[f[2]];return cross([B[0]-A[0],B[1]-A[1]],[C[0]-A[0],C[1]-A[1]])>0n}),boundaryInjective:false}}
// Two separate charts without disjoint cone labels: positive disks, coincident interior.
function duplicate(){let v=[[-10n,-10n,10n],[10n,-10n,10n],[10n,10n,10n],[-10n,10n,10n]],f=[[0,1,2],[0,2,3]],U=[1n,5n],V=[3n,1n];return {one:f.filter(t=>tri(...t.map(i=>v[i]),U,V)).length,two:2*f.filter(t=>tri(...t.map(i=>v[i]),U,V)).length}}
// Matching angular-height seam does not imply actual radial world geometry/attributes.
const seams={sameUV:[1,0],A:{world:[1,1,0],normal:[1,0,0],material:0},gap:{world:[2,2,0],normal:[1,0,0],material:0},shade:{world:[1,1,0],normal:[0,1,0],material:1}};
console.log(JSON.stringify({torusFan:torusFan(),duplicate:duplicate(),seams},null,2));
