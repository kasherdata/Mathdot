
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0), sub=(a,b)=>a.map((x,i)=>x-b[i]), add=(a,b)=>a.map((x,i)=>x+b[i]), mul=(a,k)=>a.map(x=>x*k), len=a=>Math.hypot(...a), norm=a=>mul(a,1/len(a)), max=Math.max,min=Math.min;
let seed=835712;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
const rnd=(a,b)=>a+(b-a)*rand();
function half(x){if(!Number.isFinite(x)||x===0)return x;let s=Math.sign(x),a=Math.abs(x);if(a>=65520)return s*Infinity;let expo=Math.floor(Math.log2(a)),step=Math.pow(2,Math.max(-24,expo-10)),y=a/step,k=Math.floor(y),f=y-k;return s*step*(f>.5||(f===.5&&k%2)?k+1:k)}
const dh=(a,b)=>half(half(half(a[0]*b[0])+half(a[1]*b[1]))+half(a[2]*b[2]));const df=(a,b)=>half(dot(a,b));
function nl(n,l,A,mode){return min(half(A+(mode==="staged"?dh(n,l):df(n,l))),1)}
function shadowEligible(d,range){let nd=d/range;let att=half(max(1-nd**4,0)**2/max(.0001,d)**2);return att>6.103515625e-5}
function run(kind,sizeMode,mode,tiles=128){let res={kind,sizeMode,mode,pairs:0,eligibleShadow:0,skip:0,rangeIgnored:0,waves:0,waveAll:0,activeLanesInWaves:0,waveStraddling:0,baselineTaps:0,skipTaps:0,zeroBad:0,highpUnsafe:0,highpMissed:0,near:0,normZero:0};for(let t=0;t<tiles;t++){
let center=[rnd(-2,2),rnd(-2,2),rnd(-2,2)];let n0=kind==="floor"?[0,1,0]:norm([rnd(-1,1),rnd(-1,1),rnd(-1,1)]);
let Ls=[];for(let k=0;k<12;k++){let v=kind==="floor"?[rnd(-8,8),rnd(.5,8),rnd(-8,8)]:[rnd(-8,8),rnd(-8,8),rnd(-8,8)];Ls.push({p:add(center,v),range:rnd(3,11),size:sizeMode===0?0:rnd(.05,1.6),samples:[4,8,16,32][(k+t)%4]})}
let pixels=[];for(let i=0;i<64;i++){let n=kind==="noisy"?norm([rnd(-1,1),rnd(-1,1),rnd(-1,1)]):norm(add(n0,[rnd(-.075,.075),rnd(-.075,.075),rnd(-.075,.075)]));pixels.push({p:add(center,[(i%8-3.5)*.07,kind==="floor"?0:rnd(-.02,.02),(Math.floor(i/8)-3.5)*.07]),n:n.map(half)})}
for(let L of Ls)for(let w=0;w<2;w++){let hit=0,skip=0;for(let j=0;j<32;j++){let P=pixels[w*32+j],rel=sub(L.p,P.p),d=len(rel),l=norm(rel).map(half),A=half(max(0,half(1-half(1/Math.sqrt(half(1+half(half(L.size/max(.001,d))**2)))))));res.pairs++;
if(!shadowEligible(d,L.range)){res.rangeIgnored++;continue;}res.eligibleShadow++;hit++;res.baselineTaps+=L.samples;
let ndl=nl(P.n,l,A,mode),z=ndl<=0;let hp=A+dot(P.n,l)<=0;if(hp&&!z)res.highpUnsafe++;if(!hp&&z)res.highpMissed++;if(Math.abs(ndl)<.002)res.near++;
if(z){res.skip++;skip++;res.skipTaps+=L.samples;
let df0=max(ndl,0)/Math.PI,sp0=max(ndl,0)*.25*max(.01,Math.abs(1+dot(P.n,l)));if(df0!==0||sp0!==0)res.zeroBad++}
}if(hit){res.waves++;res.activeLanesInWaves+=hit;if(skip===hit)res.waveAll++;else if(skip>0)res.waveStraddling++}}
}return res}

let count=0,stageVsOnce=0,fullUnsafe=0,fullMissed=0,near=0,wrapCheck=0;
for(let i=0;i<100000;i++){let n=norm([rnd(-1,1),rnd(-1,1),rnd(-1,1)]),r=norm([rnd(-1,1),rnd(-1,1),rnd(-1,1)]),t=norm(sub(r,mul(n,dot(r,n))));let A=half(rnd(0,.12));let dot0=-A+rnd(-.0005,.0005);let l=norm(add(mul(t,Math.sqrt(1-dot0**2)),mul(n,dot0)));n=n.map(half);l=l.map(half);
let a=nl(n,l,A,"staged"),b=nl(n,l,A,"once"),hp=A+dot(n,l);count++;if((a<=0)!==(b<=0))stageVsOnce++;if(hp<=0&&a>0)fullUnsafe++;if(hp>0&&a<=0)fullMissed++;if(Math.abs(a)<.0005)near++;
let rough=half(rnd(0,1));let diffuseWrap=max(0,half(a+rough))/half(half(1+rough)**2)/Math.PI;if(a<=-rough&&diffuseWrap!==0)wrapCheck++;
}console.log(JSON.stringify({count,stageVsOnce,fullUnsafe,fullMissed,near,wrapCheck},null,2));