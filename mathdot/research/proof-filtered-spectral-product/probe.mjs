"use strict";
// Finite integer Laurent polynomials on a 2D periodic texture. No DFT aliasing.
let seed=typeof process!=="undefined"&&process.argv[2]==="heldout"?0x2fd453a9:0x6e4d3279;const initialSeed=seed;const rnd=n=>Math.floor(((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296)*n);
const key=(x,y)=>x+","+y,bit=r=>1<<(r&31),rot=(m,r)=>(r&31)?((m<<(r&31))|(m>>>(32-(r&31)))):m;
const pop=m=>{let n=0;for(;m;m&=m-1)n++;return n};
const proj=[(x,y)=>x,(x,y)=>y,(x,y)=>x+y,(x,y)=>x-y];
const maskOf=(f,d)=>f.reduce((m,t)=>m|bit(proj[d](t.x,t.y)),0);
function circ(a,b){let out=0,w=0;for(let i=0;i<32;i++)if((a>>>i)&1){out|=rot(b,i);w++}return [out,w]}
function add(map,x,y,c){let k=key(x,y),a=map.get(k);let v=(a?a.c:0n)+c;if(v)map.set(k,{x,y,c:v});else map.delete(k)}
function make(kind,i){let m=new Map;add(m,0,0,BigInt(1+rnd(3)));let pairs=5+rnd(3);
while(m.size<2*pairs+1){let x,y;
if(kind==="dense_small"){x=rnd(9)-4;y=rnd(9)-4}
else if(kind==="comb_axis"&&i>=2){x=(rnd(9)-4)*16;y=rnd(65)-32}
else if(kind==="comb_diagonal"&&i>=2){x=rnd(49)-24;y=(rnd(9)-4)*16-x}
else if(kind==="cluster_cancel"){x=(rnd(2)?1:-1)*(48+rnd(7));y=rnd(9)-4}
else if(kind==="strong_cancellation"){x=rnd(15)-7;y=rnd(15)-7}
else{x=rnd(81)-40;y=rnd(81)-40}
if(!x&&!y||m.has(key(x,y))||m.has(key(-x,-y)))continue;
let c=BigInt((rnd(2)?1:-1)*(1+rnd(3)));add(m,x,y,c);add(m,-x,-y,c)}
return [...m.values()]}
const inside=(x,y,T)=>x>=T[0]&&x<=T[1]&&y>=T[2]&&y<=T[3];
function bounds(f){let xs=f.map(t=>t.x),ys=f.map(t=>t.y);return [Math.min(...xs),Math.max(...xs),Math.min(...ys),Math.max(...ys)]}
function intervalMask(lo,hi){if(hi-lo>=31)return -1;let m=0;for(let i=lo;i<=hi;i++)m|=bit(i);return m}
const pBounds=(r,d)=>d===0?[r[0],r[1]]:d===1?[r[2],r[3]]:d===2?[r[0]+r[2],r[1]+r[3]]:[r[0]-r[3],r[1]-r[2]];
function prep(factors,T){let n=factors.length,suffix=Array(n),masks=Array(n),s=[0,0,0,0],M=[1,1,1,1],build=0,checks=0,terms=0;const tm=proj.map((_,d)=>intervalMask(...pBounds(T,d)));const PRE=[];let prefix=[0,0,0,0];for(const f of factors){let b=bounds(f);prefix=prefix.map((v,k)=>v+b[k]);PRE.push(prefix.slice())}const disabled=tm.every(v=>v===-1); 
for(let i=n-1;i>=0;i--){suffix[i]=s.slice();let opts=[];
if(!disabled&&i<n-1)for(let d=0;d<4;d++){if(tm[d]===-1)continue;// Accept residue r if r + some suffix residue lies in target mask.
 let z=0;for(let j=0;j<32;j++)if((M[d]>>>j)&1){z|=rot(tm[d],-j);build++}
 let p=pop(z),r=[Math.max(PRE[i][0],T[0]-s[1]),Math.min(PRE[i][1],T[1]-s[0]),Math.max(PRE[i][2],T[2]-s[3]),Math.min(PRE[i][3],T[3]-s[2])];if(r[0]>r[1]||r[2]>r[3])continue;let v=intervalMask(...pBounds(r,d)),allow=pop(z&v),possible=pop(v);if(p<=24&&allow*4<=possible*3)opts.push({d,m:z,p,ratio:allow/possible})
}
masks[i]=opts.sort((a,b)=>a.ratio-b.ratio||a.d-b.d).slice(0,2);let b=bounds(factors[i]);s=s.map((v,k)=>v+b[k]);
if(!disabled)for(let d=0;d<4;d++){if(tm[d]===-1)continue;let [out,w]=circ(maskOf(factors[i],d),M[d]);M[d]=out;build+=w;terms+=factors[i].length}
}
return {suffix,masks,build,terms}}
function fold(factors,T,mode,p){let active=[{x:0,y:0,c:1n}],pairs=0,muls=0,checks=0,peak=0,skips=0;for(let i=0;i<factors.length;i++){let map=new Map,box=p.suffix[i];for(let a of active)for(let b of factors[i]){pairs++;let x=a.x+b.x,y=a.y+b.y;
if(mode!=="full"&&(x+box[1]<T[0]||x+box[0]>T[1]||y+box[3]<T[2]||y+box[2]>T[3]))continue;
if(mode==="residue"){let ok=true;for(let e of p.masks[i]){checks++;if(!(e.m&bit(proj[e.d](x,y)))){ok=false;skips++;break}}if(!ok)continue}
muls++;add(map,x,y,a.c*b.c)}
active=[...map.values()];peak=Math.max(peak,active.length)}
let out=active.filter(t=>inside(t.x,t.y,T)).sort((a,b)=>a.x-b.x||a.y-b.y).map(t=>[t.x,t.y,String(t.c)]);return {out,pairs,muls,checks,peak,skips}}
function meet(f,T,mode="full"){let build=0,terms=0,filterChecks=0,premuls=0;function product(a,b,c,d){let m=new Map;let [C,D]=[bounds(c),bounds(d)],s=C.map((v,k)=>v+D[k]);let filters=[];if(mode==="residue"){let A=bounds(a),B=bounds(b),r=[Math.max(A[0]+B[0],T[0]-s[1]),Math.min(A[1]+B[1],T[1]-s[0]),Math.max(A[2]+B[2],T[2]-s[3]),Math.min(A[3]+B[3],T[3]-s[2])];if(r[0]<=r[1]&&r[2]<=r[3])for(let k=0;k<4;k++){let tm=intervalMask(...pBounds(T,k));if(tm===-1)continue;let [M,w]=circ(maskOf(c,k),maskOf(d,k));build+=w;terms+=c.length+d.length;if(M===-1)continue;let z=0;for(let j=0;j<32;j++)if((M>>>j)&1){z|=rot(tm,-j);build++}let v=intervalMask(...pBounds(r,k)),allow=pop(z&v),possible=pop(v),p=pop(z);if(p<=24&&allow*4<=possible*3)filters.push({d:k,m:z,ratio:allow/possible})}filters=filters.sort((a,b)=>a.ratio-b.ratio||a.d-b.d).slice(0,2)}
for(let x of a)for(let y of b){let X=x.x+y.x,Y=x.y+y.y;if(mode!=="full"&&(X+s[1]<T[0]||X+s[0]>T[1]||Y+s[3]<T[2]||Y+s[2]>T[3]))continue;let ok=true;for(let e of filters){filterChecks++;if(!(e.m&bit(proj[e.d](X,Y)))){ok=false;break}}if(!ok)continue;premuls++;add(m,X,Y,x.c*y.c)}return m}
let A=product(f[0],f[1],f[2],f[3]),B=product(f[2],f[3],f[0],f[1]);let prepPairs=f[0].length*f[1].length+f[2].length*f[3].length;if(A.size>B.size)[A,B]=[B,A];let area=(T[1]-T[0]+1)*(T[3]-T[2]+1),checks=0,muls=premuls,out=new Map;if(area<=B.size){for(let x=T[0];x<=T[1];x++)for(let y=T[2];y<=T[3];y++)for(let a of A.values()){checks++;let b=B.get(key(x-a.x,y-a.y));if(b){muls++;add(out,x,y,a.c*b.c)}}}else for(let a of A.values())for(let b of B.values()){checks++;let x=a.x+b.x,y=a.y+b.y;if(inside(x,y,T)){muls++;add(out,x,y,a.c*b.c)}}return {out:[...out.values()].sort((a,b)=>a.x-b.x||a.y-b.y).map(t=>[t.x,t.y,String(t.c)]),pairs:prepPairs+checks,muls,peak:A.size+B.size,build,terms,filterChecks}}
let stats=[],bad=0;
for(let family of ["uniform","comb_axis","comb_diagonal","dense_small","cluster_cancel","strong_cancellation","wide_target"]){let st={family,trials:24,masksActiveStages:0,full:{pairs:0,muls:0,peak:0},axis:{pairs:0,muls:0,peak:0},residue:{pairs:0,muls:0,peak:0,checks:0,skips:0},meet:{pairs:0,muls:0,peak:0},meetAxis:{pairs:0,muls:0,peak:0},meetResidue:{pairs:0,muls:0,peak:0,build:0,terms:0,filterChecks:0},build:0,prepTerms:0,nonzeroOutputs:0,mismatches:0};
for(let j=0;j<24;j++){let T=family==="wide_target"?[-32,32,-32,32]:j%3===0?[-1,1,-1,1]:[-3,3,-3,3];
let f=Array.from({length:4},(_,i)=>make(family,i)),p=prep(f,T);st.build+=p.build;st.prepTerms+=p.terms;st.masksActiveStages+=p.masks.filter(m=>m.length).length;
let a=fold(f,T,"full",p),b=fold(f,T,"axis",p),c=fold(f,T,"residue",p),d=meet(f,T),e=meet(f,T,"axis"),g=meet(f,T,"residue"),A=JSON.stringify(a.out);
if(A!==JSON.stringify(b.out)||A!==JSON.stringify(c.out)||A!==JSON.stringify(d.out)||A!==JSON.stringify(e.out)||A!==JSON.stringify(g.out)){bad++;st.mismatches++}
st.nonzeroOutputs+=a.out.length;for(let [k,r] of [["full",a],["axis",b],["residue",c],["meet",d],["meetAxis",e],["meetResidue",g]]){st[k].pairs+=r.pairs;st[k].muls+=r.muls;st[k].peak=Math.max(st[k].peak,r.peak);if(k==="residue"){st[k].checks+=r.checks;st[k].skips+=r.skips}if(k==="meetResidue"){st[k].build+=r.build;st[k].terms+=r.terms;st[k].filterChecks+=r.filterChecks}}
}
stats.push(st)}
// A real pair of high-frequency factors produces nonzero DC: premature target cropping loses it.
const f=[[{x:50,y:0,c:1n},{x:-50,y:0,c:1n}],[{x:50,y:0,c:1n},{x:-50,y:0,c:1n}]],T=[0,0,0,0],p=prep(f,T),exact=fold(f,T,"full",p),safe=fold(f,T,"residue",p);
const premature=fold(f.map(a=>a.filter(t=>inside(t.x,t.y,T))),T,"full",p);
const negative={full:exact.out,safe:safe.out,premature:premature.out};
if(bad||JSON.stringify(exact.out)!==JSON.stringify(safe.out)||premature.out.length)throw Error("exact filter failed");
let independentCases=0,independentBad=0;for(let trial=0;trial<20;trial++){let f=Array.from({length:4},(_,i)=>make(trial%2?"comb_axis":"comb_diagonal",i)),T=[-2,2,-2,2];let exact=meet(f,T,"residue"),M=new Map(exact.out.map(t=>[key(t[0],t[1]),BigInt(t[2])]));for(let j=0;j<8;j++){let x=rnd(5)-2,y=rnd(5)-2,val=0n;for(let a of f[0])for(let b of f[1])for(let c of f[2])for(let d of f[3])if(a.x+b.x+c.x+d.x===x&&a.y+b.y+c.y+d.y===y)val+=a.c*b.c*c.c*d.c;if(val!==(M.get(key(x,y))||0n))independentBad++;independentCases++}}
if(independentBad)throw Error("independent coefficient mismatch");
console.log(JSON.stringify({initialSeed,stats,bad,negative,independentCases,independentBad},null,2));
