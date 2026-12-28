// Synthetic scalar axial-glint experiment, not a physical hair BSDF.
const P=Math.PI,N=210,Q=64,eps=1e-5;let seed=581193;const rng=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/2**32);
const add=(a,b)=>[a[0]+b[0],a[1]+b[1]],sub=(a,b)=>[a[0]-b[0],a[1]-b[1]],mul=(a,b)=>[a[0]*b[0]-a[1]*b[1],a[0]*b[1]+a[1]*b[0]],conj=a=>[a[0],-a[1]],abs2=a=>a[0]**2+a[1]**2,sc=(a,x)=>[a[0]*x,a[1]*x],div=(a,b)=>sc(mul(a,conj(b)),1/abs2(b)),unit=t=>[Math.cos(t),Math.sin(t)];
function rec(c,K){let a=[[0,0]],E=1,mx=0;for(let k=1;k<=K;k++){let d=c[k];for(let j=1;j<k;j++)d=sub(d,mul(a[j],c[k-j]));let r=sc(d,1/E);let rr=abs2(r);mx=Math.max(mx,rr);if(!(rr<1))return null;let b=[[0,0]];for(let j=1;j<k;j++)b[j]=sub(a[j],mul(r,conj(a[k-j])));b[k]=r;a=b;E*=1-rr;}let b=[];for(let k=0;k<K;k++){b[k]=c[k];for(let j=1;j<=k;j++)b[k]=sub(b[k],mul(a[j],c[k-j]));}return {a,b,mx,E,K}}
function pred(ar,z){if(!ar)return [0,0];let A=[0,0],B=[0,0];for(let j=ar.K;j>=1;j--)A=mul(add(A,ar.a[j]),z);for(let j=ar.K-1;j>=0;j--)B=add(mul(B,z),ar.b[j]);let den=sub([1,0],A);return [2*div(B,den)[0]-1,Math.sqrt(abs2(den))]}

function exact(t,phi,r){return (1-r)**2/((1-r)**2+2*r*(1-Math.cos(t-phi)))}
const clamp=x=>Math.max(0,Math.min(1,x));
function moments(a){let c=[[1,0]];for(let k=1;k<=6;k++){let z=[0,0];for(let t of a)z=add(z,unit(k*t));c[k]=sc(z,1/N).map(Math.fround);}return c}
function hist(a,B){let h=Array(B).fill(0);for(let t of a){let v=(t/(2*P)*B)%B;if(v<0)v+=B;let b=Math.floor(v),w=v-b;h[b]+=(1-w)/N;h[(b+1)%B]+=w/N;}return h}
function obsDelta(c,ar,k){let x=[0,0];for(let j=1;j<=4;j++)x=add(x,mul(ar.a[j],c[k-j]));return abs2(sub(c[k],x))}
function feature(a){let c=moments(a),reg=c.map((x,k)=>k?sc(x,1-eps):x),ar=[4,5,6].map(n=>rec(reg,n));if(ar.some(x=>!x))throw Error("invalid fit");let delta=[0,obsDelta(reg,ar[0],5),0];delta[2]=delta[1]+obsDelta(reg,ar[0],6);return {c,reg,ar,delta,h:[8,10,12].map(n=>hist(a,n))}}
function estimate(o,phi,r){let C=(1-r)/(1+r),z=sc(unit(-phi),r),u=[1,0],f=1,F=[];for(let k=1;k<=6;k++){u=mul(u,z);f+=2*mul(o.c[k],u)[0];if(k>=4)F.push(clamp(f*C))}let [val,den]=pred(o.ar[0],z),ar4=clamp(val*C),E=o.ar[0].E,err=2*Math.sqrt(E)*r**5/((1+r)*den)+eps,wE=1/(1+E/.005),wB=1/(1+(err/.05)**2);let out=[];for(let j=0;j<3;j++){let h=o.h[j].reduce((s,w,k)=>s+w*exact(2*P*k/(8+2*j),phi,r),0),arp=clamp(pred(o.ar[j],z)[0]*C),wCV=1/(1+E/.005+o.delta[j]/.0009),blend=w=>ar4*w+F[j]*(1-w);out.push([h,F[j],arp,blend(wE),blend(wCV),blend(wB)]);}return out}
const stats=()=>({s:0,t:0,n:0,nt:0,max:0});
let families=['clean2','wide2','woven','swirl','comb5','comb6','comb7','rare','asym6','microjitter'],rhos=[.8,.95,.99,.995,.998],all={};
for(let family of families){let cases=Array.from({length:rhos.length},()=>Array.from({length:3},()=>Array.from({length:7},stats)));for(let clip=0;clip<10;clip++){let phase=2*P*rng(),span=.12+2.5*rng(),offset=rng(),q0=rng(),prev=null;let anchors=Array.from({length:6},()=>2*P*rng());for(let frame=0;frame<24;frame++){let s=(frame+.5)/24,w=.03+.94*s;let a=Array.from({length:N},(_,i)=>{let u=(i+.5)/N,v=offset+u*.78+s*.34,t=phase+.45*s;switch(family){case'clean2':return t+(u<w?-span:span);case'wide2':return t+(u<w?-span:span)+.22*span*Math.sin(6*P*v);case'woven':return t+span*Math.sin(2*P*v)+.6*Math.sin(6*P*v+q0);case'swirl':return t+span*Math.sin(2*P*(v+v*v*5));case'comb5':case'comb6':case'comb7':let k=Number(family.slice(-1));return t+Math.floor(i*k/N)*2*P/k;case'rare':return t+(v%1<.06+.08*s?span*1.3:.12*span*Math.sin(3*P*v));case'asym6':return t+anchors[Math.floor((v%1)*6)]+.04*Math.sin(12*P*v);default:return t+.0008*span*Math.sin(7*P*v);}});
let o=feature(a),errors=[];
for(let q=0;q<Q;q++){let phi=2*P*(q+.37)/Q+.33*s;
for(let ri=0;ri<rhos.length;ri++){let r=rhos[ri],ref=a.reduce((z,t)=>z+exact(t,phi,r),0)/N,e=estimate(o,phi,r),err=e.map(v=>[...v,v[(family==='clean2'||family==='microjitter')?2:1]].map(x=>x-ref)); errors.push(err);
for(let j=0;j<3;j++)for(let k=0;k<7;k++){let c=cases[ri][j][k],x=err[j][k];c.s+=x*x;c.n++;c.max=Math.max(c.max,Math.abs(x));if(prev){let d=x-prev[q*rhos.length+ri][j][k];c.t+=d*d;c.nt++;}}}}
prev=errors;}}
all[family]=cases;}
let combined=rhos.map((r,ri)=>({rho:r,budgets:[8,10,12].map((b,j)=>({budget:b,results:Array.from({length:7},(_,k)=>{let s=stats();for(let f of families){let c=all[f][ri][j][k];s.s+=c.s;s.t+=c.t;s.n+=c.n;s.nt+=c.nt;s.max=Math.max(s.max,c.max)}return {rmse:Math.sqrt(s.s/s.n),temporal:Math.sqrt(s.t/s.nt),max:s.max,n:s.n}})}))}));
console.log(JSON.stringify({families,rhos,method_order:['hist','fourier','ar','hybrid_E','hybrid_CV','hybrid_bound','authored_tag'],combined,all},null,2));
