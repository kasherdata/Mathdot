// Independent synthetic affine handedness stress, no engine/GPU.
function run(){
 let seed=0x516a7742;
 const rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32};
 const f=Math.fround;
 const dot=(a,b)=>a.reduce((v,x,i)=>v+x*b[i],0);
 const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
 const fmul=(a,b)=>f(f(a)*f(b));
 const fc=(a,b)=>[f(fmul(a[1],b[2])-fmul(a[2],b[1])),f(fmul(a[2],b[0])-fmul(a[0],b[2])),f(fmul(a[0],b[1])-fmul(a[1],b[0]))];
 const fd=(a,b)=>f(f(fmul(a[0],b[0])+fmul(a[1],b[1]))+fmul(a[2],b[2]));
 const unit=a=>a.map(x=>x/Math.hypot(...a));
 const tr=m=>m[0].map((_,i)=>m.map(r=>r[i]));
 const mm=(a,b)=>a.map(r=>tr(b).map(c=>dot(r,c)));
 const rot=()=>{let a=unit(Array.from({length:3},()=>2*rand()-1)),b=unit(cross(a,[0,0,1])),c=cross(a,b);return [a,b,c]};
 const buf=new ArrayBuffer(4),v=new DataView(buf);
 // All finite binary32 values are integer multiples of 2^-149.
 function exactScaled(x){v.setFloat32(0,x);let z=v.getUint32(0),e=(z>>>23)&255,m=z&0x7fffff;if(e===255)throw Error("nonfinite");return (z>>>31?-1n:1n)*(e?BigInt(m|0x800000)<<BigInt(e-1):BigInt(m))}
 const out=[];
 for(const scale of [1,.01,.00001,1e-7,1e-8,1e-9]){
  let o={scale,n:1000,admit:0,referenceSignMismatch:0,sourceSignLost:0,detSignWrong:0,detZero:0,detWrongAdmitted:0};
  for(let i=0;i<1000;i++){
   const sg=i%2?1:-1;
   const A=mm(mm(rot(),[[sg,0,0],[0,.8,0],[0,0,scale]]),rot());
   const M=A.map(r=>r.map(x=>f(x/Math.max(...A.flat().map(Math.abs)))));
   const cols=tr(M),d=dot(cols[0],cross(cols[1],cols[2])),df=fd(cols[0],fc(cols[1],cols[2]));
   const m=cols.map(r=>r.map(exactScaled)),c=cross(m[1],m[2]);
   const ex=m[0].reduce((s,x,i)=>s+x*c[i],0n),sign=ex<0n?-1:ex>0n?1:0;
   o.admit+=Math.abs(d)>1e-10;
   o.referenceSignMismatch+=Math.sign(d)!==sign;
   o.sourceSignLost+=sign!==sg;
   o.detSignWrong+=Math.sign(df)!==sign;
   o.detZero+=df===0;
   o.detWrongAdmitted+=Math.abs(d)>1e-10&&Math.sign(df)!==sign;
   // Preserve the RNG cadence of the first independent stress pass,
   // which also sampled an independent random normal from these three draws.
   Array.from({length:3},()=>rand());
  }
  out.push(o)
 }
 return {seed:"0x516a7742",threshold:1e-10,groups:out};
}
console.log(JSON.stringify(run(), null, 2));
