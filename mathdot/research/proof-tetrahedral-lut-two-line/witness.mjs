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
let state=19204713;
function rnd(){state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296;}
const stats={parity:{queries:0,maxIdeal:0,maxBarycentric:0,maxQ4:0,maxQ8:0,maxF32Q8:0,maxFloorQ8:0,maxBoundExcess:0,boundFailures:0,reads1:0,reads2:0},quality:[],boundary:[]};
function checkParity(L,query){
 let c=query.map(v=>Math.fround(sat(v))),v=tetra(L,c),u=paired(L,c),r=independentTetra(L,c);
 let s=stats.parity;s.queries++;s.maxIdeal=Math.max(s.maxIdeal,eqmax(v,u.out));s.maxBarycentric=Math.max(s.maxBarycentric,eqmax(v,r));s["reads"+u.reads]++;
 for(const Q of [16,256]){const q=paired(L,c,Q,true),p=pairPhaseOnly(L,c,Q);
   s["maxQ"+(Q===16?"4":"8")]=Math.max(s["maxQ"+(Q===16?"4":"8")],eqmax(v,q.out));
   for(const w of [q,p])for(let i=0;i<3;i++){let e=Math.abs(w.out[i]-v[i])-w.bound[i];s.maxBoundExcess=Math.max(s.maxBoundExcess,e);if(e>2e-12)s.boundFailures++;}}
 s.maxF32Q8=Math.max(s.maxF32Q8,eqmax(v,float32pair(L,c)));
 s.maxFloorQ8=Math.max(s.maxFloorQ8,eqmax(v,float32pair(L,c,256,"floor")));
}
for(const dim of [[1,1,1],[1,7,4],[2,2,2],[3,5,7],[8,8,8],[9,17,25],[17,17,17],[33,33,33],[65,7,3]]){
 for(const fmt of formats){const L=makeLUT(dim,c=>[rnd(),rnd(),rnd()],fmt);
  for(let i=0;i<700;i++){
   let p=[rnd(),rnd(),rnd()];if(i%7===0)p=[0,rnd(),1];if(i%7===1)p=p.map((x,k)=>(Math.floor(x*dim[k])+.5)/dim[k]);if(i%7===2)p=[p[0],p[0],p[0]];if(i%7===3)p=[0,0,0];checkParity(L,p);}
 }
}
// Explicit cell-boundary and tetrahedron shared-face continuity probes in arbitrary LUT.
const CL=makeLUT([17,17,17],()=>[rnd(),rnd(),rnd()]);let maxJump=0,maxTetraFace=0;
for(let i=0;i<1200;i++){
 const base=[Math.floor(rnd()*15),Math.floor(rnd()*15),Math.floor(rnd()*15)],f=rnd(),g=rnd(),e=1e-9;
 const p=[(base[0]+1+.5)/17,(base[1]+f+.5)/17,(base[2]+g+.5)/17];
 const a=p.slice(),b=p.slice();a[0]-=e;b[0]+=e;maxJump=Math.max(maxJump,eqmax(tetra(CL,a),tetra(CL,b)));
 const q=[(base[0]+f+.5)/17,(base[1]+f+.5)/17,(base[2]+g+.5)/17],qa=q.slice(),qb=q.slice();qa[0]-=e;qb[0]+=e;maxTetraFace=Math.max(maxTetraFace,eqmax(tetra(CL,qa),tetra(CL,qb)));
}
stats.boundary.push({maxIdealGridFaceJumpAcross2eMinus9:maxJump,maxIdealTetraFaceJumpAcross2eMinus9:maxTetraFace,queries:2400});
const energy=(a,b)=>norm2(diff(a,b));
const zero=()=>({sq:0,max:0,nsq:0,nmax:0,chroma:0});
function quality(fn,N,fmt,convention,queries){
 const L=makeLUT([N,N,N],fn,fmt,convention),M={tri:zero(),tetra:zero(),pairQ8:zero()},counts={n:0,neutral:0,win:0,lose:0};
 let maxPairDiff=0;
 for(const [p,neutral] of queries){const c=p.map(Math.fround),ref=fn(c),v=sample(L,c),t=tetra(L,c),h=float32pair(L,c);
  counts.n++;if(neutral)counts.neutral++;
  let et=energy(t,ref),ev=energy(v,ref);if(et<ev-1e-16)counts.win++;if(et>ev+1e-16)counts.lose++;
  maxPairDiff=Math.max(maxPairDiff,eqmax(t,h));
  for(const [name,x] of [["tri",v],["tetra",t],["pairQ8",h]]){let m=M[name],e=energy(x,ref),ma=eqmax(x,ref);m.sq+=e;m.max=Math.max(m.max,ma);
    if(neutral){m.nsq+=e;m.nmax=Math.max(m.nmax,ma);m.chroma=Math.max(m.chroma,Math.max(...x)-Math.min(...x));}}
 }
 for(const m of Object.values(M)){m.rmse=Math.sqrt(m.sq/(3*counts.n));m.neutralRmse=Math.sqrt(m.nsq/(3*counts.neutral));delete m.sq;delete m.nsq;}
 return {counts,metrics:M,maxPairDiff};
}
// Shared independent query set, full domain plus interior subset; 3k uniform, 1k near neutral, 1024 exact neutral, 256 boundary.
const full=[];
for(let i=0;i<3000;i++)full.push([[rnd(),rnd(),rnd()],false]);
for(let i=0;i<1000;i++){const t=rnd();full.push([[sat(t+(rnd()-.5)*.05),sat(t+(rnd()-.5)*.05),sat(t+(rnd()-.5)*.05)],false]);}
for(let i=0;i<1024;i++){const t=i/1023;full.push([[t,t,t],true]);}
for(let i=0;i<256;i++)full.push([[i%2,rnd(),(i>>1)%2],false]);
for(const [name,fn] of Object.entries(transforms))for(const fmt of formats)for(const N of [9,17,25,33]){
 const interior=full.filter(([p])=>p.every(x=>x>=.5/N&&x<=1-.5/N));
 const a=quality(fn,N,fmt,"center",interior),b=quality(fn,N,fmt,"center",full);
 stats.quality.push({name,fmt,N,interior:a,full:b});
}
// Endpoint authored identity counterexample: existing raw normalized coords have edge bias, tetra does not change it.
for(const N of [9,17,33]){const L=makeLUT([N,N,N],transforms.identity,"float32","endpoint");let raw=0,tet=0,remap=0;
 for(let i=0;i<1024;i++){const c=[i/1023,i/1023,i/1023],cc=c.map(x=>(x*(N-1)+.5)/N);raw=Math.max(raw,eqmax(sample(L,c),c));tet=Math.max(tet,eqmax(tetra(L,c),c));remap=Math.max(remap,eqmax(sample(L,cc),c));}
 stats.boundary.push({endpointIdentityN:N,rawMax:raw,tetraMax:tet,explicitRemapMax:remap});}
console.log(JSON.stringify(stats,null,2));
