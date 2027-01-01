import fs from "node:fs";
// node witness.mjs: analytic color transforms, ideal normalized sampler and precision model.
const sat=x=>Math.max(0,Math.min(1,x));
const mix=(a,b,t)=>a+(b-a)*t;
const add=(a,b)=>a.map((v,i)=>v+b[i]);
const mul=(a,w)=>a.map(v=>v*w);
const diff=(a,b)=>a.map((v,i)=>v-b[i]);
const maxabs=v=>Math.max(...v.map(Math.abs));
const norm2=v=>v.reduce((a,b)=>a+b*b,0);
const lerp=(a,b,t)=>a.map((v,i)=>mix(v,b[i],t));
const eqmax=(a,b)=>maxabs(diff(a,b));
const formats=["float32","half","unorm8","srgb8"];
const srgb_enc=x=>x<=0.0031308?12.92*x:1.055*Math.pow(x,1/2.4)-.055;
const srgb_dec=x=>x<=.04045?x/12.92:Math.pow((x+.055)/1.055,2.4);
function roundeven(x){const a=Math.floor(x),f=x-a;return f<.5?a:f>.5?a+1:(a%2===0?a:a+1)}
function encode(x,fmt){
 if(fmt==="float32")return Math.fround(x);
 if(fmt==="half"){if(x===0)return 0;const s=Math.max(2**-24,2**(Math.floor(Math.log2(x))-10));return roundeven(x/s)*s;}
 if(fmt==="unorm8")return roundeven(sat(x)*255)/255;
 return srgb_dec(roundeven(sat(srgb_enc(x))*255)/255);
}
const transforms={
 identity:c=>c,
 separable:c=>[c[0]**1.7,c[1]**2,c[2]**.8],
 product:([r,g,b])=>[r*g,g*b,b*r],
 order_max:([r,g,b])=>{const m=Math.max(r,g,b);return [r+.37*(m-r),g+.22*(m-g),b+.46*(m-b)]},
 order_min:([r,g,b])=>{const m=Math.min(r,g,b);return [r-.27*(r-m),g-.42*(g-m),b-.18*(b-m)]},
 neutral_bias:([r,g,b])=>[sat(r+.5*(r-g)**2*(1-r)),g,sat(b-.4*(g-b)**2*b)],
 luma_curve:([r,g,b])=>{const L=.2126*r+.7152*g+.0722*b,y=L**1.7;return [y,y,y]},
 chroma_knee:([r,g,b])=>{const m=Math.max(r,g,b),n=Math.min(r,g,b),L=(r+g+b)/3,k=1/(1+2.3*(m-n));return [L+k*(r-L),L+k*(g-L),L+k*(b-L)]},
 filmic:([r,g,b])=>{const L=.21*r+.72*g+.07*b;const t=x=>x/(.42+.58*x);return [sat(.95*t(.86*r+.14*L)+.04*(1-L)),sat(.96*t(.9*g+.1*L)),sat(.91*t(.89*b+.11*L)+.025*L)]},
 clamp_cross:([r,g,b])=>[sat(1.7*r-.45*g-.2*b),sat(1.4*g+.1*r-.2*b),sat(1.5*b-.42*r+.12*g)]
};
function makeLUT(dims,fn,fmt="float32",convention="center"){
 const [nx,ny,nz]=dims, data=new Float64Array(nx*ny*nz*3);
 for(let z=0;z<nz;z++)for(let y=0;y<ny;y++)for(let x=0;x<nx;x++){
  const p=[x,y,z].map((i,k)=>convention==="center"?(i+.5)/dims[k]:(dims[k]===1?.5:i/(dims[k]-1)));
  const c=fn(p);const j=3*(x+nx*(y+ny*z));for(let k=0;k<3;k++)data[j+k]=encode(c[k],fmt);
 }
 return {dims,data};
}
function val(L,q){const [nx,ny]=L.dims,j=3*(q[0]+nx*(q[1]+ny*q[2]));return [L.data[j],L.data[j+1],L.data[j+2]]}
function grid(L,c,quant=0,coord32=false,phase="nearest"){
 const g=c.map((v,i)=>Math.max(0,Math.min(L.dims[i]-1,(coord32?Math.fround(v):v)*L.dims[i]-.5)));
 const k=g.map(Math.floor),h=k.map((v,i)=>Math.min(v+1,L.dims[i]-1));
 const f=g.map((v,i)=>v-k[i]).map(v=>quant?(phase==="floor"?Math.floor(v*quant):Math.round(v*quant))/quant:v);
 return {k,h,f};
}
function sample(L,c,quant=0,coord32=false,phase="nearest"){
 const {k,h,f}=grid(L,c,quant,coord32,phase),v=(x,y,z)=>val(L,[x?h[0]:k[0],y?h[1]:k[1],z?h[2]:k[2]]);
 const a=lerp(lerp(v(0,0,0),v(1,0,0),f[0]),lerp(v(0,1,0),v(1,1,0),f[0]),f[1]);
 const b=lerp(lerp(v(0,0,1),v(1,0,1),f[0]),lerp(v(0,1,1),v(1,1,1),f[0]),f[1]);
 return lerp(a,b,f[2]);
}
function simplex(L,c){
 const {k,h,f}=grid(L,c),ord=[0,1,2].sort((a,b)=>f[b]-f[a]||a-b),p=[k.slice()];
 for(const i of ord){const q=p[p.length-1].slice();q[i]=h[i];p.push(q)}
 const t=ord.map(i=>f[i]),w=[1-t[0],t[0]-t[1],t[1]-t[2],t[2]];
 return {p,w,k,h,f,ord};
}
function tetra(L,c){const {p,w}=simplex(L,c);return p.reduce((a,q,i)=>add(a,mul(val(L,q),w[i])),[0,0,0])}
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
const perms=[[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]];
function independentTetra(L,c){ // locate among all six simplices via Cramer's-rule barycentrics, no fractional sorting.
 const {k,h,f}=grid(L,c);
 for(const perm of perms){const x=[[0,0,0]];for(const i of perm){const q=x[x.length-1].slice();q[i]=1;x.push(q)}
  const a=x[1],b=x[2],d=x[3],den=dot(a,cross(b,d));
  const u=dot(f,cross(b,d))/den,v=dot(a,cross(f,d))/den,w=dot(a,cross(b,f))/den;
  const W=[1-u-v-w,u,v,w];if(W.some(t=>t< -1e-12))continue;
  return x.reduce((s,row,i)=>add(s,mul(val(L,row.map((v,k0)=>v?h[k0]:k[k0])),W[i])),[0,0,0])
 } throw Error("no simplex")
}
function paired(L,c,quant=0,coord32=false,phase="nearest"){
 const {p,w}=simplex(L,c);let out=[0,0,0],bound=[0,0,0],reads=0;
 for(let i=0;i<4;i+=2){const mass=w[i]+w[i+1];if(mass===0)continue;reads++;
  const t=w[i+1]/mass;const cp=p[i].map((v,j)=>(mix(v,p[i+1][j],t)+.5)/L.dims[j]);
  const q=sample(L,cp,quant,coord32,phase);
  out=add(out,mul(q,mass));
  if(quant){const dd=diff(val(L,p[i+1]),val(L,p[i])).map(Math.abs);
   // Proof only for round-nearest subtexel model with exact other center phases after f32 coordinate rounding.
   const delta=.5/quant+(coord32?Math.max(...L.dims)*2**-24:0)+2e-15;
   bound=add(bound,mul(dd,mass*delta));}
 }
 return {out,bound,reads};
}
function pairPhaseOnly(L,c,Q){ // independent ideal pair vs rounded active-axis phase; verify per-channel bound exactly in model.
 const {p,w}=simplex(L,c);let out=[0,0,0],bound=[0,0,0];
 for(let i=0;i<4;i+=2){const a=w[i]+w[i+1];if(a===0)continue;
  const t=w[i+1]/a,r=Math.round(t*Q)/Q,v=val(L,p[i]),u=val(L,p[i+1]);
  out=add(out,mul(lerp(v,u,r),a));bound=add(bound,mul(diff(u,v).map(Math.abs),a*.5/Q));}
 return {out,bound};
}
function float32pair(L,c,Q=256,phase="nearest"){ // emulate shader arithmetic separately, not Vulkan guarantee
 const F=Math.fround,{dims}=L;
 const g=c.map((v,i)=>Math.max(0,Math.min(dims[i]-1,F(F(F(v)*dims[i])-.5))));
 const k=g.map(Math.floor),h=k.map((v,i)=>Math.min(v+1,dims[i]-1)),f=g.map((v,i)=>F(v-k[i]));
 const ord=[0,1,2].sort((a,b)=>f[b]-f[a]||a-b),p=[k.slice()];
 for(const i of ord){const q=p[p.length-1].slice();q[i]=h[i];p.push(q)}
 const t=ord.map(i=>f[i]),w=[F(1-t[0]),F(t[0]-t[1]),F(t[1]-t[2]),t[2]];
 let out=[0,0,0];
 for(let i=0;i<4;i+=2){const a=F(w[i]+w[i+1]);if(a===0)continue;
  const u=F(w[i+1]/a);const cp=p[i].map((v,j)=>F(F(F(v+F((p[i+1][j]-v)*u))+.5)/dims[j]));
  const q=sample(L,cp,Q,true,phase);out=out.map((v,j)=>F(v+F(a*F(q[j]))));
 }
 return out;
}

