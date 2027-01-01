function run(){
 const N=128,B=8,R=24,eps=.002,rad=[1,2,4,8,12,16,24],K=[[1,2.5],[2,2],[4,1.3],[6,1.15]],families=["smooth","lowcontrast","localized","randomHDR","constant","farRing"];
 let seed=0x651cb8;const rng=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296),mod=x=>(x+N)%N;
 function kernel(alpha,beta){let a=[],s=0;for(let y=-R;y<=R;y++)for(let x=-R;x<=R;x++)if(x*x+y*y<=R*R){let w=(1+(x*x+y*y)/(alpha*alpha))**(-beta);a.push([x,y,w,x*x+y*y]);s+=w}
 let lists=rad.map(r=>a.filter(q=>q[3]<=r*r)),m=lists.map(l=>l.reduce((s,q)=>s+q[2],0));return {a,s,lists,m,tail:m.map(x=>(s-x)/s)}}
 function image(f){let a=new Float64Array(N*N),cx=48+Math.floor(rng()*32),cy=48+Math.floor(rng()*32);
 for(let y=0;y<N;y++)for(let x=0;x<N;x++){let d=Math.hypot(x-cx,y-cy),v;
 switch(f){case "smooth":v=.35+.12*Math.sin(x*.04)*Math.cos(y*.05);break;case "lowcontrast":v=.2+.002*rng();break;case "localized":v=.1+.003*rng()+((d<7)?8:0);break;case "randomHDR":v=rng()*8;break;case "constant":v=.5;break;default:v=d>=11&&d<=15?8:0;}a[y*N+x]=v}return {a,cx,cy}}
 function extrema(a){let tiles=[],lo=Infinity,hi=-Infinity;for(let ty=0;ty<N/B;ty++)for(let tx=0;tx<N/B;tx++){let mn=Infinity,mx=-Infinity;for(let y=ty*B;y<(ty+1)*B;y++)for(let x=tx*B;x<(tx+1)*B;x++){let v=a[y*N+x];mn=Math.min(mn,v);mx=Math.max(mx,v)}tiles.push([mn,mx]);lo=Math.min(lo,mn);hi=Math.max(hi,mx)}return {tiles,span:hi-lo}}
 function local(tiles,x,y){let tx=Math.floor(x/B),ty=Math.floor(y/B),q=Math.ceil(R/B),lo=Infinity,hi=-Infinity;for(let j=-q;j<=q;j++)for(let i=-q;i<=q;i++){let v=tiles[((ty+j+N/B)%(N/B))*(N/B)+(tx+i+N/B)%(N/B)];lo=Math.min(lo,v[0]);hi=Math.max(hi,v[1])}return hi-lo}
 function conv(a,x,y,l,m){let s=0;for(let q of l)s+=q[2]*a[mod(y+q[1])*N+mod(x+q[0])];return s/m}
 let result=[];
 for(let f of families){let rr={family:f,queries:0,full:0,fixed:0,global:0,local:0,globalViol:0,localViol:0,fixedViol:0,localBoundFailure:0,localMax:0,globalMax:0,fixedMax:0,localBoundMax:0,localChosen:Array(rad.length).fill(0),localPrepassReads:0,localTileBounds:0};for(let [alpha,beta] of K){let k=kernel(alpha,beta);for(let rep=0;rep<10;rep++){let {a,cx,cy}=image(f),ex=extrema(a);rr.localPrepassReads+=N*N;let choose=span=>k.tail.findIndex(t=>t*span<=eps);
 let g=choose(ex.span),cache=new Map();for(let j=0;j<40;j++){let x=j===0?cx:Math.floor(rng()*N),y=j===0?cy:Math.floor(rng()*N),id=Math.floor(y/B)*N/B+Math.floor(x/B);if(!cache.has(id)){cache.set(id,local(ex.tiles,x,y));rr.localTileBounds+=49}
 let span=cache.get(id),i=choose(span),truth=conv(a,x,y,k.a,k.s),error=(h)=>Math.abs(truth-conv(a,x,y,k.lists[h],k.m[h]));let eg=error(g),el=error(i),ef=error(3),bound=k.tail[i]*span;rr.queries++;rr.full+=k.a.length;rr.fixed+=k.lists[3].length;rr.global+=k.lists[g].length;rr.local+=k.lists[i].length;rr.localChosen[i]++;rr.globalViol+=eg>eps+1e-12;rr.localViol+=el>eps+1e-12;rr.fixedViol+=ef>eps+1e-12;rr.localBoundFailure+=el>bound+1e-12;rr.localMax=Math.max(rr.localMax,el);rr.globalMax=Math.max(rr.globalMax,eg);rr.fixedMax=Math.max(rr.fixedMax,ef);rr.localBoundMax=Math.max(rr.localBoundMax,bound)}}}result.push(rr)}
 return {N,B,R,eps,radii:rad,kernels:K,results:result}
}
console.log(JSON.stringify(run(),null,2));
