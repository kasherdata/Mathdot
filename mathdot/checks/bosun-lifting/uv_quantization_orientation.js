// AI-agent-authored independent offline UV precision witness. No engine dependency.
// See Khronos glTF 2.0 https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html
// This is ONLY the nearest-UNORM16 quantization preimage with normalized clamp.
// It certifies a triangle's UV orientation under that stated grid uncertainty,
// not full tangent quality, MikkTSpace output, actual importer behavior, or GPU rendering.
// Run node uv_quantization_orientation.js. Timing varies by host; seeded results are fixed.
function witness(){
 const MAX=65535;let seed=0xf27ac128;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}function ri(n){return Math.floor(rnd()*n)}function clamp(q){return Math.max(0,Math.min(MAX,q))}
 // each encoded UNORM coordinate c; preimage includes both half-step endpoints, clipped to normalized [0,1]. doubled code units keep corners exact.
 function box(q){return q.map(v=>[Math.max(0,2*v-1),Math.min(2*MAX,2*v+1)])}
 function det(p){return (p[2]-p[0])*(p[5]-p[1])-(p[4]-p[0])*(p[3]-p[1])}
 function oracle(b){let lo=Infinity,hi=-Infinity;for(let m=0;m<64;m++){const p=b.map((v,i)=>v[(m>>i)&1]);let a=det(p);lo=Math.min(lo,a);hi=Math.max(hi,a)}return [lo,hi]}
 function specialized(b){let lo=Infinity,hi=-Infinity;for(let m=0;m<8;m++){let x0=b[0][m&1],x1=b[2][(m>>1)&1],x2=b[4][(m>>2)&1];let c0=x2-x1,c1=x0-x2,c2=x1-x0;let l=c0*b[1][c0<0?1:0]+c1*b[3][c1<0?1:0]+c2*b[5][c2<0?1:0],h=c0*b[1][c0<0?0:1]+c1*b[3][c1<0?0:1]+c2*b[5][c2<0?0:1];lo=Math.min(lo,l);hi=Math.max(hi,h)}return [lo,hi]}
 function sign([lo,hi]){return lo>0?1:hi<0?-1:0}
 function cheap(q){let p=q.map(v=>2*v),d=det(p),e=2*(Math.abs(p[2]-p[0])+Math.abs(p[3]-p[1])+Math.abs(p[4]-p[0])+Math.abs(p[5]-p[1]))+8;return [d-e,d+e]}
 const cases=[];for(let group of ['uniform','thin','tiny','boundary','mirrored','collinear'])for(let i=0;i<1200;i++){let q;if(group==='uniform')q=Array.from({length:6},()=>ri(MAX+1));else if(group==='boundary'){q=Array.from({length:6},()=>[0,1,2,MAX-2,MAX-1,MAX][ri(6)])}else if(group==='tiny'){let x=ri(MAX+1),y=ri(MAX+1);q=[x,y,clamp(x+ri(11)-5),clamp(y+ri(11)-5),clamp(x+ri(11)-5),clamp(y+ri(11)-5)]}else{let x=ri(MAX+1),y=ri(MAX+1),dx=ri(20001)-10000,dy=ri(20001)-10000;let a=group==='collinear'?2:1+ri(3);if(group==='collinear'){x=12000+ri(30000);y=12000+ri(30000);dx=ri(3001)-1500;dy=ri(3001)-1500}let e=group==='collinear'?0:ri(5)-2;q=[x,y,clamp(x+dx),clamp(y+dy),clamp(x+a*dx+e),clamp(y+a*dy+e)];if(group==='mirrored'){q=[q[0],q[1],q[4],q[5],q[2],q[3]]}}cases.push({group,q,b:box(q)})}
 function fastOracle(b){let lo=Infinity,hi=-Infinity;for(let m=0;m<64;m++){let x0=b[0][m&1],y0=b[1][(m>>1)&1],x1=b[2][(m>>2)&1],y1=b[3][(m>>3)&1],x2=b[4][(m>>4)&1],y2=b[5][(m>>5)&1];let v=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0);lo=Math.min(lo,v);hi=Math.max(hi,v)}return [lo,hi]}
 const stats={};let mismatches=0,cheapFalse=0,unsafePoint=0,pointCanReverse=0,hybridDisagreements=0,interiorViolations=0,mirrorMismatches=0,example=null;
 for(let {group,q,b} of cases){let a=oracle(b),c=specialized(b),ch=sign(cheap(q)),s=sign(c),point=Math.sign(det(q));let k=stats[group]??={n:0,certified:0,cheap:0,naiveUncertain:0,recovered:0};k.n++;if(s)k.certified++;if(ch)k.cheap++;if(s&&!ch){k.recovered++;if(!example)example={group,q,range:c,cheapRange:cheap(q)}}if(point&&!s){k.naiveUncertain++;unsafePoint++;if((point>0&&c[0]<0)||(point<0&&c[1]>0))pointCanReverse++}if((ch||sign(specialized(b)))!==sign(a))hybridDisagreements++;if(ch&&ch!==s)cheapFalse++;if(a[0]!==c[0]||a[1]!==c[1])mismatches++;
 let m=specialized([b[0],b[1],b[4],b[5],b[2],b[3]]);if(m[0]!==-c[1]||m[1]!==-c[0])mirrorMismatches++;
 for(let j=0;j<12;j++){let p=b.map(([l,h])=>l+(h-l)*rnd()),v=det(p);if(v<c[0]-1e-5||v>c[1]+1e-5)interiorViolations++}
 }const timing={};let checksum=null;const approaches={brute:({b})=>sign(fastOracle(b)),eight_corners:({b})=>sign(specialized(b)),hybrid:({b,q})=>sign(cheap(q))||sign(specialized(b))};for(const [name,f] of Object.entries(approaches)){const times=[];for(let rep=0;rep<11;rep++){let acc=0;const t=Date.now();for(let n=0;n<15;n++)for(let e of cases)acc+=f(e);const dt=Date.now()-t;if(checksum!==null&&acc!==checksum)throw Error('benchmark semantic difference');checksum=acc;if(rep>1)times.push(dt)}times.sort((a,b)=>a-b);timing[name]={median_ms:times[4],min_ms:times[0],max_ms:times[8],triangles_per_sample:cases.length*15}}return {timing,checksum,total:cases.length,mismatches,mirrorMismatches,interiorSamples:cases.length*12,interiorViolations,cheapFalse,unsafePoint,pointCanReverse,hybridDisagreements,stats,example};
}
const result=witness(); if(result.mismatches||result.mirrorMismatches||result.interiorViolations||result.cheapFalse||result.hybridDisagreements) throw Error("Failed witness");console.log(JSON.stringify(result,null,2));
