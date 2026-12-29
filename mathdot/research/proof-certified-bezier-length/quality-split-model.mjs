// Source-aligned model of quality split decisions only. Actual native candidate not executed.
const rng=seed=>()=>{seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return (seed>>>0)/4294967296;};
const families=['straight','smooth_arc','close_endpoint_loop','closed_loop','collinear_reversal','cusp_localized','random_3d','translated'];
function make(f,r){let l=128+Math.floor(r()*10240),h=256+Math.floor(r()*8192),z=Math.floor(r()*4096);
 if(f==='straight')return [[0,0,0],[l,0,0],[2*l,0,0],[3*l,0,0]];
 if(f==='smooth_arc')return [[0,0,0],[l,h,0],[2*l,h,0],[3*l,0,0]];
 if(f==='close_endpoint_loop')return [[0,0,0],[l,h,z],[-l,h,-z],[Math.floor(r()*100),0,0]];
 if(f==='closed_loop')return [[0,0,0],[l,h,z],[-l,h,-z],[0,0,0]];
 if(f==='collinear_reversal')return [[0,0,0],[l,0,0],[-h,0,0],[Math.floor(r()*100),0,0]];
 if(f==='cusp_localized')return [[0,0,0],[l,h,0],[l,h,0],[l-Math.floor(r()*300),h+Math.floor(r()*300),z%50]];
 let p=Array.from({length:4},()=>[0,1,2].map(()=>Math.floor((r()*2-1)*8192)));
 if(f==='translated')p=p.map(v=>v.map((x,j)=>x+[80000000,-70000000,60000000][j]));return p;
}
const dist=(a,b)=>Math.hypot(...a.map((x,j)=>x-b[j])),mid=(a,b)=>a.map((x,j)=>(x+b[j])/2);
function quality(p,interval=.2,tol=.001){if(p.some(v=>v.some(x=>!Number.isFinite(x)||Math.abs(x)>4096)))return{status:3};let points=1,length=0,upper=0,maxDepth=0,minChord=Infinity,maxChord=0;function f(p,d){maxDepth=Math.max(maxDepth,d);let c=dist(p[0],p[3]),u=dist(p[0],p[1])+dist(p[1],p[2])+dist(p[2],p[3]);if(u<=interval&&u-c<=tol*2**(-d)){points++;length+=c;upper+=u;minChord=Math.min(minChord,c);maxChord=Math.max(maxChord,c);return true}if(d>=10||points>=16384)return false;let a=mid(p[0],p[1]),b=mid(p[1],p[2]),c1=mid(p[2],p[3]),d1=mid(a,b),e=mid(b,c1),m=mid(d1,e);return f([p[0],a,d1,m],d+1)&&f([m,e,c1,p[3]],d+1)}let ok=f(p,0);return{status:ok?(minChord>1.1920928955e-7?1:5):4,points,length,upper,maxDepth,minChord,maxChord}}
const rows=[];
for(const seed of [0x246813,0xF13579]){let r=rng(seed);for(const family of families){let s={seed,family,accepted:0,invalid:0,budget:0,degenerate:0,max_points:0,max_gap:0,max_depth:0};for(let i=0;i<32;i++){let q=quality(make(family,r).map(v=>v.map(x=>x/1024)));if(q.status===1){s.accepted++;s.max_points=Math.max(s.max_points,q.points);s.max_gap=Math.max(s.max_gap,q.upper-q.length);s.max_depth=Math.max(s.max_depth,q.maxDepth);}else if(q.status===3)s.invalid++;else if(q.status===4)s.budget++;else s.degenerate++;}rows.push(s);}}
console.log(JSON.stringify({warning:'Binary64 source split model only; native tangents, real_t sample and cumulative checks may refuse additional cases',rows},null,2));
