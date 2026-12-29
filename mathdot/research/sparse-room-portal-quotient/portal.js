// Exact room-portal quotient; independent A* baseline and full-route witness.
// Synthetic integer undirected grid, static revision only.
const INF=Infinity;
class Heap{
 constructor(){this.a=[]}
 push(v,d){let a=this.a,i=a.length;a.push([v,d]);while(i){let p=(i-1)>>1;if(a[p][1]<=d)break;a[i]=a[p];i=p}a[i]=[v,d]}
 pop(){let a=this.a,t=a[0],x=a.pop();if(a.length){let i=0;while(i*2+1<a.length){let j=i*2+1;if(j+1<a.length&&a[j+1][1]<a[j][1])j++;if(a[j][1]>=x[1])break;a[i]=a[j];i=j}a[i]=x}return t}
}
function rng(seed){let x=seed|0;return()=>{x^=x<<13;x^=x>>>17;x^=x<<5;return (x>>>0)/4294967296}}
function make(seed,doors,weightMode){
 const R=4,S=12,W=R*S,N=W*W,random=rng(seed);
 const adj=Array.from({length:N},()=>[]),region=i=>Math.floor(i/W/S)*R+Math.floor((i%W)/S);
 const portals=Array.from({length:R*R},()=>new Set()),cross=[];
 function add(a,b){let w=weightMode===0?1:1+Math.floor(random()*9);adj[a].push([b,w]);adj[b].push([a,w]);let ra=region(a),rb=region(b);if(ra!==rb){portals[ra].add(a);portals[rb].add(b);cross.push([a,b,w])}}
 for(let y=0;y<W;y++)for(let x=0;x<W;x++){let i=y*W+x;
  if(x+1<W&&(x%S!==S-1||y%S<doors))add(i,i+1);
  if(y+1<W&&(y%S!==S-1||x%S<doors))add(i,i+W);
 }
 return {N,W,region,adj,portals:portals.map(x=>[...x]),cross,revision:1}
}
function search(adj,s,t,allowed=()=>true,h=()=>0){
 const n=adj.length,d=new Float64Array(n).fill(INF),p=new Int32Array(n).fill(-1),q=new Heap();d[s]=0;q.push(s,h(s));let work=0;
 while(q.a.length){let [u,f]=q.pop();if(f!==d[u]+h(u))continue;if(u===t)break;
  for(const [v,w] of adj[u]){work++;if(!allowed(v))continue;let nd=d[u]+w;if(nd<d[v]){d[v]=nd;p[v]=u;q.push(v,nd+h(v))}}
 }
 return {d,p,work}
}
function back(p,s,t){let out=[t];while(t!==s){t=p[t];if(t<0||out.length>p.length)throw Error("bad path");out.push(t)}return out.reverse()}
function quotient(g){
 const ids=g.portals.flat(),index=new Map(ids.map((v,i)=>[v,i])),m=ids.length,qa=Array.from({length:m},()=>[]),tables=new Map();let prep=0,bytes=0;
 for(const u of ids){let a=search(g.adj,u,-1,v=>g.region(v)===g.region(u));prep+=a.work;tables.set(u,a);bytes+=a.d.byteLength+a.p.byteLength;
  for(const v of g.portals[g.region(u)])if(v!==u&&Number.isFinite(a.d[v]))qa[index.get(u)].push([index.get(v),a.d[v]]);
 }
 for(const [u,v,w] of g.cross){qa[index.get(u)].push([index.get(v),w]);qa[index.get(v)].push([index.get(u),w])}
 return {ids,index,qa,tables,prep,bytes,revision:g.revision}
}
function candidate(g,Q,s,t){
 if(Q.revision!==g.revision)return null;
 let m=Q.ids.length,qa=Q.qa.slice();qa.push([],[]);let a=m,b=m+1;
 let setup=0;
 for(const u of g.portals[g.region(s)]){setup++;let d=Q.tables.get(u).d[s];if(Number.isFinite(d))qa[a].push([Q.index.get(u),d])}
 for(const u of g.portals[g.region(t)]){setup++;let d=Q.tables.get(u).d[t];if(Number.isFinite(d))qa[Q.index.get(u)]=[...qa[Q.index.get(u)],[b,d]]}
 let r=search(qa,a,b),path=[],route=back(r.p,a,b);
 for(let i=0;i+1<route.length;i++){let x=route[i],y=route[i+1],seg;
  if(x===a){let v=Q.ids[y];seg=back(Q.tables.get(v).p,v,s).reverse()}
  else if(y===b){let u=Q.ids[x];seg=back(Q.tables.get(u).p,u,t)}
  else {let u=Q.ids[x],v=Q.ids[y];seg=g.region(u)===g.region(v)?back(Q.tables.get(u).p,u,v):[u,v]}
  if(i)seg.shift();path.push(...seg)
 }
 let cost=0;for(let i=1;i<path.length;i++){let edge=g.adj[path[i-1]].find(x=>x[0]===path[i]);if(!edge)throw Error("not an original edge");cost+=edge[1]}
 if(path[0]!==s||path.at(-1)!==t||cost!==r.d[b])throw Error("witness cost");
 // Count per-query full clone overhead as additional edge-copy work, separately.
 return {d:cost,work:r.work+setup,copy:Q.qa.length+g.portals[g.region(t)].reduce((n,u)=>n+Q.qa[Q.index.get(u)].length,0),path:path.length}
}
function experiment(){
 const results=[];
 for(let doors of [1,2,10])for(let weightMode of [0,1])for(let seed of [1301,2801,4901]){
  let g=make(seed,doors,weightMode),random=rng(seed+77),baseline=0,alt=0,cand=0,copy=0,total=0,local=0,revRefusals=0,wins=0,altWins=0,allBaseline=0,allAlt=0,altPrep=0;
  const maxPortals=Math.max(...g.portals.map(x=>x.length)),eligible=maxPortals<=16;
  const Q=eligible?quotient(g):null;
  const landmarks=[0,g.W-1,g.N-g.W,g.N-1].map(v=>{let a=search(g.adj,v,-1);altPrep+=a.work;return a.d});
  for(let i=0;i<100;i++){
   let s=Math.floor(random()*g.N),t=Math.floor(random()*g.N);
   if(i%5===0){while(g.region(s)!==g.region(t))t=Math.floor(random()*g.N)}
   const h=v=>Math.abs(v%g.W-t%g.W)+Math.abs(Math.floor(v/g.W)-Math.floor(t/g.W));
   const hh=v=>Math.max(h(v),...landmarks.map(d=>Math.abs(d[v]-d[t])));
   let astar=search(g.adj,s,t,()=>true,h),astarAlt=search(g.adj,s,t,()=>true,hh),exact=search(g.adj,s,t),d=astar.d[t];
   if(exact.d[t]!==d||astarAlt.d[t]!==d)throw Error("oracle mismatch");
   allBaseline+=astar.work;allAlt+=astarAlt.work;
   if(i%17===0){
    if(Q){g.revision++;if(candidate(g,Q,s,t)!==null)throw Error("stale accepted");g.revision--;}
    revRefusals++;continue
   }
   if(!eligible||g.region(s)===g.region(t)){local++;continue}
   let a=candidate(g,Q,s,t);
   if(a.d!==d)throw Error("distance mismatch");
   baseline+=astar.work;alt+=astarAlt.work;cand+=a.work;copy+=a.copy;total++;if(a.work+a.copy<astar.work)wins++;if(a.work+a.copy<astarAlt.work)altWins++;
  }
  results.push({doors,weightMode,seed,eligible,maxPortals,queries:100,total,local,revRefusals,baseline,alt,cand,copy,prep:Q?.prep??0,altPrep,tableBytes:Q?.bytes??0,altBytes:landmarks.reduce((n,x)=>n+x.byteLength,0),wins,altWins,allBaseline,allAlt,amortized:total&&baseline>cand+copy?Math.ceil(Q.prep/((baseline-cand-copy)/total)):null})
 }
 return results
}

console.log(JSON.stringify(experiment(),null,2));
