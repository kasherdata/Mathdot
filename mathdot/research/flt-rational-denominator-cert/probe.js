function run(){
let seed=7194345,rr=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296),ri=(n)=>Math.floor(rr()*(2*n+1))-n;
const primes=[2,3,5,7,11,13,17,19,23,29,31];
const gcd=(a,b)=>{a=Math.abs(a);b=Math.abs(b);while(b){let t=a%b;a=b;b=t}return a};
const divisors=n=>{n=Math.abs(n);let d=[];for(let i=1;i<=Math.sqrt(n);i++)if(n%i===0){d.push(i);if(i*i!==n)d.push(n/i)}return d};
const multiply=(a,b)=>{let c=Array(a.length+b.length-1).fill(0);for(let i=0;i<a.length;i++)for(let j=0;j<b.length;j++)c[i+j]+=a[i]*b[j];return c};
const exact=(c,a,b)=>{let A=BigInt(a),B=BigInt(b),d=BigInt(c[c.length-1]),p=1n;for(let i=c.length-2;i>=0;i--){p*=B;d=A*d+BigInt(c[i])*p}return d===0n};
function rootTheorem(c, stat){while(c.length>1&&c[c.length-1]===0)c=c.slice(0,-1);if(c[0]===0)return true;if(c.length===1)return false;let g=c.reduce((a,b)=>gcd(a,b),0);c=c.map(x=>x/g);let num=divisors(c[0]),den=divisors(c.at(-1));for(let b of den)for(let a of num)if(gcd(a,b)===1)for(let s of [1,-1]){stat.exactEval++;if(exact(c,s*a,b))return true}return false}
const mod=(x,p)=>((x%p)+p)%p;
function cert(c,stat){while(c.length>1&&c[c.length-1]===0)c=c.slice(0,-1);if(c.length===1||c[0]===0)return false;let g=c.reduce((a,b)=>gcd(a,b),0);c=c.map(x=>x/g);
for(let p of primes){stat.primeChecks++;let cc=c.map(x=>mod(x,p));if(cc.at(-1)===0)continue; // projective infinity root
let exists=false;for(let x=0;x<p;x++){stat.modEval++;let y=0;for(let i=cc.length-1;i>=0;i--)y=(y*x+cc[i])%p;if(y===0){exists=true;break}}
if(!exists)return true
}return false}
let data=[];
for(let k=0;k<2700;k++){let deg=3+k%5,c=Array.from({length:deg+1},()=>ri(k%3===0?40:4096));if(c[0]===0)c[0]=1;if(c.at(-1)===0)c[c.length-1]=1;data.push(["random",c])}
for(let k=0;k<1300;k++){let deg=2+k%5,c=Array.from({length:deg+1},()=>ri(80));if(!c[0])c[0]=1;if(!c.at(-1))c[c.length-1]=1;let a=ri(40)||1,b=Math.abs(ri(40))||1;data.push(["planted rational",multiply(c,[-a,b])])}
for(let k=0;k<500;k++){let d=2+2*k; // x^2-d, may square; positive real root regardless
data.push(["real-root control",[ -d,0,1]])}
for(let k=0;k<400;k++){let d=2+k%10;let c=Array.from({length:d+1},()=>ri(30));c[0]=0;if(k%2===0)c[c.length-1]=0;data.push(["zero/trim control",c])}
// all tested primes divide leading coeff, so every reduction has projective infinity; no root x^2 + P (P>0)
// keep product of first 8 small primes only plus design factors of all primes via polynomial roots modulo each.
// x^3 - x - A with A multiple all primes exceeds safe input limits; use intersective positive product with roots mod small primes
for(let k=0;k<200;k++){let x=k%20-10,b=1+Math.floor(k/20),q=n=>[x*x-n*b*b,-2*x,1];let c=multiply(multiply(q(13),q(17)),q(221));data.push(["intersective hold",c])}
let rows={};for(let [name,c] of data){let t=rows[name]??={count:0,roots:0,certificates:0,wrong:0,baselineExact:0,hybridExact:0,primeChecks:0,modEval:0};let b={exactEval:0},m={primeChecks:0,modEval:0},a={exactEval:0};let oracle=rootTheorem(c,b),proof=cert(c,m),hybrid=proof?false:rootTheorem(c,a);t.count++;t.roots+=+oracle;t.certificates+=+proof;t.wrong+=+(hybrid!==oracle);t.baselineExact+=b.exactEval;t.hybridExact+=a.exactEval;t.primeChecks+=m.primeChecks;t.modEval+=m.modEval;
}
let timings={};for(let name of Object.keys(rows)){let cs=data.filter(x=>x[0]===name).map(x=>x[1]),base=[],hybrid=[];for(let j=0;j<8;j++){for(let mode of (j%2?[1,0]:[0,1])){let start=Date.now(),n=0;for(let c of cs){let a={exactEval:0},m={primeChecks:0,modEval:0};n+=(mode&&cert(c,m))?0:+rootTheorem(c,a)}if(n!==rows[name].roots)throw Error("timing disagreement");(mode?hybrid:base).push(Date.now()-start)}}base.sort((a,b)=>a-b);hybrid.sort((a,b)=>a-b);timings[name]={baseMs:(base[3]+base[4])/2,hybridMs:(hybrid[3]+hybrid[4])/2}}return {rows,timings}
}
console.log(JSON.stringify(run(),null,2));