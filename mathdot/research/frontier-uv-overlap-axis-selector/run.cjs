"use strict";
const assert=(c,m)=>{if(!c)throw Error(m)};
const axes=[[1,0],[0,1],[1,1],[1,-1],[2,1],[1,2],[2,-1],[1,-2]];
const cross=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
const box=(t,a)=>{const p=t.map(v=>v[0]*a[0]+v[1]*a[1]);return [Math.min(...p),Math.max(...p)]};
const sorted=(ts,a,w)=>{const b=ts.map((t,i)=>[...box(t,a),i]);w.project+=ts.length;b.sort((a,b)=>{w.sort++;return a[0]-b[0]||a[2]-b[2]});return b};
function count(b,w){const hi=b.map(x=>x[1]).sort((a,b)=>{w.sort++;return a-b});let k=0,n=0;for(let i=0;i<b.length;i++){while(k<hi.length&&hi[k]<=b[i][0])k++;n+=i-k;w.count++}return n}
function sat(a,b,w){for(const t of [a,b])for(let i=0;i<3;i++){const u=t[i],v=t[(i+1)%3],axis=[v[1]-u[1],u[0]-v[0]];const p=box(a,axis),q=box(b,axis);w.sat++;if(p[1]<=q[0]||q[1]<=p[0])return false}return true}
function run(ts,mode){assert(ts.every(t=>t.length===3&&t.every(p=>p.every(x=>Number.isInteger(x)&&Math.abs(x)<=1e6))&&cross(...t)!==0),"unsupported triangle");
 const w={project:0,sort:0,count:0,pair:0,filter:0,sat:0},s1=sorted(ts,axes[0],w),s2=sorted(ts,axes[1],w);
 let n1=count(s1,w),n2=count(s2,w),k=n1<=n2?0:1,b=k===0?s1:s2,nb=Math.min(n1,n2);
 if(mode==="hybrid"&&nb>16*ts.length){for(let i=2;i<axes.length;i++){const z=sorted(ts,axes[i],w),c=count(z,w);if(c<nb){k=i;b=z;nb=c}if(nb<=4*ts.length)break}}
 const bx=Array(ts.length),by=Array(ts.length);for(const [l,h,i] of s1)bx[i]=[l,h];for(const [l,h,i] of s2)by[i]=[l,h];
 let hit=0,hash=0;for(let i=0;i<b.length;i++)for(let j=i+1;j<b.length&&b[j][0]<b[i][1];j++){w.pair++;let p=b[i][2],q=b[j][2];w.filter++;if(bx[p][1]<=bx[q][0]||bx[q][1]<=bx[p][0]||by[p][1]<=by[q][0]||by[q][1]<=by[p][0])continue;if(sat(ts[p],ts[q],w)){hit++;hash=(hash+((Math.min(p,q)+1)*73856093^(Math.max(p,q)+1)*19349663))>>>0}}
 assert(w.pair===nb,"pair count");return {k,hit,hash,w,proxy:w.project*6+w.sort+w.count+w.pair*2+w.filter*4+w.sat*12}
}
function rand(seed){return()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}}
function make(n,kind,seed){let r=rand(seed),ts=[];for(let i=0;i<n;i++){let x,y,u,v;switch(kind){
case "diagonal": x=i*4;y=i*4;u=900;v=-900;break;
case "other_diagonal":x=i*4;y=-i*4;u=1000;v=1000;break;
case "slope2":x=i*4;y=i*8;u=1200;v=-600;break;
case "slopehalf":x=i*8;y=-i*4;u=600;v=1200;break;
case "axislong":x=i*4;y=0;u=0;v=1200;break;
case "grid":x=(i%Math.ceil(Math.sqrt(n)))*15;y=Math.floor(i/Math.ceil(Math.sqrt(n)))*15;u=4;v=2;break;
case "dense":x=Math.floor(r()*30);y=Math.floor(r()*30);u=100;v=120;break;
case "opposite":x=i*3;y=i*3;u=900;v=i%2?900:-900;break;
case "random":x=Math.floor(r()*10000);y=Math.floor(r()*10000);u=Math.floor(r()*70)+1;v=Math.floor(r()*70)+1;break;
case "skew":x=i*4;y=i*5;u=1000;v=-800;break;
case "crossing":x=(i%2?1:-1)*i*2;y=i*2;u=900;v=i%2?-900:900;break;
case "nested":x=-i;y=-i;u=2*i+5;v=2*i+5;break;
default:throw Error(kind)}
const jitter=Math.floor(r()*3);x+=jitter;y-=jitter;const t=[[x,y],[x+u,y+v],[x+u+3,y+v-5]];assert(cross(...t)!==0,"gen");ts.push(t)}return ts}
function brute(ts){let hit=0,hash=0,w={sat:0};for(let p=0;p<ts.length;p++)for(let q=p+1;q<ts.length;q++)if(sat(ts[p],ts[q],w)){hit++;hash=(hash+((p+1)*73856093^(q+1)*19349663))>>>0}return [hit,hash]}
function test(){const kinds=["diagonal","other_diagonal","slope2","slopehalf","axislong","grid","dense","opposite","random","skew","crossing","nested"];let rows=[];for(const kind of kinds)for(const n of [192,768])for(let seed=11;seed<15;seed++){const ts=make(n,kind,seed*99877+122);const a=run(ts,"base"),b=run(ts,"hybrid");assert(a.hit===b.hit&&a.hash===b.hash,"difference");if(n===192){const z=brute(ts);assert(a.hit===z[0]&&a.hash===z[1],"brute")};rows.push({kind,n,seed,a,b})}return rows}