function halfDecode(u){const s=u>>15?-1:1,e=(u>>10)&31,m=u&1023;return e===0?s*m*2**-24:e===31?(m?NaN:s*Infinity):s*(1+m/1024)*2**(e-15)}
function decodeTexture(rec){
 const b=Buffer.from(rec.texture_bytes,"base64"),n=rec.dims.reduce((a,v)=>a*v,1),step=rec.format==="float32"?4:rec.format==="half"?2:1;
 if(b.length!==n*4*step)throw Error("texture byte-size");
 const data=new Float64Array(n*3);
 for(let i=0;i<n;i++)for(let k=0;k<3;k++){
   const off=(i*4+k)*step;let v=step===4?b.readFloatLE(off):step===2?halfDecode(b.readUInt16LE(off)):b[off]/255;
   if(rec.format==="srgb8")v=srgb_dec(v);
   if(!Number.isFinite(v))throw Error("nonfinite stored value");
   data[i*3+k]=v;}
 return {dims:rec.dims,data};
}
function evalRecord(rec){
 const L=decodeTexture(rec),ib=Buffer.from(rec.input_bytes,"base64"),ob=Buffer.from(rec.output_bytes,"base64");
 if(ib.length!==rec.count*16||ob.length!==rec.count*48)throw Error("buffer byte-size");
 const M={tri:{sq:0,max:0},tetra:{sq:0,max:0},pair:{sq:0,max:0},pairVsGpuTetra:{sq:0,max:0},pairVsQ8:{sq:0,max:0}};
 let alphaFailures=0,neutralChroma=0,neutralCount=0;
 for(let i=0;i<rec.count;i++){
  const c=[ib.readFloatLE(16*i),ib.readFloatLE(16*i+4),ib.readFloatLE(16*i+8)];
  const get=k=>[0,1,2,3].map(j=>ob.readFloatLE(i*48+k*16+j*4));
  const o0=get(0),o1=get(1),o2=get(2);
  if([...o0,...o1,...o2].some(v=>!Number.isFinite(v)))throw Error("nonfinite GPU output");
  if(o0[3]!==1||o1[3]!==4||![1,2].includes(o2[3]))alphaFailures++;
  const tr=sample(L,c),te=independentTetra(L,c),pq=float32pair(L,c);
  const a=o0.slice(0,3),b=o1.slice(0,3),d=o2.slice(0,3);
  for(const [name,x,y] of [["tri",a,tr],["tetra",b,te],["pair",d,te],["pairVsGpuTetra",d,b],["pairVsQ8",d,pq]]){
    const m=M[name],e=diff(x,y);m.sq+=norm2(e);m.max=Math.max(m.max,maxabs(e));}
  if(rec.mode==="order_max"&&L.dims.every(v=>v===L.dims[0])&&c[0]===c[1]&&c[1]===c[2]){
    neutralCount++;neutralChroma=Math.max(neutralChroma,Math.max(...d)-Math.min(...d));
  }
 }
 for(const m of Object.values(M)){m.rmse=Math.sqrt(m.sq/(3*rec.count));delete m.sq}
 const tetraTolerance=rec.format==="srgb8"?2e-4:5e-6;
 const pairTolerance=rec.mode==="random"||Math.min(...rec.dims)<17?.002:.0005;
 return {dims:rec.dims,format:rec.format,mode:rec.mode,count:rec.count,metrics:M,alphaFailures,neutralCount,neutralChroma,
   candidateGate:M.tetra.max<=tetraTolerance&&M.pairVsGpuTetra.max<=pairTolerance&&alphaFailures===0&&neutralChroma<=1e-5};
}
function selfTest(){
 const dims=[3,5,7],L=makeLUT(dims,transforms.order_max,"float32"),n=128;
 const b=Buffer.alloc(dims.reduce((a,v)=>a*v,1)*16),ib=Buffer.alloc(n*16),ob=Buffer.alloc(n*48);
 for(let i=0;i<L.data.length/3;i++){for(let k=0;k<3;k++)b.writeFloatLE(L.data[i*3+k],16*i+4*k);b.writeFloatLE(1,16*i+12)}
 for(let i=0;i<n;i++){
  const c=[(i%17)/16,(i%23)/22,(i%31)/30].map(Math.fround);for(let k=0;k<3;k++)ib.writeFloatLE(c[k],i*16+4*k);
  ib.writeFloatLE(1,i*16+12);
  const vals=[sample(L,c,256,true),tetra(L,c),float32pair(L,c)];
  for(let j=0;j<3;j++){for(let k=0;k<3;k++)ob.writeFloatLE(vals[j][k],48*i+16*j+4*k);ob.writeFloatLE([1,4,paired(L,c).reads][j],48*i+16*j+12)}
 }
 return evalRecord({dims,format:"float32",mode:"order_max",count:n,texture_bytes:b.toString("base64"),input_bytes:ib.toString("base64"),output_bytes:ob.toString("base64")});
}
if(process.argv[2]==="--selftest"){console.log(JSON.stringify({simulatedSelftest:true,record:selfTest()},null,2));}
else{
 const lines=fs.readFileSync(process.argv[2],"utf8").split(/\r?\n/).filter(l=>l.startsWith("{")).map(JSON.parse);
 const records=lines.filter(x=>x.status==="ok").map(evalRecord),complete=lines.find(x=>x.status==="complete");
 const refused=lines.filter(x=>x.status!=="ok"&&x.status!=="complete");
 console.log(JSON.stringify({records,refused,complete,allExecutedCandidateGatesPass:records.length>0&&records.every(x=>x.candidateGate)&&complete?.failures===0},null,2));
}
