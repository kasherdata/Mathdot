function check(){
const neg=-Infinity;
function dp(curves,B){let d=new Float64Array(B+1).fill(neg);d[0]=0;let cnt=0;for(const c of curves){let next=new Float64Array(B+1).fill(neg);for(let k=0;k<=B;k++)if(d[k]!==neg)for(const [cost,g] of c){if(k+cost>B)break;cnt++;next[k+cost]=Math.max(next[k+cost],d[k]+g)}d=next}return {d,cnt}}
const best=a=>a.reduce((x,y)=>Math.max(x,y),neg);
function hybrid(cs,B,q){const o=[],items=[];let nConv=0;
for(let i=0;i<cs.length;i++){const c=cs[i];let ok=true,last=Infinity;for(let j=1;j<c.length;j++){let gain=c[j][1]-c[j-1][1];if(c[j][0]-c[j-1][0]!==q||gain>last)ok=false;last=gain}if(!ok){o.push(c);continue}nConv++;for(let j=1;j<c.length;j++)items.push([c[j][1]-c[j-1][1],i,j])}
items.sort((a,b)=>b[0]-a[0]||a[1]-b[1]||a[2]-b[2]);let reachable=Math.min(Math.floor(B/q),items.length),pref=[0],sum=0;for(let j=0;j<reachable;j++){sum+=items[j][0];pref.push(Math.max(sum,pref[j]))}const {d,cnt}=dp(o,B);let val=neg,merge=0;for(let k=0;k<=B;k++)if(d[k]!==neg){merge++;val=Math.max(val,d[k]+pref[Math.min(Math.floor((B-k)/q),reachable)])}return {val,cnt:cnt+merge,nConv,nItems:items.length}}
function exhaustive(cs,B){let b=neg;function rec(i,c,g){if(i===cs.length){b=Math.max(b,g);return}for(const [w,v] of cs[i])if(w<=c)rec(i+1,c-w,g+v)}rec(0,B,0);return b}
let seed=0x935d1cb8;function ri(a,b){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return a+Math.floor(seed/4294967296*(b-a+1))}function gen(steps,conv,q){let c=[[0,0]],cost=0,gain=0,d=ri(0,60);for(let j=0;j<steps;j++){cost+=conv?q:ri(1,2*q+2);d=conv?d-ri(0,8):ri(-15,80);gain+=d;c.push([cost,gain])}return c}
let csCount=2000,checksum=0,eligible=0;
for(let l=0;l<csCount;l++){let q=ri(1,7),cs=Array.from({length:ri(1,6)},()=>gen(ri(0,5),ri(0,1)===0,q)),B=ri(0,30);let a=best(dp(cs,B).d),b=hybrid(cs,B,q),e=exhaustive(cs,B);if(a!==b.val||a!==e)throw Error('mismatch');checksum+=a;eligible+=b.nConv}
const trap=[[[0,0],[2,4]],[[0,0],[3,5]],[[0,0],[3,5]]];return {csCount,checksum,eligible,greedyRatioTrap:{budget:6,ratioGreedyValue:9,exact:best(dp(trap,6).d),hybrid:hybrid(trap,6,2).val}}
}
console.log(JSON.stringify(check(), null, 2));
