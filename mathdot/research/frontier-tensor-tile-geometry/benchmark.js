// Synthetic rendering tiles and finite LRU label cache. Original research.
const N=32,CAPS=[16,32,64,128,256],FAMILIES=['blur','warped','multiview','disjoint','scrambled'];
const rng=s=>()=>((s=(Math.imul(s,1664525)+1013904223)>>>0)/4294967296);
function morton(x,y){let z=0;for(let i=0;i<7;i++){z|=((x>>i)&1)<<(2*i);z|=((y>>i)&1)<<(2*i+1)}return z}
function make(seed,f){
 const r=rng(seed),out=[],views=f===2||f===3?2:1;
 for(let v=0;v<views;v++)for(let y=0;y<N;y++)for(let x=0;x<N;x++){
 let a=x,b=y;
 if(f===1){a=x+Math.round(7*Math.sin(y*.24+seed*.001));b=y+Math.round(5*Math.cos(x*.24+seed*.001))}
 if(f===2){a=x+(v?Math.round(3*Math.cos(y*.3)):0);b=y+(v?2:0)}
 if(f===4){a=Math.floor(r()*N);b=Math.floor(r()*N)}
 const deps=new Set(),layer=f===3?v:0;
 for(let j=-1;j<=1;j++)for(let i=-1;i<=1;i++){let u=Math.max(0,Math.min(N-1,a+i)),w=Math.max(0,Math.min(N-1,b+j));deps.add(layer*N*N+w*N+u)}
 // additional unique per-view auxiliary input at output location.
 if(views===2)deps.add(2*N*N+v*N*N+y*N+x);
 out.push({idx:out.length,x,y,v,a:Math.max(0,Math.min(N-1,a)),b:Math.max(0,Math.min(N-1,b)),deps:[...deps]})
 }return out;
}
function order(tasks,method){
 let a=tasks.slice();
 if(method==='row')return a;
 if(method==='morton')return a.sort((p,q)=>p.v-q.v||morton(p.x,p.y)-morton(q.x,q.y)||p.idx-q.idx);
 if(method==='interleaved_morton')return a.sort((p,q)=>morton(p.x,p.y)-morton(q.x,q.y)||p.v-q.v||p.idx-q.idx);
 if(method==='dep_morton'||method==='dep_overlap16'||method==='dep_layer_morton'){
 a.sort((p,q)=>(method==='dep_layer_morton'?Math.floor(p.deps[0]/(N*N))-Math.floor(q.deps[0]/(N*N)):0)||morton(p.a,p.b)-morton(q.a,q.b)||p.v-q.v||p.idx-q.idx);
 if(method!=='dep_overlap16')return a;
 // fixed lookahead scores exact label overlap against recent four output footprints,
 // not LRU-specific or capacity tuned. Ties retain canonical order.
 let result=[],history=[],counts=new Map(),pool=[],i=0;
 while(i<a.length||pool.length){while(pool.length<16&&i<a.length)pool.push(a[i++]);let top=0,best=-1;
 for(let j=0;j<pool.length;j++){let score=0;for(let lab of pool[j].deps)if(counts.has(lab))score++;if(score>best){best=score;top=j}}
 let p=pool.splice(top,1)[0];result.push(p);history.push(p);
 for(let lab of p.deps)counts.set(lab,(counts.get(lab)||0)+1);
 if(history.length>4){for(let lab of history.shift().deps){let k=counts.get(lab);if(k===1)counts.delete(lab);else counts.set(lab,k-1)}}
 }return result;
 }
 throw Error(method)
}
function cacheCost(tasks,cap){
 const m=new Map();let misses=0,reads=0;
 for(let p of tasks)for(let label of p.deps){
 reads++;if(m.has(label))m.delete(label);else{misses++;if(m.size>=cap)m.delete(m.keys().next().value)}m.set(label,1)
 }return {reads,misses}
}
// Shared-label ordering span: sum over labels (last use - first use). Geometric
// half-perimeter theorem does NOT establish that this discrete span predicts misses.
function span(tasks){let a=new Map();for(let i=0;i<tasks.length;i++)for(let label of tasks[i].deps){let s=a.get(label);if(!s)a.set(label,[i,i]);else s[1]=i}let sum=0;for(let [x,y] of a.values())sum+=y-x;return {sum,labels:a.size}}
function median(a){return a.slice().sort((x,y)=>x-y)[Math.floor(a.length/2)]}
function run(seeds){let rows=[];for(let f=0;f<FAMILIES.length;f++)for(const seed of seeds){
 let tasks=make(seed,f),methods={};for(let method of ['row','morton','interleaved_morton','dep_morton','dep_layer_morton','dep_overlap16']){
 let ts=[],a;for(let j=0;j<5;j++){let t=performance.now();a=order(tasks,method);if(j>0)ts.push(performance.now()-t)}
 if(new Set(a.map(p=>p.idx)).size!==tasks.length)throw Error('permutation');
 methods[method]={schedule_ms:median(ts),span:span(a),lru:CAPS.map(cap=>cacheCost(a,cap))};
 }rows.push({family:FAMILIES[f],seed,methods})
 }return rows}
let out={caps:CAPS,discovery:run([123,281]),heldout:run([1621,8721,33313,94127])};
console.log(JSON.stringify(out,null,2));
