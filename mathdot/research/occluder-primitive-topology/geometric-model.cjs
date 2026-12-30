// CPU planar witness for actual native imported and baked arrays.
function cross(a,b,c){return(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);}
function inside(t,q){let a=t.map((v,i)=>cross(v,t[(i+1)%3],q));return a.every(x=>x>=0)||a.every(x=>x<=0);}
function dist(a,b,p){let x=b[0]-a[0],y=b[1]-a[1],t=Math.max(0,Math.min(1,((p[0]-a[0])*x+(p[1]-a[1])*y)/(x*x+y*y)));return Math.hypot(a[0]+t*x-p[0],a[1]+t*y-p[1]);}
function prove(r){let o={};for(let [name,data]of Object.entries(r)){if(!data.occluder){o[name]={baked:false};continue;}let s=data.surfaces[0],b=data.occluder,V=s.vertices,I=s.indices,tri=Array.from({length:b.indices.length/3},(_,i)=>b.indices.slice(3*i,3*i+3).map(j=>b.vertices[j])),lines=s.primitive===1?Array.from({length:I.length/2},(_,i)=>[V[I[2*i]],V[I[2*i+1]]]):s.primitive===2?I.slice(1).map((j,i)=>[V[I[i]],V[j]]):[];
 let p=[0,0],actual=s.primitive===0?Math.min(...I.map(j=>Math.hypot(V[j][0],V[j][1]))):lines.length?Math.min(...lines.map(l=>dist(...l,p))):null,edge=Math.min(...tri.flatMap(t=>t.map((v,i)=>dist(v,t[(i+1)%3],p))));
 let good=0,bad=0,n=128;
 for(let i=0;i<n;i++)for(let j=0;j<n;j++){let q=[-2+4*(i+.5)/n,-2+4*(j+.5)/n];if(!tri.some(t=>inside(t,q)))continue;good++;let d=s.primitive===0?Math.min(...I.map(k=>Math.hypot(V[k][0]-q[0],V[k][1]-q[1]))):lines.length?Math.min(...lines.map(l=>dist(...l,q))):0;if(d>.1)bad++;}
 o[name]={baked:true,primitive:s.primitive,bakedTriangleAreas:tri.map(t=>Math.abs(cross(...t))/2),centerInBoth:tri.every(t=>inside(t,p)),centerDistanceToRenderedPrimitive:actual,centerDistanceToNearestBakedTriangleEdge:edge,centeredDiscRadius:actual==null?null:Math.min(actual,edge),gridCovered:good,gridCoveredAndDistanceOverPointOneFromSourcePrimitive:bad,gridTotal:n*n};}
 return o;}
if(typeof require!=="undefined"&&require.main===module){let r=require("./native-results.json");console.log(JSON.stringify(prove(r),null,2));}
