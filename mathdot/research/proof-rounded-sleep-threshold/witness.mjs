function run(){
const f=Math.fround,b=new ArrayBuffer(4),v=new DataView(b),bits=x=>(v.setFloat32(0,x,true),v.getUint32(0,true)),from=x=>(v.setUint32(0,x,true),v.getFloat32(0,true));
let seed=0x628a031,rand=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296),MIN=from(0x00800000),MAX=from(0x7f7fffff);
function dyadic(x){if(x===0)return 0n;let z=bits(x),e=(z>>>23)&255,m=z&0x7fffff;if(e===255||z>>>31)throw Error("not positive finite");return e?BigInt(m+0x800000)<<BigInt(e-1):BigInt(m)}
function ref(s,t){if(!Number.isFinite(s)||s<0||!Number.isFinite(t)||t<=0)return f(Math.sqrt(s))<t;
let z=bits(t),m=dyadic(t)+dyadic(from(z-1)),a=dyadic(s)<<151n,bb=m*m;return a<bb||(a===bb&&(z&1)!==0)}
function build(t){if(!Number.isFinite(t)||t<MIN)return null;let z=bits(t),m=(t+from(z-1))/2,bd=m*m,p=f(bd);if(!Number.isFinite(p)||p<MIN)return null;if(p<bd||(p===bd&&(z&1)!==0))p=from(bits(p)+1);if(!Number.isFinite(p)||p<MIN)return null;return {t,cut:p}}
function decide(cache,s,t){if(!cache||cache.t!==t||!Number.isFinite(s)||s<0||(s>0&&s<MIN))return {result:f(Math.sqrt(s))<t,accept:false};return {result:s<cache.cut,accept:true}}
function ls(a){return f(f(f(a[0]*a[0])+f(a[1]*a[1]))+f(a[2]*a[2]))}
let result=[];
for(let fam of ["random-threshold-near-boundary","ordinary-threshold-near-boundary","arbitrary-squared","vector-near-threshold","extreme"]){let o={family:fam,cases:0,builds:0,admit:0,refuse:0,hybridMismatch:0,modelMismatch:0,naiveRoundedMismatch:0,naiveDoubleMismatch:0,falseSleepNaive:0,falseAwakeNaive:0,exactExamples:[]};
for(let j=0;j<2000;j++){let t=fam==="ordinary-threshold-near-boundary"||fam==="vector-near-threshold"?f(.001+rand()*4):fam==="extreme"?from(1+Math.floor(rand()*0x7f7ffffe)):from((65+Math.floor(rand()*125))*0x800000+Math.floor(rand()*0x800000));
let c=build(t);o.builds++;for(let k=0;k<17;k++){let s;
if(fam==="arbitrary-squared")s=from(Math.floor(rand()*0x7f7fffff));
else if(fam==="vector-near-threshold"){let a=[rand()-.5,rand()-.5,rand()-.5],m=Math.hypot(...a);a=a.map(x=>f(x/m*t*(1+(k-8)*2**-24)));s=ls(a)}
else{let x=bits(f(t*t));s=from(Math.max(0,Math.min(0x7f800000,x+k-8)))}
let oracle=ref(s,t),legacy=f(Math.sqrt(s))<t,g=decide(c,s,t),na=s<f(t*t),nd=s<t*t;o.cases++;o.admit+=g.accept;o.refuse+=!g.accept;o.hybridMismatch+=g.result!==oracle;o.modelMismatch+=legacy!==oracle;o.naiveRoundedMismatch+=na!==oracle;o.naiveDoubleMismatch+=nd!==oracle;o.falseSleepNaive+=na&&!oracle;o.falseAwakeNaive+=!na&&oracle;if(na!==oracle&&o.exactExamples.length<3)o.exactExamples.push({t,s,cut:c?.cut??null,legacy,oracle,naive:na,hybrid:g.result})}}result.push(o)}
let controls=[];for(let [s,t] of [[-0,1],[-1,1],[0,0],[1,-1],[NaN,1],[Infinity,1],[1,Infinity],[1,NaN],[from(1),from(1)],[0,MIN],[MAX,MAX],[0,1]]){let r=decide(build(t),s,t);controls.push({s:String(s),t:String(t),...r,oracle:ref(s,t)})}
let stale=decide(build(1),f(1.3),2);return {seed:"0x628a031",result,controls,stale}
}
console.log(JSON.stringify(run(),null,2));
