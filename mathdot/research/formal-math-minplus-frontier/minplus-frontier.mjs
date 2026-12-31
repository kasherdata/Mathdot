// node minplus-frontier.mjs
let seed=0x8a901bf2;function rnd(n){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return(seed>>>8)%n}
function sorted(a){return a.map((v,i)=>i).sort((i,j)=>a[i]-a[j]||i-j)}
function brute(a,b){let z=Infinity;for(let i=0;i<a.length;i++)z=Math.min(z,a[i]+b[i]);return z}
function one(a,b,p,q,side){let n=a.length,z=Infinity,e=0,c=0,seen=new Set;function hit(i){if(!seen.has(i)){seen.add(i);e++;z=Math.min(z,a[i]+b[i])}}hit(p[0]);hit(q[0]);let s=side?q:p,x=side?b:a,m=side?a[p[0]]:b[q[0]];for(let i of s){c++;if(x[i]+m>=z)break;hit(i)}return {z,e,c}}
function dualOld(a,b,p,q){let n=a.length,z=Infinity,e=0,c=0,seen=new Set,i=0,j=0;function hit(k){if(!seen.has(k)){seen.add(k);e++;z=Math.min(z,a[k]+b[k])}}hit(p[0]);hit(q[0]);let limit=n;while(i<n&&j<n){c++;if(a[p[i]]+b[q[j]]>=z)break;
if(e>=limit){for(let k=0;k<n;k++)hit(k);break}if(seen.has(p[i])){i++;continue}if(seen.has(q[j])){j++;continue}
let da=i+1<n?a[p[i+1]]-a[p[i]]:Infinity,db=j+1<n?b[q[j+1]]-b[q[j]]:Infinity;if(da>=db){hit(p[i++])}else{hit(q[j++])}}
return {z,e,c}}
function rank(p){let r=Array(p.length);p.forEach((k,i)=>r[k]=i);return r}
function dual(a,b,p,q,pr,qr){let n=a.length,z=Math.min(a[p[0]]+b[p[0]],a[q[0]]+b[q[0]]),e=p[0]===q[0]?1:2,c=0,i=1,j=1;
while(i<n&&j<n){c++;if(a[p[i]]+b[q[j]]>=z)break;
if(i+j>=n/2){for(let k=0;k<n;k++)if(pr[k]>=i&&qr[k]>=j){z=Math.min(z,a[k]+b[k]);e++}break}
if(qr[p[i]]<j){i++;continue}if(pr[q[j]]<i){j++;continue}
let da=i+1<n?a[p[i+1]]-a[p[i]]:Infinity,db=j+1<n?b[q[j+1]]-b[q[j]]:Infinity;
let k=da>=db?p[i++]:q[j++];z=Math.min(z,a[k]+b[k]);e++}
return {z,e,c}}
let result={};for(let kind of ["aligned","opposed","random","sparse_penalty","ties","correlated"]){let r={queries:0,brute:0,oneA:0,oneB:0,oracleBestSingle:0,dual:0,dualChecks:0,oneChecks:0,dualBetterThanBestSingle:0,dualWorseThanBestSingle:0,precomputeEntries:0};for(let t=0;t<30;t++){let n=64+32*rnd(4),m=24;let A=Array.from({length:m},()=>Array.from({length:n},(_,k)=>kind==="aligned"?k*16+rnd(30):kind==="opposed"?k*16+rnd(5):kind==="ties"?rnd(4):kind==="sparse_penalty"?(rnd(8)?1000+rnd(100):rnd(100)):kind==="correlated"?Math.abs(k-(t%n))*10+rnd(100):rnd(1000)-500));let B=Array.from({length:m},()=>Array.from({length:n},(_,k)=>kind==="aligned"?k*16+rnd(30):kind==="opposed"?(n-k)*16+rnd(5):kind==="ties"?rnd(4):kind==="sparse_penalty"?(rnd(8)?1000+rnd(100):rnd(100)):kind==="correlated"?Math.abs(k-((t+15)%n))*10+rnd(100):rnd(1000)-500));let P=A.map(sorted),Q=B.map(sorted),PR=P.map(rank),QR=Q.map(rank);r.precomputeEntries+=2*m*n;for(let i=0;i<m;i++)for(let j=0;j<m;j++){let a=A[i],b=B[j],ref=brute(a,b),x=one(a,b,P[i],Q[j],false),y=one(a,b,P[i],Q[j],true),z=dual(a,b,P[i],Q[j],PR[i],QR[j]);if(x.z!==ref||y.z!==ref||z.z!==ref)throw Error("min-plus mismatch");r.queries++;r.brute+=n;r.oneA+=x.e;r.oneB+=y.e;r.oracleBestSingle+=Math.min(x.e,y.e);r.dual+=z.e;r.dualChecks+=z.c;r.oneChecks+=Math.min(x.c,y.c);r.dualBetterThanBestSingle+=z.e<Math.min(x.e,y.e);r.dualWorseThanBestSingle+=z.e>Math.min(x.e,y.e)}}result[kind]=r}console.log(JSON.stringify(result,null,2));
let bench={};for(let kind of ["aligned","random","opposed","sparse_penalty"]){let n=256,m=32,A=Array.from({length:m},()=>Array.from({length:n},(_,k)=>kind==="aligned"?k*16+rnd(30):kind==="opposed"?k*16+rnd(5):kind==="sparse_penalty"?(rnd(8)?1000+rnd(100):rnd(100)):rnd(1000)-500)),B=Array.from({length:m},()=>Array.from({length:n},(_,k)=>kind==="aligned"?k*16+rnd(30):kind==="opposed"?(n-k)*16+rnd(5):kind==="sparse_penalty"?(rnd(8)?1000+rnd(100):rnd(100)):rnd(1000)-500));let t0=Date.now(),P=A.map(sorted),Q=B.map(sorted),PR=P.map(rank),QR=Q.map(rank),pre=Date.now()-t0;function run(mode){let sum=0;for(let i=0;i<m;i++)for(let j=0;j<m;j++){let a=A[i],b=B[j];sum+=mode===0?brute(a,b):dual(a,b,P[i],Q[j],PR[i],QR[j]).z}return sum}
let expected=run(0);if(run(1)!==expected)throw Error("bench mismatch");let times=[[],[]];for(let k=0;k<5;k++)for(let mode of k%2?[1,0]:[0,1]){let t=Date.now();for(let j=0;j<2;j++)if(run(mode)!==expected)throw Error("bench changed");times[mode].push(Date.now()-t)}
bench[kind]={precompute_ms:pre,brute_ms:times[0],dual_ms:times[1]}}
console.log(JSON.stringify(bench));