"use strict";
const gcd=(a,b)=>{a=a<0n?-a:a;b=b<0n?-b:b;while(b){let r=a%b;a=b;b=r}return a};
const f=(n,d=1n)=>{if(!d)throw Error("zero denominator");if(d<0n){n=-n;d=-d};let g=gcd(n,d);return[n/g,d/g]};
const add=(a,b)=>f(a[0]*b[1]+b[0]*a[1],a[1]*b[1]),sub=(a,b)=>f(a[0]*b[1]-b[0]*a[1],a[1]*b[1]),mul=(a,b)=>f(a[0]*b[0],a[1]*b[1]),div=(a,b)=>f(a[0]*b[1],a[1]*b[0]);
const cr=(a,b,c)=>sub(mul(sub(b[0],a[0]),sub(c[1],a[1])),mul(sub(b[1],a[1]),sub(c[0],a[0])));
function clipArea(A,B){let p=A.map(v=>v.map(x=>f(BigInt(x)))),q=B.map(v=>v.map(x=>f(BigInt(x))));if(cr(...q)[0]<0n)q.reverse();for(let i=0;i<3;i++){const a=q[i],b=q[(i+1)%3],z=[];for(let j=0;j<p.length;j++){const u=p[j],v=p[(j+1)%p.length],du=cr(a,b,u),dv=cr(a,b,v);if(du[0]>=0n)z.push(u);if((du[0]<0n)!==(dv[0]<0n)){const t=div(du,sub(du,dv));z.push([add(u[0],mul(t,sub(v[0],u[0]))),add(u[1],mul(t,sub(v[1],u[1])))])}}p=z}
 let sum=f(0n);for(let i=0;i<p.length;i++){const a=p[i],b=p[(i+1)%p.length];sum=add(sum,sub(mul(a[0],b[1]),mul(a[1],b[0])))}return sum[0]!==0n}
