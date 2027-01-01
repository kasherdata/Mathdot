// Exact offline selector. Integer lattice chart, UV binary64 values treated exactly.
let deadline=Infinity,pairs=0,pairLimit=100000000;
function tick(){if(++pairs>pairLimit||(pairs%16384===0&&Date.now()>deadline))throw new RangeError('work/time limit; whole baseline preserved');}
function limitRat(n,d){if(n.toString(2).length>16384||d.toString(2).length>16384||Date.now()>deadline)throw new RangeError('rational/time limit; whole baseline preserved');}
const gcd=(a,b)=>{a=a<0n?-a:a;while(b){let t=a%b;a=b;b=t;}return a||1n;};
function R(n,d=1n){if(d===0n)throw Error('division by zero');if(d<0n){n=-n;d=-d;}limitRat(n,d);let g=gcd(n,d);return [n/g,d/g];}
const Z=R(0n),O=R(1n),add=(a,b)=>R(a[0]*b[1]+b[0]*a[1],a[1]*b[1]),sub=(a,b)=>R(a[0]*b[1]-b[0]*a[1],a[1]*b[1]),mul=(a,b)=>R(a[0]*b[0],a[1]*b[1]),div=(a,b)=>R(a[0]*b[1],a[1]*b[0]),cmp=(a,b)=>{let d=a[0]*b[1]-b[0]*a[1];return d<0n?-1:d>0n?1:0;};
const num=a=>{let n=a[0],d=a[1];if(n===0n)return 0;let s=n<0n?-1:1;n=n<0n?-n:n;let e=Math.max(0,n.toString(2).length-53),f=Math.max(0,d.toString(2).length-53);return s*(Number(n>>BigInt(e))/Number(d>>BigInt(f)))*2**(e-f);},I=n=>R(BigInt(n)),S=(a,b)=>a.map((x,i)=>sub(x,b[i])),cross=(a,b)=>sub(mul(a[0],b[1]),mul(a[1],b[0])),orient=(a,b,c)=>cross(S(b,a),S(c,a)),dot=(a,b)=>add(mul(a[0],b[0]),mul(a[1],b[1]));
function dyadic(x){if(!Number.isFinite(x))throw Error('nonfinite UV');if(x===0)return Z;let b=new ArrayBuffer(8),d=new DataView(b);d.setFloat64(0,x,false);let bits=d.getBigUint64(0,false),s=(bits>>63n)?-1n:1n,e=Number((bits>>52n)&2047n),m=(bits&((1n<<52n)-1n))+(e?1n<<52n:0n);let p=(e||1)-1023-52;return p>=0?R(s*(m<<BigInt(p))):R(s*m,1n<<BigInt(-p));}
function clip(poly,t){for(let k=0;k<3;k++){let inp=poly;poly=[];if(!inp.length)break;let a=t.p[k],b=t.p[(k+1)%3],p=inp[inp.length-1],dp=orient(a,b,p);for(let q of inp){let dq=orient(a,b,q),ip=cmp(dp,Z)>=0,iq=cmp(dq,Z)>=0;if(ip!==iq){let u=div(dp,sub(dp,dq));poly.push(p.map((x,j)=>add(x,mul(u,sub(q[j],x)))));}if(iq)poly.push(q);p=q;dp=dq;}}return poly;}
function area2(p){let v=Z;for(let i=0;i<p.length;i++)v=add(v,cross(p[i],p[(i+1)%p.length]));return v;}
const bbOverlap=(a,b)=>{tick();return a.bb[0]<b.bb[2]&&b.bb[0]<a.bb[2]&&a.bb[1]<b.bb[3]&&b.bb[1]<a.bb[3];};
function uvAt(t,p){let u=div(orient(t.p[0],p,t.p[2]),t.a),v=div(orient(t.p[0],t.p[1],p),t.a),w=sub(sub(O,u),v);return t.uv.map(z=>[0,1].map(j=>add(add(mul(w,z[0][j]),mul(u,z[1][j])),mul(v,z[2][j]))));}
function exactOverlay(a,b,area,channels){let total=Z,acc=channels.map(()=>({max2:Z,integral:Z}));for(let x of a)for(let y of b){if(!bbOverlap(x,y))continue;let p=clip(x.p,y);if(p.length<3)continue;for(let j=1;j+1<p.length;j++){let q=[p[0],p[j],p[j+1]],ar=orient(...q);if(cmp(ar,Z)<=0)continue;total=add(total,ar);let ds=q.map(z=>{let l=uvAt(x,z),r=uvAt(y,z);return l.map((u,k)=>S(u,r[k]));});for(let k=0;k<channels.length;k++){let v=ds.map(d=>d[k]),norm=v.map(z=>dot(z,z)),s=add(add(norm[0],norm[1]),norm[2]);s=add(s,add(add(dot(v[0],v[1]),dot(v[0],v[2])),dot(v[1],v[2])));for(let n of norm)if(cmp(n,acc[k].max2)>0)acc[k].max2=n;acc[k].integral=add(acc[k].integral,mul(ar,div(s,I(6))));}}}if(cmp(total,area)!==0)throw Error('exact overlay area mismatch');return acc.map(z=>({max2:z.max2,rms2:div(z.integral,area)}));}
function exactChart(row,channels){if(!Array.isArray(row.positions)||row.positions.length<3||row.positions.length>20000||row.positions.some(p=>!Array.isArray(p)||p.length!==3||p.some(x=>!Number.isSafeInteger(x)||Math.abs(x)>1048576)))throw Error('requires bounded exact integer lattice coordinates');let axis=[0,1,2].find(k=>row.positions.every(p=>p[k]===row.positions[0][k]));if(axis===undefined)throw Error('not axis-aligned planar');let axes=[0,1,2].filter(k=>k!==axis),xy=row.positions.map(p=>axes.map(k=>p[k])),seen=new Set(xy.map(p=>p.join(',')));if(seen.size!==xy.length)throw Error('seams/duplicate projected positions refused');let w=Math.max(...xy.map(p=>p[0]))-Math.min(...xy.map(p=>p[0])),h=Math.max(...xy.map(p=>p[1]))-Math.min(...xy.map(p=>p[1]));if(!w||!h)throw Error('degenerate rectangle');let A=I(2*w*h),ps=xy.map(p=>p.map(I)),uv=channels.map(c=>{let u=row[c.key];if(!Array.isArray(u)||u.length!==xy.length||u.some(p=>!Array.isArray(p)||p.length!==2||p.some(v=>!Number.isFinite(v)||Math.abs(v)>65536)))throw Error('invalid UV channel');return u.map(p=>p.map((v,j)=>mul(dyadic(v),I(c.texels[j]))));});
let sign=0;function build(indices){if(!Array.isArray(indices)||!indices.length||indices.length%3||indices.length>120000||indices.some(i=>!Number.isInteger(i)||i<0||i>=xy.length))throw Error('invalid indices');let t=[],sum=Z;for(let i=0;i<indices.length;i+=3){let ids=indices.slice(i,i+3),p=ids.map(j=>ps[j]),a=orient(...p),s=cmp(a,Z);if(!sign)sign=s;if(!s||s!==sign)throw Error('invalid triangle orientation');if(s<0){ids=[ids[0],ids[2],ids[1]];p=ids.map(j=>ps[j]);a=orient(...p);}let q=ids.map(j=>xy[j]);t.push({p,a,uv:uv.map(c=>ids.map(j=>c[j])),bb:[Math.min(...q.map(x=>x[0])),Math.min(...q.map(x=>x[1])),Math.max(...q.map(x=>x[0])),Math.max(...q.map(x=>x[1]))]});sum=add(sum,a);}if(cmp(sum,A)!==0)throw Error('not full rectangle by area');for(let i=0;i<t.length;i++)for(let j=i+1;j<t.length;j++)if(bbOverlap(t[i],t[j])&&cmp(area2(clip(t[i].p,t[j])),Z)>0)throw Error('overlapping triangles');return t;}
let base=build(row.base_indices);return {base,build,A};}
function report(m){return m.map(z=>({max:Math.sqrt(num(z.max2)),rms:Math.sqrt(num(z.rms2)),maxSquared:[String(z.max2[0]),String(z.max2[1])],rmsSquared:[String(z.rms2[0]),String(z.rms2[1])]}));}
function dominates(a,b){return a.every((x,k)=>cmp(x.max2,b[k].max2)<=0&&cmp(x.rms2,b[k].rms2)<=0)&&a.some((x,k)=>[[x.max2,b[k].max2],[x.rms2,b[k].rms2]].some(([u,v])=>cmp(u,mul(v,R(9801n,10000n)))<=0&&cmp(sub(v,u),R(1n,1000000n))>=0));}

