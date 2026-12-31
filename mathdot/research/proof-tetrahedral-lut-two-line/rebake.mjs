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
let state=182463;function rnd(){state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296}
let Qs=[];for(let i=0;i<5000;i++)Qs.push([rnd(),rnd(),rnd()]);for(let i=0;i<1000;i++){const t=i/999;Qs.push([t,t,t])}
const results=[];
for(const name of ["order_max","neutral_bias","chroma_knee","filmic","clamp_cross","random"]){
 for(const fmt of ["float32","srgb8"]){
  const fn=name==="random"?()=>[rnd(),rnd(),rnd()]:transforms[name];
  const L=makeLUT([17,17,17],fn,fmt,"center"),target=c=>tetra(L,c);
  const variants={old: L,rebake33:makeLUT([33,33,33],target,fmt,"center"),rebake65:makeLUT([65,65,65],target,fmt,"center")};
  const M={};
  for(const k of ["oldTri","pairQ8","pairQ4","rebake33","rebake65","rebake33Q8","rebake65Q8"])M[k]={sq:0,max:0,nsq:0,neutralMax:0};
  for(let i=0;i<Qs.length;i++){const c=Qs[i].map(Math.fround),ref=target(c);
   const out={oldTri:sample(L,c),pairQ8:float32pair(L,c,256),pairQ4:float32pair(L,c,16),rebake33:sample(variants.rebake33,c),rebake65:sample(variants.rebake65,c),rebake33Q8:sample(variants.rebake33,c,256,true),rebake65Q8:sample(variants.rebake65,c,256,true)};
   for(const [k,v] of Object.entries(out)){let e=norm2(diff(v,ref)),m=M[k],ma=eqmax(v,ref);m.sq+=e;m.max=Math.max(m.max,ma);if(i>=5000){m.nsq+=e;m.neutralMax=Math.max(m.neutralMax,ma)}}
  }
  for(const m of Object.values(M)){m.rmse=Math.sqrt(m.sq/(3*Qs.length));m.neutralRmse=Math.sqrt(m.nsq/3000);delete m.sq;delete m.nsq}
  results.push({name,fmt,sourceN:17,queryCount:Qs.length,metrics:M})
 }
}
// Explicit endpoint-authored standard tetrahedron with corrected coordinate convention, offline one-tap rebake.
const orig=makeLUT([17,17,17],transforms.order_max,"float32","endpoint");
const ref=c=>tetra(orig,c.map(v=>(v*16+.5)/17));
const reb=makeLUT([33,33,33],ref,"float32","center");
let e0=0,e1=0,e2=0;
for(const p of Qs){const c=p.map(Math.fround),r=ref(c);e0+=norm2(diff(sample(orig,c),r));e1+=norm2(diff(sample(reb,c),r));e2+=norm2(diff(float32pair(orig,c.map(v=>(v*16+.5)/17),256),r))}
console.log(JSON.stringify({results,endpointExplicit:{queryCount:Qs.length,rawOldTriRMSE:Math.sqrt(e0/(3*Qs.length)),rebaked33RMSE:Math.sqrt(e1/(3*Qs.length)),pairCorrectedQ8RMSE:Math.sqrt(e2/(3*Qs.length))}},null,2));
