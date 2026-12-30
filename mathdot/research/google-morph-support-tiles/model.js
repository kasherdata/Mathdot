// Independent synthetic sparse packed normalized morph model. No native code.
const f=Math.fround, pop=x=>{x=x>>>0;x-=((x>>>1)&0x55555555);x=(x&0x33333333)+((x>>>2)&0x33333333);return (((x+(x>>>4))&0x0f0f0f0f)*0x01010101)>>>24;}, eq=(a,b)=>a.every((x,i)=>Object.is(x,b[i]));
const bit=(i)=> (1<<i)>>>0, lo=(i)=>i===0?0:(2**i-1)>>>0;
function oct(x){let a=(x&65535)/65535*2-1,b=(x>>>16)/65535*2-1,z=1-Math.abs(a)-Math.abs(b);if(z<0){let old=a;a=(1-Math.abs(b))*Math.sign(a);b=(1-Math.abs(old))*Math.sign(b);}let n=Math.hypot(a,b,z);return [f(a/n),f(b/n),f(z/n)];}
function fields(v){return [...v.slice(0,3),...oct(v[3]),...oct(v[4])];}
function maskFor(A,j){let m=0;for(let i=0;i<A.length;i++)if(A[i][j])m=(m|bit(i))>>>0;return m;}
function hamming(a,b){return pop((a[0]^b[0])>>>0)+pop((a[1]^b[1])>>>0);}
function support(r){let a=[0,0];r.forEach((x,j)=>{if(x)a[j>>>5]=(a[j>>>5]|bit(j&31))>>>0;});return a;}
function localTree(order,rows){
 const B=order.map(i=>support(rows[i])),n=B.length,dist=Array(n).fill(Infinity),visited=Array(n).fill(false),parent=Array(n).fill(-1),children=Array.from({length:n},()=>[]);
 dist[0]=0;let weight=0;
 for(let k=0;k<n;k++){let v=-1;for(let j=0;j<n;j++)if(!visited[j]&&(v<0||dist[j]<dist[v]))v=j;visited[v]=true;weight+=dist[v];if(parent[v]>=0)children[parent[v]].push(v);for(let j=0;j<n;j++)if(!visited[j]){let d=hamming(B[v],B[j]);if(d<dist[j]){dist[j]=d;parent[j]=v;}}}
 let seq=[];const visit=v=>{seq.push(v);children[v].forEach(visit);};visit(0);const out=seq.map(i=>order[i]);let bp=0;for(let i=1;i<n;i++)bp+=hamming(B[seq[i-1]],B[seq[i]]);
 return {out,weight,bp};
}
function data(seed,kind,N=1024,S=64){
 let st=seed;const rng=()=>((st=(Math.imul(st,1664525)+1013904223)>>>0)/4294967296),u32=()=>Math.floor(rng()*4294967296)>>>0;
 const base=Array.from({length:N},(_,i)=>[f((rng()-.5)*.15),f((rng()-.5)*.2),i%41===0?-0:f((rng()-.5)*.12),u32(),u32()]);
 const rows=Array.from({length:N},(_,i)=>Array.from({length:S},(_,j)=>{
   let x=i%32,y=Math.floor(i/32),cx=(j*13)%32,cy=(j*7)%Math.ceil(N/32);
   if(kind==='shuffled'){const z=(i*257)%N;x=z%32;y=Math.floor(z/32);}
   let change=kind==='dense'?rng()<.92:kind==='random'?rng()<.12:kind==='empty'?false:kind==='coherent groups'?((Math.floor(x/8)+Math.floor(y/8)*4+(j%4))%8===Math.floor(j/8)%8):Math.hypot(x-cx,y-cy)<4+(j%5);
   if(!change)return null;
   let v=base[i].slice();if(j%3===0)v[0]=f(v[0]+.001*(rng()-.5));else if(j%3===1)v[3]=(v[3]^1)>>>0;else v[4]=(v[4]^256)>>>0;return eq(v,base[i])?null:v;
 }));
 const poses=Array.from({length:12},(_,k)=>Array.from({length:S},(_,j)=>k===0?0:k===1?(j===0?.9:0):k===2?(j<4?.3:0):k===3?(j<8?.2:0):k===4?(j<24?.05:0):k===5?.017:k===6?(j%2===0?.5:-.5):k===7?(j%2===0?0.0001:-0.0001001):k===8?f((rng()-.5)*2):k===9?(j<4?2.4:-.02):k===10?f((rng()-.5)*.00021):f((rng()-.5)*.08)).map(f));
 return {base,rows,poses,N,S};
}
function pack(M,tileSize,tree){
 let groups=[],permBytes=0,treeWeight=0,treeBP=0,treeViolation=0;
 for(let i=0;i<M.N;i+=32){let order=Array.from({length:Math.min(32,M.N-i)},(_,j)=>i+j);
 if(tree){let r=localTree(order,M.rows);order=r.out;treeWeight+=r.weight;treeBP+=r.bp;if(r.bp>2*r.weight)treeViolation++;permBytes+=order.length;}
 for(let k=0;k<order.length;k+=tileSize){const inds=order.slice(k,k+tileSize),table=[],union=[0,0],payload=[];
  for(let j=0;j<M.S;j++){let mask=maskFor(inds.map(v=>M.rows[v]),j);if(mask){union[j>>>5]=(union[j>>>5]|bit(j&31))>>>0;let offset=payload.length;for(let l=0;l<inds.length;l++)if((mask>>>l)&1)payload.push(M.rows[inds[l]][j]);table.push({mask,offset,j});}}
  groups.push({inds,table,union,payload});
 }
 }
 const payload=groups.reduce((s,g)=>s+g.payload.length,0),desc=groups.reduce((s,g)=>s+g.table.length,0),header=12*groups.length;
 return {groups,payload,desc,header,permBytes,bytes:20*payload+8*desc+header+permBytes,treeWeight,treeBP,treeViolation};
}
function evalOrder(base,values,weights){
 const b=fields(base),sum=Array(9).fill(0);let total=0;
 for(let i=0;i<weights.length;i++){let w=weights[i];if(Math.abs(w)>.0001){const v=fields(values(i));for(let c=0;c<9;c++)sum[c]=f(sum[c]+f(v[c]*w));total=f(total+w);}}
 const out=b.map((x,c)=>f(f(f(1-total)*x)+sum[c]));
 for(let c of [3,6]){const n=Math.hypot(...out.slice(c,c+3));if(n>0)for(let k=c;k<c+3;k++)out[k]=f(out[k]/n);}
 return out;
}
function run(seed,kind,N=1024){
 const M=data(seed,kind,N),nz=M.rows.flat().filter(Boolean).length,S=M.S,
  stores={csrMask:20*nz+12*N,csc16:22*nz+4*(S+1),csrId8:21*nz+4*(N+1),dense:20*N*S};
 const packed=Object.fromEntries([32,16,8].flatMap(t=>[false,true].map(tree=>[(tree?'mst':'natural')+t,pack(M,t,tree)])));
 const results={kind,seed,N,S,nz,stores,schemes:{},rows:[]};
 // Exact payload and decoded field identity tests, all active orders.
 const original=M.poses.map(w=>M.base.map((b,i)=>evalOrder(b,j=>M.rows[i][j]||b,w)));
 for(const [name,P] of Object.entries(packed)){
 let badBits=0,badLookup=0,checks=0,bitChecks=0,totalPayload=0,totalSharedDescBytes=0,totalSharedHeaderBytes=0,totalLaneDescBytes=0,totalNonEmptyGroups=0;
 for(const [k,w] of M.poses.entries()){
  const active=w.flatMap((x,i)=>Math.abs(x)>.0001?[i]:[]);let accesses=0,descCount=0,headerCount=0,laneDesc=0,groupsWith=0;
  for(const g of P.groups){
   if(active.length)headerCount++;
   let count=0;for(const j of active){if((g.union[j>>>5]>>>(j&31))&1){const ix=(j>>>5?pop(g.union[0]):0)+pop(g.union[j>>>5]&lo(j&31));const d=g.table[ix];descCount++;laneDesc+=g.inds.length;count++;accesses+=pop(d.mask);}}
   if(count)groupsWith++;
   for(let l=0;l<g.inds.length;l++){const i=g.inds[l];const read=j=>{if(!((g.union[j>>>5]>>>(j&31))&1))return M.base[i];let ix=(j>>>5?pop(g.union[0]):0)+pop(g.union[j>>>5]&lo(j&31)),d=g.table[ix];if(!((d.mask>>>l)&1))return M.base[i];return g.payload[d.offset+pop(d.mask&lo(l))];};
    for(const j of active){checks++;if(!eq(read(j),M.rows[i][j]||M.base[i]))badLookup++;}
    const y=evalOrder(M.base[i],read,w);bitChecks+=9;if(!eq(y,original[k][i]))badBits++;
   }
  }
  const row={name,k,active:active.length,dense:20*N*active.length,payload:20*accesses,shareMeta:8*descCount+12*headerCount,laneMeta:8*laneDesc+12*N*(active.length?1:0),groupsWith};
  results.rows.push(row);totalPayload+=row.payload;totalSharedDescBytes+=8*descCount;totalSharedHeaderBytes+=12*headerCount;totalLaneDescBytes+=row.laneMeta;totalNonEmptyGroups+=groupsWith;
 }
 results.schemes[name]={bytes:P.bytes,desc:P.desc,payload:P.payload,permBytes:P.permBytes,badLookup,badBits,checks,bitChecks,totalPayload,totalSharedDescBytes,totalSharedHeaderBytes,totalLaneDescBytes,totalNonEmptyGroups,treeWeight:P.treeWeight,treeBP:P.treeBP,treeViolation:P.treeViolation};
 }
 return results;
}
if(typeof module!=='undefined')module.exports={run,data,pack};