// Each layer contains the original level and all equal-budget candidates
// passing exact per-level Pareto gates; valid edges preserve native transition
// max/RMS. Dynamic programming maximizes replaced level count.
function select(input,limits={}){
 deadline=Date.now()+Math.min(120000,Math.max(1,limits.millis??120000));pairs=0;pairLimit=Math.min(100000000,Math.max(1,limits.pairs??100000000));
 const {baseline,candidates,channels,scope}=input;
 let refuse=reason=>({status:'refuse',reason,lods:baseline?.lods??[]});
 const noWorse=(a,b)=>a.every((v,k)=>cmp(v.max2,b[k].max2)<=0&&cmp(v.rms2,b[k].rms2)<=0);
 const betterPath=(a,b)=>!b||a.score>b.score||(a.score===b.score&&a.path.some((v,i)=>v!==b.path[i]&&v<b.path[i]&&a.path.slice(0,i).every((w,j)=>w===b.path[j])));
 try {
 if(scope!=='authored-static-single-planar-chart-constant-other-attributes')return refuse('explicit authored scope required');
 if(!Array.isArray(channels)||channels.length<1||channels.length>2||new Set(channels.map(c=>c.key)).size!==channels.length||channels.some(c=>!['uvs','uv2s'].includes(c.key)||!Array.isArray(c.texels)||c.texels.length!==2||c.texels.some(v=>!Number.isSafeInteger(v)||v<1||v>65536)))return refuse('explicit active UV channels and texel scales required');
 if(!Array.isArray(baseline.lods)||!baseline.lods.length||!Array.isArray(candidates))return refuse('missing LOD lists');
 if(baseline.lods.length>16||candidates.length>16||candidates.some(r=>Array.isArray(r.lods)&&r.lods.length>16))return refuse('layer/source limit; whole baseline preserved');
 let prevSize=0,prevCount=baseline.base_indices.length;
 for(let l of baseline.lods){if(!Number.isFinite(l.size)||l.size<=prevSize||!Array.isArray(l.indices)||l.indices.length>=prevCount)return refuse('baseline distance/count order invalid');prevSize=l.size;prevCount=l.indices.length;}
 let c=exactChart(baseline,channels),options=candidates.map((r,i)=>({r,i})).filter(({r})=>JSON.stringify(r.positions)===JSON.stringify(baseline.positions)&&JSON.stringify(r.base_indices)===JSON.stringify(baseline.base_indices)&&channels.every(k=>JSON.stringify(r[k.key])===JSON.stringify(baseline[k.key]))&&Array.isArray(r.lods));
 let layers=[],lastBaseline=c.base,previous=[{mesh:c.base,source:'base',state:{score:0,path:[]}}],diagnostics={edgesTested:0,edgesAccepted:0};
 for(let [level,l]of baseline.lods.entries()){
  let b=c.build(l.indices),bm=exactOverlay(c.base,b,c.A,channels),bt=level===0?bm:exactOverlay(lastBaseline,b,c.A,channels),nodes=[{mesh:b,metrics:bm,indices:l.indices,source:'baseline'}],reasons=[],seen=new Set([JSON.stringify(l.indices)]);
  for(let {r,i} of options)for(let [j,k]of r.lods.entries()){
   if(k.indices?.length!==l.indices.length)continue;
   let key=JSON.stringify(k.indices);if(seen.has(key))continue;seen.add(key);
   try{let q=c.build(k.indices),qm=exactOverlay(c.base,q,c.A,channels);if(!dominates(qm,bm)){reasons.push([i,j,'no exact Pareto improvement']);continue;}
    nodes.push({mesh:q,metrics:qm,indices:k.indices,source:[i,j]});if(nodes.length>32)throw new RangeError('node limit; whole baseline preserved');
   }catch(e){if(e instanceof RangeError)throw e;reasons.push([i,j,e.message]);}
  }
  for(let [j,node]of nodes.entries()){
   for(let [i,prior]of previous.entries()){
    if(!prior.state)continue;
    diagnostics.edgesTested++;
    // Native baseline->baseline exactly equals its own reference; avoid
    // recomputation. At layer zero, candidate base error is its transition.
    let t=level===0?node.metrics:(i===0&&j===0?bt:exactOverlay(prior.mesh,node.mesh,c.A,channels));
    if(!noWorse(t,bt))continue;
    diagnostics.edgesAccepted++;
    let state={score:prior.state.score+(j===0?0:1),path:[...prior.state.path,j]};
    if(betterPath(state,node.state)){node.state=state;node.transition=t;}
   }
  }
  if(!nodes[0].state)throw Error('baseline path invariant failed');
  layers.push({nodes,bm,bt,reasons,l});previous=nodes;lastBaseline=b;
 }
 let winner=null;for(let x of previous)if(x.state&&betterPath(x.state,winner))winner=x.state;
 let decisions=[],lods=[];
 for(let [k,j]of winner.path.entries()){
  let z=layers[k],node=z.nodes[j],prior=k===0?c.base:layers[k-1].nodes[winner.path[k-1]].mesh;
  // Recompute the actual selected transition for audit, not another node's best path.
  let t=k===0?node.metrics:(winner.path[k-1]===0&&j===0?z.bt:exactOverlay(prior,node.mesh,c.A,channels));
  if(!noWorse(t,z.bt))throw Error('selected path invariant failed');
  decisions.push({source:node.source,triangles:z.l.indices.length/3,baseline:report(z.bm),selected:report(node.metrics),baselineTransition:report(z.bt),selectedTransition:report(t),qualified:z.nodes.length-1,reasons:z.reasons});
  lods.push({size:z.l.size,indices:node.indices});
 }
 return {status:'ok',lods,decisions,replacedLevels:winner.score,rejectedSourceCount:candidates.length-options.length,diagnostics:{...diagnostics,pairTests:pairs}};
 }catch(e){return refuse(e.message);}
}

export { select };
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 let data=JSON.parse(readFileSync(process.argv[2],'utf8'));
 if(Array.isArray(data)){
  const family=process.argv[3];if(!family)throw Error('native dump mode requires family prefix, synthetic single UV only');
  const baseline=data.find(x=>x.family===family+'_baseline'),candidates=data.filter(x=>process.argv[4]?x.family===family+'_uv_'+process.argv[4]:x.family.startsWith(family+'_uv_'));
  if(!baseline)throw Error('missing baseline family');
  data={scope:'authored-static-single-planar-chart-constant-other-attributes',channels:[{key:'uvs',texels:[1024,1024]}],baseline,candidates};
 }
 console.log(JSON.stringify(select(data),null,2));
}
