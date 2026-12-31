// Synthetic exact capped AABB prefix witness. No engine code.
const seed=0x89bc42ed; let rng=seed;const rand=()=>((rng=(Math.imul(1664525,rng)+1013904223)>>>0)/2**32);
const N=4096, LEAF=8;
function box(items){let lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];for(const i of items)for(let k=0;k<3;k++){lo[k]=Math.min(lo[k],i.lo[k]);hi[k]=Math.max(hi[k],i.hi[k]);}return {lo,hi}}
function fit(a,b){return a.lo.every((x,k)=>x<=b.lo[k]&&a.hi[k]>=b.hi[k])}
function hit(a,b){return a.lo.every((x,k)=>x<=b.hi[k]&&a.hi[k]>=b.lo[k])}
function make(items,d=0){let n={...box(items),count:items.length,mask:items.reduce((m,i)=>m|i.mask,0)};if(items.length<=LEAF){n.items=items;return n}let k=d%3;items.sort((a,b)=>a.lo[k]-b.lo[k]||a.id-b.id);let h=items.length>>1;n.left=make(items.slice(0,h),d+1);n.right=make(items.slice(h),d+1);return n}
function scene(mode){let a=[];for(let i=0;i<N;i++){let c=[0,1,2].map(k=>Math.floor(rand()*512)),kind=mode==="cluster"?Math.floor(c[0]/64):Math.floor(rand()*8);let mask=mode==="all"?255:mode==="mixed"?(1<<kind)|(1<<Math.floor(rand()*8)):1<<kind;let size=1+Math.floor(rand()*12);a.push({id:i,lo:c,hi:c.map(x=>x+size),mask});}return make(a)}
const stats=()=>({nodes:0,geom:0,mask:0,emit:0,skip:0});
function run(root,q,cap,mask,kind){const s=stats();let count=0,ids=[];function visit(n,inside=false,excluded=false){if(count>=cap)return;s.nodes++;if(!inside){s.geom++;if(!hit(q,n))return;inside=fit(q,n)}if(kind==="hybrid"&&!excluded){s.mask++;excluded=!(n.mask&mask)}
if(kind==="hybrid"&&excluded&&inside){let t=Math.min(cap-count,n.count);count+=t;s.skip+=t;return}
if(n.items){for(const i of n.items){if(count>=cap)break;if(!inside){s.geom++;if(!hit(q,i))continue}count++;if(kind==="naive"){s.mask++;if(!(i.mask&mask)){count--;continue}}if(kind==="hybrid"&&excluded){s.skip++;continue}if(kind!=="naive")s.mask++;if(i.mask&mask){ids.push(i.id);s.emit++}}}else {visit(n.right,inside,excluded);visit(n.left,inside,excluded)}}
visit(root);return {ids,count,s}}
function same(a,b){return a.count===b.count&&JSON.stringify(a.ids)===JSON.stringify(b.ids)}
function add(a,b){for(let k in a)a[k]+=b[k]}
function oracle(n,q,cap,mask){let list=[];function f(n){if(n.items){for(let i of n.items)if(hit(i,q))list.push(i)}else{f(n.right);f(n.left)}}f(n);let prefix=list.slice(0,cap);return {count:prefix.length,ids:prefix.filter(i=>i.mask&mask).map(i=>i.id)}}
const cases={};for(let mode of ["cluster","random","mixed","all"]){let root=scene(mode);let sums={baseline:stats(),hybrid:stats()},fails=0,oracleFails=0,naiveDifferences=0,skipped=0;for(let k=0;k<600;k++){let center=[0,1,2].map(()=>Math.floor(rand()*512)),size=[8,64,256,1024][k%4],q={lo:center.map(x=>x-size),hi:center.map(x=>x+size)};let mask=k%11===0?0:k%13===0?255:1<<Math.floor(rand()*8),cap=[1,17,128,1024,2048,4096][k%6];let a=run(root,q,cap,mask,"base"),b=run(root,q,cap,mask,"hybrid"),c=run(root,q,cap,mask,"naive");if(!same(a,b))fails++;if(!same(a,oracle(root,q,cap,mask)))oracleFails++;if(JSON.stringify(a.ids)!==JSON.stringify(c.ids))naiveDifferences++;add(sums.baseline,a.s);add(sums.hybrid,b.s);if(b.s.skip)skipped++;}cases[mode]={fails,oracleFails,naiveDifferences,skipped,...sums}}
console.log(JSON.stringify({seed,N,LEAF,cases},null,2));
