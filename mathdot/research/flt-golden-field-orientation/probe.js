function probe(){
const zero=[0n,0n],phi=(1+Math.sqrt(5))/2;
const add=(x,y)=>[x[0]+y[0],x[1]+y[1]],sub=(x,y)=>[x[0]-y[0],x[1]-y[1]],mul=(x,y)=>[x[0]*y[0]+x[1]*y[1],x[0]*y[1]+x[1]*y[0]+x[1]*y[1]];
const sg=x=>x<0n?-1:x>0n?1:0;
function sign([a,b]){const x=2n*a+b,y=b;if(x===0n)return sg(y);if(y===0n||sg(x)===sg(y))return sg(x);return sg(x*x-5n*y*y)*sg(x)}
const det=([a,b,c])=>add(sub(mul(a[0],sub(mul(b[1],c[2]),mul(b[2],c[1]))),mul(a[1],sub(mul(b[0],c[2]),mul(b[2],c[0])))),mul(a[2],sub(mul(b[0],c[1]),mul(b[1],c[0]))));
const perms=[[0,1,2,1],[1,2,0,1],[2,0,1,1],[2,1,0,-1],[1,0,2,-1],[0,2,1,-1]];
function isqrt(n){let x=1n<<BigInt(Math.ceil(n.toString(2).length/2));for(;;){let y=(x+n/x)>>1n;if(y>=x)return x;x=y}}
const S=1n<<512n,L=isqrt(5n*S*S),H=L+1n;
function oracle(M){let D=[0n,0n,0n,0n];for(const [i,j,k,s] of perms){let f=[1n];for(let t of [M[0][i],M[1][j],M[2][k]]){let u=[2n*t[0]+t[1],t[1]],g=Array(f.length+1).fill(0n);for(let a=0;a<f.length;a++)for(let b=0;b<2;b++)g[a+b]+=f[a]*u[b];f=g;}for(let q=0;q<4;q++)D[q]+=BigInt(s)*f[q]}
let x=D[0]+5n*D[2],y=D[1]+5n*D[3];if(x===0n&&y===0n)return 0;
let lo=x*S+y*(y>=0n?L:H),hi=x*S+y*(y>=0n?H:L);return lo>0n?1:hi<0n?-1:null}
function fdet(M){let [a,b,c]=M;return a[0]*(b[1]*c[2]-b[2]*c[1])-a[1]*(b[0]*c[2]-b[2]*c[0])+a[2]*(b[0]*c[1]-b[1]*c[0])}
const sf=x=>x<0?-1:x>0?1:0,ev=t=>Number(t[0])+Number(t[1])*phi;
let r=67421,rr=()=>((r=Math.imul(r,1664525)+1013904223>>>0)/4294967296),ri=n=>BigInt(Math.floor(rr()*(2*n+1))-n),rand=n=>[ri(n),ri(n)],vadd=(x,y)=>x.map((z,i)=>add(z,y[i])),vsub=(x,y)=>x.map((z,i)=>sub(z,y[i])),scale=(x,k)=>x.map(z=>mul(z,k)),reports={};
function guarded(M){let E=Number.EPSILON,A=M.map(v=>v.map(([a,b])=>Math.abs(Number(a))+2*Math.abs(Number(b))));if(A.flat().some(x=>x>2**40))return null;let W=perms.reduce((s,[i,j,k])=>s+A[0][i]*A[1][j]*A[2][k],0);let v=fdet(M.map(v=>v.map(ev)));return Math.abs(v)>128*E*W?sf(v):null;}
function test(name,P){let M=P.slice(1).map(v=>vsub(v,P[0])),o=oracle(M),a=sign(det(M)),b=sf(fdet(M.map(v=>v.map(ev)))),p=P.map(v=>v.map(ev)),c=sf(fdet(p.slice(1).map(v=>v.map((x,i)=>x-p[0][i]))));let t=reports[name]??={count:0,zero:0,oracleUnknown:0,exactMismatch:0,floatLocalMismatch:0,floatWorldMismatch:0,guardAccepted:0,guardMismatch:0};t.count++;if(o===null)t.oracleUnknown++;else{let g=guarded(M);if(g!==null){t.guardAccepted++;if(g!==o)t.guardMismatch++;}if(o===0)t.zero++;if(a!==o)t.exactMismatch++;if(b!==o)t.floatLocalMismatch++;if(c!==o)t.floatWorldMismatch++;}}
let ico=[];for(let s of [-1n,1n])for(let t of [-1n,1n]){ico.push([zero,[s,0n],[0n,t]],[[s,0n],[0n,t],zero],[[0n,t],zero,[s,0n]])}
for(let a=0;a<12;a++)for(let b=a+1;b<12;b++)for(let c=b+1;c<12;c++)for(let d=c+1;d<12;d++)test("icosahedron", [ico[a],ico[b],ico[c],ico[d]]);
for(let k=0;k<2000;k++){let P=Array.from({length:4},()=>Array.from({length:3},()=>rand(1000)));test("random",P);let shift=Array.from({length:3},()=>[ri(1000)*(1n<<70n),ri(1000)*(1n<<70n)]);test("large translation",P.map(x=>vadd(x,shift)));let u=vsub(P[1],P[0]),v=vsub(P[2],P[0]);test("exact coplanar", [P[0],P[1],P[2],vadd(P[0],vadd(scale(u,rand(8)),scale(v,rand(8))))]);}
let z=[-1n,1n];for(let k=1;k<=160;k++){z=mul(z,[-1n,1n]);for(let j=0;j<20;j++){let p=Array.from({length:3},()=>rand(100));let dx=[rand(10),rand(10),zero],dy=[rand(10),rand(10),zero],dz=[rand(10),rand(10),j%2?z:scale([z],[-1n,0n])[0]];test("Pell-like near coplanar",[p,vadd(p,dx),vadd(p,dy),vadd(p,dz)])}}
return reports
}
console.log(JSON.stringify(probe(),null,2));