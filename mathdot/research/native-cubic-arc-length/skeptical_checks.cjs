"use strict";
const out={sqrt:(()=>{
const dv=new DataView(new ArrayBuffer(8));const mask=(1n<<52n)-1n;function bits(x){dv.setFloat64(0,x,false);return dv.getBigUint64(0,false)}function val(b){dv.setBigUint64(0,b,false);return dv.getFloat64(0,false)}
function up(x){if(x===Infinity)return x;if(x===0)return Number.MIN_VALUE;return val(bits(x)+(x>0?1n:-1n))}
function down(x){return -up(-x)}
function dy(x){const b=bits(x),e=Number((b>>52n)&2047n),f=b&mask;return e?[f+(1n<<52n),e-1023-52]:[f,-1074]}
function sqCompare(y,x){let [a,e]=dy(y),[b,f]=dy(x);a*=a;e*=2;let k=Math.min(e,f);a<<=BigInt(e-k);b<<=BigInt(f-k);return a<b?-1:a>b?1:0}
function frexp(x){let [m,e]=dy(x),l=m.toString(2).length;return [Number(m)/2**l,e+l]}
function bound(x,lower){if(x===0)return[0,0];let[a,e]=frexp(x);if(e%2){a*=2;e--}let y=Math.sqrt(a);for(let i=0;i<16;i++){const s=y*y;if(lower?up(s)<=a:down(s)>=a){let out=y*2**(e/2);if(out*2**(-e/2)!==y)throw Error("scale");return[out,i]}y=lower?down(y):up(y)}return null}
let seed=8717612n;function r(){seed=(seed*6364136223846793005n+1442695040888963407n)&((1n<<64n)-1n);return seed}
let n=0,caps=0,steps=0,maxWidth=0,worst=null;function test(x){if(!Number.isFinite(x)||x<=0)return;let a=bound(x,true),b=bound(x,false);n++;if(!a||!b){caps++;return}if(sqCompare(a[0],x)>0||sqCompare(b[0],x)<0)throw Error("bad "+x);steps=Math.max(steps,a[1],b[1]);let w=Number(bits(b[0])-bits(a[0]));if(w>maxWidth){maxWidth=w;worst={x,lo:a[0],hi:b[0]}}}
for(let e=0;e<2047;e++)for(let f of [0n,1n,2n,3n,7n,mask>>1n,(mask>>1n)+1n,mask-2n,mask-1n,mask])test(val((BigInt(e)<<52n)|f));
for(let i=0;i<100000;i++)test(val(r()&((1n<<63n)-1n)));
return{n,caps,maxVerifierSteps:steps,maxWidthUlp:maxWidth,worst};
})(),normalization:(()=>{
const dv=new DataView(new ArrayBuffer(8));const mask=(1n<<52n)-1n;
function bits(x){dv.setFloat64(0,x,false);return dv.getBigUint64(0,false)}function val(b){dv.setBigUint64(0,b,false);return dv.getFloat64(0,false)}
function up(x){if(x===Infinity)return x;if(x===0)return Number.MIN_VALUE;return val(bits(x)+(x>0?1n:-1n))}function down(x){return -up(-x)}
function dy(x){const b=bits(x),e=Number((b>>52n)&2047n),f=b&mask,s=b>>63n?-1n:1n;return e?[s*(f+(1n<<52n)),e-1023-52]:[s*f,-1074]}
function addD(a,b){let k=Math.min(a[1],b[1]);return[(a[0]<<BigInt(a[1]-k))+(b[0]<<BigInt(b[1]-k)),k]}
function cmpD(a,b){let d=addD(a,[-b[0],b[1]])[0];return d<0n?-1:d>0n?1:0}
function exact(x){return[x,x]}function zero(a){return a[0]===0&&a[1]===0}function finite(a){return a.every(Number.isFinite)&&a[0]<=a[1]}
function hull(a,b){let r=[down(a),up(b)];if(!finite(r))throw Error("overflow");return r}
function add(a,b){if(zero(a))return b;if(zero(b))return a;return hull(a[0]+b[0],a[1]+b[1])}
function sub(a,b){if(a[0]===a[1]&&b[0]===b[1]&&a[0]===b[0])return[0,0];return add(a,[-b[1],-b[0]])}
function mul(a,b){if(zero(a)||zero(b))return[0,0];let t=[a[0]*b[0],a[0]*b[1],a[1]*b[0],a[1]*b[1]];return hull(Math.min(...t),Math.max(...t))}
function ilogb(m){let [a,e]=dy(m);return a.toString(2).length-1+e}
function localize(p){for(const pre of [0,2])try{
 let a=p.map(x=>pre?mul(exact(x),exact(.25)):exact(x));
 let q=a.map((x,i)=>i<3?[0,0]:sub(x,a[i%3]));let m=Math.max(...q.flat().map(Math.abs));if(!(m>0))continue;
 let e=Math.max(-1022,Math.min(1023,ilogb(m))),f=2**(-e);q=q.map(x=>mul(x,exact(f)));return {q,e:e+pre,pre};
}catch(_){}return null}
let seed=120971n;function rnd(){seed=(seed*6364136223846793005n+1442695040888963407n)&((1n<<64n)-1n);return seed}
let tests=0,passed=0,refused=0,pre=0,comps=0,maxexp=-9999,minexp=9999;
function check(p){tests++;let out=localize(p);if(!out){refused++;return}passed++;pre+=out.pre===2;minexp=Math.min(minexp,out.e);maxexp=Math.max(maxexp,out.e);for(let i=0;i<12;i++){
 let a=dy(p[i]),b=dy(p[i%3]),d=addD(a,[-b[0],b[1]]);d[1]-=out.e;let [lo,hi]=out.q[i];if(cmpD(dy(lo),d)>0||cmpD(dy(hi),d)<0)throw Error("bad localization");comps++;
}}
const special=[0,-0,Number.MIN_VALUE,-Number.MIN_VALUE,2**-1022,-(2**-1022),1,-1,Number.MAX_VALUE,-Number.MAX_VALUE];
for(let a of special)for(let b of special)check([a,0,0,b,0,0,a,Number.MIN_VALUE,0,b,0,-Number.MIN_VALUE]);
for(let k=0;k<50000;k++){let p=[];for(let i=0;i<12;i++){let x;do{x=val(rnd())}while(!Number.isFinite(x));p.push(x)}check(p)}
return{tests,passed,refused,quarterFallback:pre,componentComparisons:comps,minexp,maxexp};
})()};
console.log(JSON.stringify(out,null,2));
