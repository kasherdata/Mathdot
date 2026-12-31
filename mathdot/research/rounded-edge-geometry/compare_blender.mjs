// Original CPU ray model evaluating actual Blender-produced triangles/loop normals.
import fs from "node:fs";
let source=fs.readFileSync(new URL("./witness.mjs",import.meta.url),"utf8").split('if(typeof process!=="undefined"){const a=process.argv')[0];
const input=JSON.parse(fs.readFileSync(process.argv[2],"utf8"));
const extra=`
function tree(T){let lo=[0,1,2].map(i=>Math.min(...T.map(t=>t.lo[i]))),hi=[0,1,2].map(i=>Math.max(...T.map(t=>t.hi[i])));if(T.length<=8)return {lo,hi,T};let k=hi.map((x,i)=>x-lo[i]).indexOf(Math.max(...hi.map((x,i)=>x-lo[i])));T.sort((a,b)=>a.ctr[k]-b.ctr[k]);let z=T.length>>1;return {lo,hi,L:tree(T.slice(0,z)),R:tree(T.slice(z))}}
function fromBlender(m){let T=m.tri.map(t=>{let vs=t.vid.map((id,j)=>({p:m.v[id],n:norm(t.n[j])})),ps=vs.map(x=>x.p),[a,b,d]=vs;return {a,b,d,lo:a.p.map((_,i)=>Math.min(...ps.map(p=>p[i]))),hi:a.p.map((_,i)=>Math.max(...ps.map(p=>p[i]))),ctr:mul(add(add(a.p,b.p),d.p),1/3)}});return {tree:tree(T),tri:T.length,verts:m.v.length,badEdges:m.bad_edges}}
for(let [k,arr] of Object.entries(inData.modes))meshes["blender"+k]=arr.map(fromBlender);
return run(frame,Object.keys(inData.modes).map(x=>"blender"+x));
`;
const f=new Function("inData","frame",source+"\n"+extra);
console.log(JSON.stringify(f(input,Number(process.argv[3]||0))));
