// Generic planar rectangular ImporterMesh JSON audit; numerical, not formal predicates.
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';

const N=32,B=8,TEX=[1024,1024],EPS=1e-10;
let seed=0x528f1b93;function rng(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return (seed+.5)/4294967296;}const range=(a,b)=>a+(b-a)*rng();
const sub=(a,b)=>[a[0]-b[0],a[1]-b[1]],cross=(a,b)=>a[0]*b[1]-a[1]*b[0],dot=(a,b)=>a[0]*b[0]+a[1]*b[1],area=(a,b,c)=>cross(sub(b,a),sub(c,a)),mix=(a,b,t)=>[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t];
function tri(p,uv){let a=area(...p);if(!(a>EPS))throw Error('degenerate triangle');return {p,uv,a,bb:[Math.min(...p.map(q=>q[0])),Math.min(...p.map(q=>q[1])),Math.max(...p.map(q=>q[0])),Math.max(...p.map(q=>q[1]))]};}
function interp(t,x){let [a,b,c]=t.p,u=area(a,x,c)/t.a,v=area(a,b,x)/t.a,w=1-u-v;return [w*t.uv[0][0]+u*t.uv[1][0]+v*t.uv[2][0],w*t.uv[0][1]+u*t.uv[1][1]+v*t.uv[2][1]];}
function contains(t,p){return area(t.p[0],t.p[1],p)>=-EPS&&area(t.p[1],t.p[2],p)>=-EPS&&area(t.p[2],t.p[0],p)>=-EPS;}
function clip(poly,t){let out=poly;for(let k=0;k<3;k++){let a=t.p[k],b=t.p[(k+1)%3],inp=out;out=[];if(!inp.length)break;let p=inp[inp.length-1],dp=area(a,b,p);for(let q of inp){let dq=area(a,b,q),ip=dp>=-EPS,iq=dq>=-EPS;if(ip!==iq){let tt=dp/(dp-dq);out.push(mix(p,q,Math.max(0,Math.min(1,tt))));}if(iq)out.push(q);p=q;dp=dq;}}return out;}
function delta(a,b,p){let x=sub(interp(a,p),interp(b,p));return [x[0]*TEX[0],x[1]*TEX[1]];}
function overlay(old,cand,targetArea){let max=0,sq=0,A=0,vertexOnly=0,intersectionN=0;for(let a of old)for(let b of cand){if(a.bb[0]>b.bb[2]+EPS||a.bb[2]<b.bb[0]-EPS||a.bb[1]>b.bb[3]+EPS||a.bb[3]<b.bb[1]-EPS)continue;let poly=clip(a.p,b);if(poly.length<3)continue;let d=poly.map(p=>delta(a,b,p));for(let i=1;i<poly.length-1;i++){let ar=area(poly[0],poly[i],poly[i+1])/2;if(ar<=EPS)continue;A+=ar;let v=[d[0],d[i],d[i+1]],s=v.reduce((s,p)=>s+dot(p,p),0)+dot(v[0],v[1])+dot(v[0],v[2])+dot(v[1],v[2]);sq+=ar*s/6;for(let p of v)max=Math.max(max,Math.hypot(...p));intersectionN++;}
for(let p of a.p){if(contains(b,p))vertexOnly=Math.max(vertexOnly,Math.hypot(...delta(a,b,p)));}for(let p of b.p){if(contains(a,p))vertexOnly=Math.max(vertexOnly,Math.hypot(...delta(a,b,p)));}}
return {valid:Math.abs(A-targetArea)<=1e-7,area:A,max,sq,vertexOnly,intersectionN};}
function polyArea(p){let a=0;for(let i=0;i<p.length;i++)a+=cross(p[i],p[(i+1)%p.length]);return Math.abs(a)/2;}
function rectGuard(ts,w,h){let sum=0;for(let t of ts){if(!(t.a>EPS)||t.p.some(p=>p[0]<-EPS||p[0]>w+EPS||p[1]<-EPS||p[1]>h+EPS))return false;sum+=t.a/2;}if(Math.abs(sum-w*h)>1e-7)return false;for(let i=0;i<ts.length;i++)for(let j=i+1;j<ts.length;j++){let a=ts[i],b=ts[j];if(a.bb[0]>=b.bb[2]-EPS||a.bb[2]<=b.bb[0]+EPS||a.bb[1]>=b.bb[3]-EPS||a.bb[3]<=b.bb[1]+EPS)continue;if(polyArea(clip(a.p,b))>1e-8)return false;}return true;}

