function run(seed){
 let rnd=()=>((seed=Math.imul(seed,1664525)+1013904223|0)>>>0)/4294967296;
 let f=Math.fround, mul=(a,b)=>f(a*b),add=(a,b)=>f(a+b),sub=(a,b)=>f(a-b),v32=v=>v.map(f);
 const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
 const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
 const legacy=(a,b)=>{let c=[sub(mul(a[1],b[2]),mul(a[2],b[1])),sub(mul(a[2],b[0]),mul(a[0],b[2])),sub(mul(a[0],b[1]),mul(a[1],b[0]))];let l=f(Math.sqrt(add(add(mul(c[0],c[0]),mul(c[1],c[1])),mul(c[2],c[2]))));let d=add(add(mul(a[0],b[0]),mul(a[1],b[1])),mul(a[2],b[2]));return f(Math.atan2(l,d))};
 const wide=(a,b)=>{let c=cross(a,b);return f(Math.atan2(Math.sqrt(dot(c,c)),dot(a,b)))};
 const scaled=(a,b)=>{let scale=v=>{let m=Math.max(...v.map(Math.abs));if(!m)return v;let s=2**(-Math.floor(Math.log2(m)));return v32(v.map(x=>x*s))};return legacy(scale(a),scale(b))};
 const strong64=(a,b)=>f(Math.atan2(Math.hypot(...cross(a,b)),dot(a,b)));
 const halfangle=(a,b)=>{let x=Math.hypot(...a),y=Math.hypot(...b);let p=a.map((v,i)=>v/x-b[i]/y),q=a.map((v,i)=>v/x+b[i]/y);return f(2*Math.atan2(Math.hypot(...p),Math.hypot(...q)))};
 // Decode exact stored float as integer multiple of 2^-149, exact polynomial products.
 let buf=new DataView(new ArrayBuffer(4));
 const integer=x=>{buf.setFloat32(0,x);let u=buf.getUint32(0),s=u>>>31?-1n:1n,e=(u>>>23)&255,m=u&0x7fffff;return s*(e?BigInt(m|0x800000)<<BigInt(e-1):BigInt(m))};
 function ref(a,b){a=a.map(integer);b=b.map(integer);let c=cross(a,b),d=dot(a,b),q=dot(c,c); // exact bigints; lengths fit binary64 (q max ~2^1112, potential conversion overflow)
 let max=[...c,d].reduce((m,v)=>{v=v<0n?-v:v;return v>m?v:m},0n);if(!max)return NaN;
 let sh=Math.max(0,max.toString(2).length-500); // exact common scaling before conversion, enough relative bits for f32 angle; tiny terms potentially lost only <2^-500 relative, below f32 resolution
 let conv=z=>{let sign=z<0n?-1:1;z=z<0n?-z:z;return sign*Number(z>>BigInt(sh))};
 return f(Math.atan2(Math.hypot(...c.map(conv)),conv(d)))
 }
 let rows=[],stats={};let rand=(a,b)=>a+rnd()*(b-a),iv=(a,b)=>Math.floor(rand(a,b+1)),dir=()=>[rand(-1,1),rand(-1,1),rand(-1,1)];
 for(let fam of ["ordinary","huge","tiny","mixed","near-parallel","near-antiparallel","wide-coordinate","subnormal","axis"]){for(let j=0;j<800;j++){
 let a=dir(),b=dir(),sa=1,sb=1;
 if(fam==="ordinary"){sa=2**iv(-8,8);sb=2**iv(-8,8)}
 if(fam==="huge"){sa=2**iv(65,126);sb=2**iv(65,126)}
 if(fam==="tiny"){sa=2**iv(-126,-75);sb=2**iv(-126,-75)}
 if(fam==="mixed"){sa=2**iv(-148,126);sb=2**iv(-148,126)}
 if(fam==="near-parallel"||fam==="near-antiparallel"){b=a.map(x=>(fam==="near-parallel"?x:-x)+2**iv(-35,-12)*rand(-1,1));sa=2**iv(-140,125);sb=2**iv(-140,125)}
 if(fam==="wide-coordinate"){a=a.map(x=>x*2**iv(-148,126));b=b.map(x=>x*2**iv(-148,126))}
 if(fam==="subnormal"){sa=2**iv(-149,-127);sb=2**iv(-149,-127)}
 if(fam==="axis"){a=[1,0,0];b=[1,2**iv(-149,-1),0];sa=2**iv(-30,30);sb=1}
 a=v32(a.map(x=>x*sa));b=v32(b.map(x=>x*sb));if(!a.some(Boolean)||!b.some(Boolean))continue;rows.push({fam,a,b})}}
 let methods={legacy,wide,scaled,strong64,halfangle};
 for(let {fam,a,b} of rows){let r=ref(a,b),s=stats[fam]??={n:0};s.n++;for(let [name,fn] of Object.entries(methods)){let z=fn(a,b),m=s[name]??={invalid:0,wrong:0,maxAbs:0,nonbit:0};if(!Number.isFinite(z)){m.invalid++;continue}let e=Math.abs(z-r);m.maxAbs=Math.max(m.maxAbs,e);if(e>2e-6)m.wrong++;if(z!==r)m.nonbit++}}
 return {n:rows.length,stats}
}
console.log(JSON.stringify([run(88291),run(53303)],null,2))