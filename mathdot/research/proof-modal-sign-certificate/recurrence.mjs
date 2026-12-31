// node recurrence.mjs; exact integer numerator, no Float or engine claims.
let state=0x5817293;function rnd(n){state=(Math.imul(state,1664525)+1013904223)>>>0;return state%n}
function poly(r){let p=[1n];for(const x of r){let q=Array(p.length+1).fill(0n);p.forEach((v,i)=>{q[i]-=v*BigInt(x);q[i+1]+=v});p=q}return p}
function reference(r,a,N){let p=poly(r),k=r.length,u=Array.from({length:k},(_,n)=>r.reduce((s,x,i)=>s+BigInt(a[i])*BigInt(x)**BigInt(n),0n));let ops=k*k;while(u.length<=N){let j=u.length-k;u.push(-p.slice(0,k).reduce((s,x,i)=>s+x*u[j+i],0n));ops+=k}return {u,ops}}
function merge(r,a){let m=new Map;for(let i=0;i<r.length;i++)m.set(r[i],(m.get(r[i])??0)+a[i]);let p=[...m].filter(([x,v])=>v!==0);return [p.map(x=>x[0]),p.map(x=>x[1])]}
function dominantGuard(r,a){let ops=0;for(let parity=0;parity<2;parity++){let coeff=new Map;for(let i=0;i<r.length;i++){let m=Math.abs(r[i]);let c=a[i]*(parity?r[i]:1);ops++;coeff.set(m,(coeff.get(m)??0)+c)}
let vals=[...coeff].filter(([_,c])=>c!==0).sort((x,y)=>y[0]-x[0]);if(!vals.length)continue;
let [_,lead]=vals[0];let neg=vals.slice(1).reduce((s,[_,c])=>s+Math.min(0,c),0);
if(lead+neg<0)return {ok:false,ops};}return {ok:true,ops}}
function guard(r,a,N){let ops=0,blocks=0,leaves=0;let pivot=BigInt(Math.max(...r.map(Math.abs)));let cache=new Map;
function pwr(x,n){let key=x+":"+n;if(cache.has(key))return cache.get(key);let v=1n,b=x,t=n;while(t){if(t&1){v*=b;ops++}t>>=1;if(t){b*=b;ops++}}cache.set(key,v);return v}
function scan(lo,hi,par){if(lo>hi)return true;blocks++;let lower=0n,upper=0n;for(let i=0;i<r.length;i++){let c=BigInt(a[i])*(r[i]<0&&par? -1n:1n),m=BigInt(Math.abs(r[i])),start=pwr(m,lo)*pwr(pivot,hi-lo),end=pwr(m,hi);ops+=3;
if(c>=0){lower+=c*end;upper+=c*start}else{lower+=c*start;upper+=c*end}}
if(lower>=0n)return true;if(upper<0n)return false;if(lo===hi){leaves++;return lower>=0n}let mid=lo+2*Math.floor((hi-lo)/4);return scan(lo,mid,par)&&scan(mid+2,hi,par)}
let ok=scan(0,N-(N%2),0)&&scan(1,N-((N+1)%2),1);return {ok,ops,blocks,leaves}}
let groups={dominant:[],cancel:[],oscillatory:[],near:[],late:[],mixed:[]};for(let i=0;i<1500;i++)for(let g of Object.keys(groups)){let k=2+rnd(5), roots=Array.from({length:k},()=>1+rnd(15)),a=Array.from({length:k},()=>rnd(61)-30),N=64+rnd(193);
if(g==="dominant"){roots[0]=16;a[0]=100}
if(g==="cancel"){roots=[16,16,12,12,9];a=[100,-100,50,-49,rnd(7)-3]}
if(g==="oscillatory"){roots=roots.map((x,j)=>j%2?-x:x)}
if(g==="near"){roots=[63,64,62];a=[50,-49,rnd(9)-4]}
if(g==="late"){roots=[63,64];a=[100+rnd(90),-100]}
[roots,a]=merge(roots,a); if(!roots.length){roots=[1];a=[0]} let ref=reference(roots,a,N),q=guard(roots,a,N),truth=ref.u.every(x=>x>=0n),dg=dominantGuard(roots,a);if(dg.ok&&!truth)throw Error('false certificate');if(q.ok!==truth)throw Error("mismatch "+g);let first=ref.u.findIndex(x=>x<0n); if(i%100===0)for(let n=0;n<=N;n++){let direct=roots.reduce((s,x,j)=>s+BigInt(a[j])*BigInt(x)**BigInt(n),0n);if(direct!==ref.u[n])throw Error('oracle disagreement')}let early=roots.length**2+Math.max(0,(first<0?N:first)-roots.length+1)*roots.length;
groups[g].push({ok:truth,ops:q.ops,baseline:early,blocks:q.blocks,leaves:q.leaves,late:first>16,cert:dg.ok,hybrid:dg.ops+(dg.ok?0:early)});}
let result={};for(let [g,c] of Object.entries(groups)){let sum=k=>c.reduce((s,x)=>s+x[k],0);result[g]={cases:c.length,nonnegative:c.filter(x=>x.ok).length,guard_ops:sum("ops"),direct_early_ops:sum("baseline"),ratio:sum("ops")/sum("baseline"),certificate:c.filter(x=>x.cert).length,hybrid_ops:sum('hybrid'),hybrid_ratio:sum('hybrid')/sum('baseline'),wins:c.filter(x=>x.ops<x.baseline).length,late_negative:c.filter(x=>x.late).length,blocks:sum("blocks"),leaves:sum("leaves")}}console.log(JSON.stringify(result,null,2));
