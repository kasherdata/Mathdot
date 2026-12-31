// Immutable dyadic weighted sampling, exact legacy float32 mapping under guard.
// Independent emulation: no actual PCG engine RNG or timing.
const F=Math.fround, MAX=2**24, MAXN=1<<16;
function rng(seed){return ()=>{seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return (seed>>>0)/4294967296;};}
const view=new DataView(new ArrayBuffer(4));
function adjacent(x,d){view.setFloat32(0,x,false);let bits=view.getUint32(0,false);if(x===0&&d<0)return 0;view.setUint32(0,bits+d,false);return view.getFloat32(0,false);}
function total32(w){let sum=0;for(const x of w)sum=F(sum+x);return sum;}
function legacy(w,u,total=null,last_cached=null){let visits=0;let sum=total??total32(w);if(total==null)visits+=w.length;let d=F(u*sum);for(let i=0;i<w.length;i++){visits++;d=F(d-w[i]);if(d<0)return [i,visits];}if(last_cached!==null)return [last_cached,visits];for(let i=w.length-1;i>=0;i--){visits++;if(w[i]>0)return [i,visits];}return [-1,visits];}
function prepare(w,k){if(!Number.isInteger(k)||k< -32||k>32||w.length<1||w.length>MAXN)return null;let quantum=2**k,prefix=new Uint32Array(w.length),sum=0,last=-1;for(let i=0;i<w.length;i++){let x=w[i],a=x/quantum;if(!Number.isFinite(x)||x<0||x!==F(x)||!Number.isSafeInteger(a)||a<0||a>MAX||sum+a>MAX)return null;sum+=a;prefix[i]=sum;if(a>0)last=i;}return {quantum,prefix,sum,last};}
function query(p,u){if(!Number.isFinite(u)||u<0||u>1||F(u)!==u)throw Error('unsupported u');if(p.sum===0)return [-1,0];let d=F(u*F(p.sum*p.quantum))/p.quantum,lo=0,hi=p.prefix.length,visits=0;while(lo<hi){visits++;const mid=Math.floor((lo+hi)/2);if(p.prefix[mid]>d)hi=mid;else lo=mid+1;}return [lo<p.prefix.length?lo:p.last,visits];}
function naive_prepare(w){let sum=0,last=-1,prefix=[];for(let i=0;i<w.length;i++){sum=F(sum+w[i]);prefix.push(sum);if(w[i]>0)last=i;}return {sum,last,prefix};}
function naive(p,u){let d=F(u*p.sum),lo=0,hi=p.prefix.length;while(lo<hi){let m=(lo+hi)>>1;if(p.prefix[m]>d)hi=m;else lo=m+1;}return lo<p.prefix.length?lo:p.last;}
function boundary_draws(w,r){const p=naive_prepare(w);let u=[0,1,2**(-149),adjacent(1,-1)];if(p.sum>0&&Number.isFinite(p.sum)){let count=Math.min(32,w.length);for(let j=0;j<count;j++){let i=w.length<=32?j:Math.floor(r()*w.length);let v=F(p.prefix[i]/p.sum);for(let x of [adjacent(v,-1),v,adjacent(v,1)])if(Number.isFinite(x)&&x>=0&&x<=1)u.push(x);}}return u;}
const families=['balanced','sparse','skewed','sum_cap','all_zero','unsupported_decimal','overcap','wide_dynamic'];
const results=[];let examples=[];
for(const seed of [0xB5826,0xF31A22]){const r=rng(seed);for(let family of families)for(let n of [16,64,512,4096]){
 let stat={seed,family,n,tables:0,accepted:0,refused:0,queries:0,accepted_queries:0,parity_fail:0,naive_mismatch_refused:0,legacy_visits:0,cached_linear_visits:0,prefix_visits:0,build_visits:0,oneshot_cached_visits:0,oneshot_prefix_visits:0};
 for(let i=0;i<12;i++){
  const k=-32+Math.floor(r()*65),q=2**k;let w;
  if(family==='balanced')w=Array.from({length:n},()=>F((1+Math.floor(r()*64))*q));
  else if(family==='sparse')w=Array.from({length:n},()=>r()<.9?0:F((1+Math.floor(r()*32))*q));
  else if(family==='skewed'){w=Array.from({length:n},()=>F(Math.floor(r()*5)*q));w[i%n]=F((2**20)*q);}
  else if(family==='sum_cap'){let a=Array.from({length:n},()=>Math.floor(r()*32));let sum=a.reduce((x,y)=>x+y,0);a[i%n]+=MAX-sum;w=a.map(x=>F(x*q));}
  else if(family==='all_zero')w=Array(n).fill(0);
  else if(family==='unsupported_decimal')w=Array.from({length:n},()=>F((r()+.01)*q));
  else if(family==='overcap'){w=Array(n).fill(q);w[i%n]=F(MAX*q);}
  else w=Array.from({length:n},()=>F(2**(-35+Math.floor(r()*70))*q));
  let p=prepare(w,k), np=naive_prepare(w),last=np.last;
  stat.tables++;if(p){stat.accepted++;stat.build_visits+=n;}else stat.refused++;
  let draws=[...boundary_draws(w,r),...Array.from({length:256},()=>F(r()))];
  for(let j=0;j<draws.length;j++){let u=draws[j],b=legacy(w,u),c=legacy(w,u,np.sum,last);stat.queries++;if(c[0]!==b[0])throw Error('cached linear changed mapping');
   if(p){stat.accepted_queries++;let x=query(p,u);if(x[0]!==b[0]){stat.parity_fail++;if(examples.length<20)examples.push({type:'PARITY_FAILURE',family,n,k,u,b:b[0],x:x[0],w:w.slice(0,64)});}
    stat.legacy_visits+=b[1];stat.cached_linear_visits+=c[1];stat.prefix_visits+=x[1];if(j===0){stat.oneshot_cached_visits+=n+c[1];stat.oneshot_prefix_visits+=n+x[1];}
   }else if(naive(np,u)!==b[0]){stat.naive_mismatch_refused++;if(examples.length<20)examples.push({type:'UNSAFE_NAIVE',family,n,k,u,b:b[0],x:naive(np,u),w:w.slice(0,64)});}
  }
 }
 results.push(stat);
}}
const corners=[{w:[0,1,0,1,0],k:0,u:[0,.5,1]},{w:[MAX,1,1],k:0,u:[0,adjacent(1,-1),1]},{w:[MAX-1,1],k:0,u:[0,adjacent(1,-1),1]},{w:[0,0],k:0,u:[0,1]},{w:[1,-1],k:0,u:[]},{w:[1,Infinity],k:0,u:[]},{w:[1,NaN],k:0,u:[]},{w:[],k:0,u:[]},{w:[1],k:33,u:[]},{w:[F(.1),F(.2),F(.3)],k:0,u:[0,.5,1]}].map(c=>({w:c.w.map(String),k:c.k,accepted:!!prepare(c.w,c.k),traces:c.u.map(u=>({u,legacy:legacy(c.w,u)[0],candidate:prepare(c.w,c.k)?query(prepare(c.w,c.k),u)[0]:null,naive:naive(naive_prepare(c.w),u)}))}));
console.log(JSON.stringify({results,examples,corners},null,2));