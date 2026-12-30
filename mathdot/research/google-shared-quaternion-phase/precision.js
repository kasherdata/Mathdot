// F32 separate-rounded reconstruction with one sin/cos per group; no native timings.
const {make,fromPhase,sphere,pose,slerp}=require('./model.js');
const f=Math.fround,dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.hypot(...a),unit=a=>a.map(x=>x/norm(a)),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,s)=>a.map(x=>x*s);
const pack=(a,b)=>{const aa=unit(a.map(f));return [aa,unit(sub(b.map(f),mul(aa,dot(aa,b.map(f)))))].map(v=>v.map(f));};
function run(seed){
 const M=make(seed,'exact',48,64),B=M.bases.map(b=>pack(...b)),P=M.phases.map(v=>{const lo=f(Math.min(...v)),hi=f(Math.max(...v));return {lo,hi,code:v.map(a=>Math.round((a-lo)/(hi-lo)*65535))};});
 let maxQ=0,maxNorm=0,maxSkin=0,queries=0;
 for(let k=0;k<M.F-1;k++)for(const t of [0,.25,.5,.75,1]){
 const phases=P.map(({lo,hi,code})=>lo+((1-t)*code[k]+t*code[k+1])*(hi-lo)/65535);
 const cf=phases.map(p=>[f(Math.cos(f(p))),f(Math.sin(f(p)))]);
 const q0=B.map((b,j)=>fromPhase(b,phases[M.group[j]]));
 const q1=B.map((b,j)=>{const [c,s]=cf[M.group[j]],q=b[0].map((x,i)=>f(f(x*c)+f(b[1][i]*s)));maxNorm=Math.max(maxNorm,Math.abs(norm(q)-1));const n=unit(q);maxQ=Math.max(maxQ,2*sphere(q0[j],n));return n;});
 const p0=pose(M,q0),p1=pose(M,q1);
 for(let j=0;j<M.N;j++)maxSkin=Math.max(maxSkin,norm(sub(p0[j].p,p1[j].p)));queries+=M.N;
 }
 return {seed,queries,maxQ,maxNorm,maxSkin,sinCosPairsPerSample:5,independentPairs:48};
}
if(typeof module!=='undefined')module.exports={run};