function auditFamily(row){
 let refuse=reason=>({family:row?.family??'unknown',status:'refuse',reason});
 if(!Array.isArray(row.positions)||!Array.isArray(row.uvs)||row.positions.length!==row.uvs.length||row.positions.length<3)return refuse('invalid positions/uvs');
 if(row.positions.some(p=>!Array.isArray(p)||p.length!==3||p.some(x=>!Number.isFinite(x)))||row.uvs.some(p=>!Array.isArray(p)||p.length!==2||p.some(x=>!Number.isFinite(x))))return refuse('nonfinite/invalid vector');
 let axis=[0,1,2].find(k=>row.positions.every(p=>p[k]===row.positions[0][k]));if(axis===undefined)return refuse('not exactly coplanar axis-aligned fixture');
 let axes=[0,1,2].filter(k=>k!==axis),lo=axes.map(k=>Math.min(...row.positions.map(p=>p[k]))),hi=axes.map(k=>Math.max(...row.positions.map(p=>p[k])));if(hi.some((x,i)=>!(x>lo[i])))return refuse('degenerate chart rectangle');
 let xy=row.positions.map(p=>axes.map((k,i)=>(p[k]-lo[i])/(hi[i]-lo[i]))),seen=new Set();for(let p of xy){let k=p.join(',');if(seen.has(k))return refuse('duplicate projected positions; chart/seam underdetermined');seen.add(k);}
 function build(ind,sign){if(!Array.isArray(ind)||ind.length===0||ind.length%3!==0||ind.some(i=>!Number.isInteger(i)||i<0||i>=xy.length))throw Error('invalid/empty indices');let out=[];for(let i=0;i<ind.length;i+=3){let ids=ind.slice(i,i+3),p=ids.map(j=>xy[j]),a=area(...p);if(Math.abs(a)<=EPS)throw Error('degenerate triangle');if(a*sign<=0)throw Error('inconsistent winding');if(sign<0)ids=[ids[0],ids[2],ids[1]];out.push(tri(ids.map(j=>xy[j]),ids.map(j=>row.uvs[j])));}return out;}
 let base,sign;try{let ind=row.base_indices;if(!Array.isArray(ind)||ind.length<3||ind.slice(0,3).some(i=>!Number.isInteger(i)||i<0||i>=xy.length))return refuse('invalid base indices');sign=Math.sign(area(...ind.slice(0,3).map(i=>xy[i])));if(!sign)return refuse('degenerate first base triangle');base=build(ind,sign);}catch(e){return refuse('base '+e.message);}
 if(!rectGuard(base,1,1))return refuse('base is not verified rectangular tiling');
 const lods=[];for(let [i,l]of (row.lods||[]).entries()){try{let b=build(l.indices,sign);if(!rectGuard(b,1,1)){lods.push({i,size:l.size,status:'refuse',reason:'candidate is not verified rectangular tiling'});continue;}let c=overlay(base,b,1);if(!c.valid){lods.push({i,size:l.size,status:'refuse',reason:'overlay coverage mismatch',area:c.area});continue;}lods.push({i,size:l.size,status:'ok',triangles:b.length,maxTexelError:c.max,rmsTexelError:Math.sqrt(c.sq/c.area),vertexOnlyMax:c.vertexOnly,overlayArea:c.area,withinOneTexel:c.max<=1+1e-9});}catch(e){lods.push({i,size:l.size,status:'refuse',reason:e.message});}}
 return {family:row.family,status:lods.length?'ok':'no_lods',baseTriangles:base.length,axis,lods};
}
function auditAll(rows){if(!Array.isArray(rows))throw Error('expected JSON array');return rows.map(auditFamily);}

const rows=JSON.parse(readFileSync(process.argv[2],'utf8'));const result=auditAll(rows);for(let i=0;i<rows.length;i++){const a=rows[i];if(Array.isArray(a.base_indices))result[i].baseIndexHash=createHash('sha256').update(JSON.stringify(a.base_indices)).digest('hex');for(let j=0;j<(result[i].lods||[]).length;j++){const l=a.lods[j];if(Array.isArray(l.indices))result[i].lods[j].indexHash=createHash('sha256').update(JSON.stringify(l.indices)).digest('hex');}}console.log(JSON.stringify(result,null,2));
