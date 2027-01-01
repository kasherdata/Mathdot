// Run: node norm-witness.cjs
const buf=new DataView(new ArrayBuffer(4)); 
function bits(x){buf.setFloat32(0,x);return buf.getUint32(0)}
function f32(b){buf.setUint32(0,b>>>0);return buf.getFloat32(0)}
const u=2**-24, hi=1+2*u+u*u, lo=1-2*u-u*u;
function exactI(x) {
  let b=bits(x), e=(b>>>23)&255, m=b&0x7fffff;
  if(e===255)throw Error("nonfinite");
  return e===0?BigInt(m):BigInt(m+0x800000)<<BigInt(e-1);
}
const hiI=(1n<<298n)+(1n<<275n)+(1n<<250n),loI=(1n<<298n)-(1n<<275n)-(1n<<250n);
function exact(c,s){let a=exactI(c),b=exactI(s),r=a*a+b*b;return loI<=r&&r<=hiI;}
function gate(c,s){if(!Number.isFinite(c)||!Number.isFinite(s)||Math.abs(c)>2||Math.abs(s)>2)return false;
let a=c*c,b=s*s;let sum=a+b,z=sum-a,err=(a-(sum-z))+(b-z);
return (sum>lo||(sum===lo&&err>=0))&&(sum<hi||(sum===hi&&err<=0));}
let state=0x5a84bc9d;function rng(){state=(Math.imul(state,1664525)+1013904223)>>>0;return state;}
let out={sample:{},naive_disagree:0,two_sum_disagree:0,near_round_boundary:0,example:null};
function check(name,c,s){let e=exact(c,s),g=gate(c,s),naive=c*c+s*s>=lo&&c*c+s*s<=hi;
let v=out.sample[name]??={total:0,accepted:0};v.total++;v.accepted+=e;if(e!==g)out.two_sum_disagree++;
if(c*c+s*s===lo||c*c+s*s===hi)out.near_round_boundary++;
if(e!==naive){out.naive_disagree++;if(!out.example)out.example={c,s,cBits:bits(c),sBits:bits(s),sum:c*c+s*s,exact:e,naive};}}
for(let i=0;i<100000;i++){let angle=rng()/2**32*2*Math.PI;check("rounded_trig",Math.fround(Math.cos(angle)),Math.fround(Math.sin(angle)));}
for(let i=0;i<100000;i++){let s=Math.fround((rng()/2**32)*1.00000015),c=Math.fround(Math.sqrt(Math.max(0,(i&1?hi:lo)-s*s)));check("boundary_neighbors",f32(bits(c)+(rng()%9)-4),s);}
for(let i=0;i<100000;i++){let c=f32(rng()&0x3fffffff),s=f32(rng()&0x3fffffff);check("random_components",c,s);}
for(let n=-16;n<=16;n++)for(let e=-149;e<1;e++)check("nearly_axis_aligned",f32(0x3f800000+n),Math.fround(2**e));
console.log(JSON.stringify(out,null,2));