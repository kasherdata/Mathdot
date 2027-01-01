// Independent CPU emulation of the lab shader's guarded FP32-ish math.
// It models each scalar arithmetic using Math.fround, not GPU execution.
const F=Math.fround,N=40,W=96,H=32,T=2*Math.PI;
const cadd=(a,b)=>[F(a[0]+b[0]),F(a[1]+b[1])],csub=(a,b)=>[F(a[0]-b[0]),F(a[1]-b[1])],mul=(a,b)=>[F(F(a[0]*b[0])-F(a[1]*b[1])),F(F(a[0]*b[1])+F(a[1]*b[0]))],conj=a=>[a[0],-a[1]],scale=(a,b)=>[F(a[0]*b),F(a[1]*b)],sq=a=>F(F(a[0]*a[0])+F(a[1]*a[1])),clamp=v=>Math.max(0,Math.min(1,v));
const angle=(row,x,y,j)=>{let u=(j+.5)/N,base=T*x+.35*Math.sin(T*y),span=.65+.25*Math.cos(T*y),cover=.5+.42*Math.sin(T*x+T*y);return row===0?base+(u<cover?-span:span):row===1?base+.025*Math.sin(T*u+T*y):row===2?base+1.2*Math.sin(T*u+T*x)+.65*Math.sin(2*T*u+T*y):base+Math.floor(j*5/N)*T/5}
function moments(a){let m=[[1,0],[0,0],[0,0],[0,0],[0,0]];for(let j=0;j<N;j++)for(let k=1;k<=4;k++)m[k]=cadd(m[k],[F(F(Math.cos(k*a[j]))/N),F(F(Math.sin(k*a[j]))/N)]);return m;}
function conventional(c,r,phi){let z=scale([F(Math.cos(phi)),F(-Math.sin(phi))],F(r)),u=[1,0],s=0;for(let k=1;k<=4;k++){u=mul(u,z);s=F(s+mul(c[k],u)[0]);}return clamp(F(F(1+F(2*s))*F(F(1-r)/F(1+r))));}
function fit(m){let c=m.map((v,k)=>k?scale(v,F(.99999)):v),a=Array.from({length:5},()=>[0,0]),energy=1;
for(let v of m.slice(1))if(!v.every(Number.isFinite)||sq(v)>1.0001)return null;
for(let k=1;k<=4;k++){if(!(energy>1e-7&&energy<=1.0001))return null;let d=c[k];for(let j=1;j<k;j++)d=csub(d,mul(a[j],c[k-j]));let refl=scale(d,F(1/energy)),rr=sq(refl);if(!(rr>=0&&rr<.999999))return null;let na=a.slice();for(let j=1;j<k;j++)na[j]=csub(a[j],mul(refl,conj(a[k-j])));na[k]=refl;a=na;energy=F(energy*F(1-rr));}
let b=[];for(let k=0;k<4;k++){b[k]=c[k];for(let j=1;j<=k;j++)b[k]=csub(b[k],mul(a[j],c[k-j]));}return {a,b};}
function predict(ar,r,phi,f){if(!ar)return [f,0];let z=scale([F(Math.cos(phi)),F(-Math.sin(phi))],F(r)),A=[0,0],B=[0,0];for(let j=4;j>=1;j--)A=mul(cadd(A,ar.a[j]),z);for(let j=3;j>=0;j--)B=cadd(mul(B,z),ar.b[j]);let den=csub([1,0],A),den2=sq(den);if(!(den2>1e-12&&den2<1e18)||!B.every(Number.isFinite))return [f,0];let v=F(F(F(F(2*mul(B,conj(den))[0])/den2)-1)*F(F(1-r)/F(1+r)));if(!(v>=-.001&&v<=1.001))return [f,0];return [clamp(v),1];}
function ref(a,r,phi){return a.reduce((s,t)=>{let d=(1-r)**2;return s+d/(d+4*r*Math.sin((t-phi)/2)**2)},0)/N;}
const widths=[.8,.95,.995,.998],results=[];
for(let row=0;row<4;row++){
 let st=widths.map(r=>({r,n:0,accepted:0,conventional:0,ar:0,tag:0,maxAR:0}));
 for(let y=0;y<H;y++)for(let x=0;x<W;x++){
  let a=Array.from({length:N},(_,j)=>angle(row,(x+.5)/W,(y+.5)/H,j)),c=moments(a),ar=fit(c);
  for(let i=0;i<widths.length;i++)for(let q=0;q<8;q++){let r=widths[i],phi=T*(q+.37)/8,truth=ref(a,r,phi),f=conventional(c,r,phi),[v,ok]=predict(ar,r,phi,f),s=st[i];s.n++;s.accepted+=ok;s.conventional+=(f-truth)**2;s.ar+=(v-truth)**2;s.tag+=((row<2?v:f)-truth)**2;s.maxAR=Math.max(s.maxAR,Math.abs(v-truth));if(!Number.isFinite(f)||!Number.isFinite(v))throw Error("non-finite model");}
 }
 results.push({row,results:st.map(s=>({...s,conventional:Math.sqrt(s.conventional/s.n),ar:Math.sqrt(s.ar/s.n),tag:Math.sqrt(s.tag/s.n)}))});
}
console.log(JSON.stringify(results,null,2))