function testOracle(sat,cross,rand){const r=rand(72085513);let n=0,pos=0,zero=0;const A=[[0,0],[10,0],[0,10]];const examples=[[[10,0],[20,0],[10,10]],[[0,0],[10,0],[10,-10]],[[0,0],[10,0],[0,10]],[[3,3],[5,3],[3,5]],[[5,5],[10,5],[5,10]],[[5,4],[10,4],[5,10]],[[1,0],[0,1],[-2,-2]],[[999990,999990],[1000000,999990],[999990,1000000]]];
function check(a,b){let exact=clipArea(a,b),actual=sat(a,b,{sat:0});if(exact!==actual)throw Error("oracle mismatch");n++;if(exact)pos++;else zero++}
for(const b of examples)check(A,b);
for(let i=0;i<1500;i++){const a=Array.from({length:3},()=>[Math.floor(r()*41)-20,Math.floor(r()*41)-20]),b=Array.from({length:3},()=>[Math.floor(r()*41)-20,Math.floor(r()*41)-20]);if(cross(...a)&&cross(...b))check(a,b)}
return {n,pos,zero}}
function bvh(ts){const w={project:0,sort:0,count:0,pair:0,filter:0,sat:0,build:0,node:0};const arr=ts.map((t,i)=>{w.project+=2;return {i,x:box(t,axes[0]),y:box(t,axes[1])}});
function tree(a){let b={x:[Infinity,-Infinity],y:[Infinity,-Infinity]};for(const p of a){w.build++;for(const k of ["x","y"]){b[k][0]=Math.min(b[k][0],p[k][0]);b[k][1]=Math.max(b[k][1],p[k][1])}}if(a.length<=8){b.a=a;return b};const k=b.x[1]-b.x[0]>b.y[1]-b.y[0]?"x":"y";a.sort((p,q)=>{w.sort++;return p[k][0]+p[k][1]-q[k][0]-q[k][1]});let m=a.length>>1;b.l=tree(a.slice(0,m));b.r=tree(a.slice(m));b.n=a.length;return b}
function overlap(a,b){return a.x[1]>b.x[0]&&b.x[1]>a.x[0]&&a.y[1]>b.y[0]&&b.y[1]>a.y[0]}
let hit=0,hash=0;function pair(a,b){w.pair++;if(!overlap(a,b))return;w.filter++;let p=a.i,q=b.i;if(sat(ts[p],ts[q],w)){hit++;hash=(hash+((Math.min(p,q)+1)*73856093^(Math.max(p,q)+1)*19349663))>>>0}}
function visit(a,b){w.node++;if(!overlap(a,b))return;if(a===b){if(a.a){for(let i=0;i<a.a.length;i++)for(let j=i+1;j<a.a.length;j++)pair(a.a[i],a.a[j]);return}visit(a.l,a.l);visit(a.l,a.r);visit(a.r,a.r);return}
if(a.a&&b.a){for(const p of a.a)for(const q of b.a)pair(p,q);return}if(!b.a&&(a.a||a.n<b.n)){visit(a,b.l);visit(a,b.r)}else{visit(a.l,b);visit(a.r,b)}}
const root=tree(arr);visit(root,root);return {hit,hash,w,proxy:w.project*6+w.sort+w.build*4+w.node*4+w.pair*4+w.sat*12}}
function compare(){const kinds=["diagonal","other_diagonal","slope2","slopehalf","axislong","grid","dense","opposite","random","skew","crossing","nested"];let rows=[];for(const kind of kinds)for(const seed of [3879,8591]){const ts=make(384,kind,seed);let all={},tm={};for(const name of seed===3879?["bvh","base","hybrid"]:["hybrid","base","bvh"]){let t=Date.now();all[name]=name==="bvh"?bvh(ts):run(ts,name);tm[name]=Date.now()-t}assert(Object.values(all).every(x=>x.hit===all.base.hit&&x.hash===all.base.hash),"bvh mismatch");rows.push({kind,seed,all,tm})}return rows}
function heldoutOracle(){const r=rand(9937812);let total=0,overlaps=0,cases=0;for(let z=0;z<24;z++){const ts=[];while(ts.length<18){const a=Array.from({length:3},()=>[Math.floor(r()*51)-25,Math.floor(r()*51)-25]);if(cross(...a))ts.push(a)}let hit=0,hash=0;for(let p=0;p<ts.length;p++)for(let q=p+1;q<ts.length;q++){total++;if(clipArea(ts[p],ts[q])){hit++;hash=(hash+((p+1)*73856093^(q+1)*19349663))>>>0}}let a=run(ts,"base"), b=run(ts,"hybrid"), c=bvh(ts);for(const d of [a,b,c])assert(d.hit===hit&&d.hash===hash,"independent clipping set");overlaps+=hit;cases++}return{cases,total,overlaps}}
function offAxis(){let z=[];for(const [u,v] of [[997,-421],[761,-937],[300,-971],[521,763],[-923,313]])for(let kind=0;kind<2;kind++){let ts=[],r=rand(613+kind);for(let i=0;i<384;i++){let x=kind?Math.floor(r()*100):i*5,y=kind?Math.floor(r()*100):Math.round(-i*5*u/v);ts.push([[x,y],[x+u,y+v],[x+u+3,y+v-5]])}const a=run(ts,"base"),b=run(ts,"hybrid");assert(a.hit===b.hit&&a.hash===b.hash,"offaxis");z.push({u,v,kind,a,b})}return z}

console.log(JSON.stringify({main:test(),comparison:compare(),pairOracle:testOracle(sat,cross,rand),extra:{oracle:heldoutOracle(),offAxis:offAxis()}},null,2));
