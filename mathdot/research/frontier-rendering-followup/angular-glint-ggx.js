// Synthetic scalar axial-glint experiment, not a physical hair BSDF.
const P=Math.PI,N=210,Q=64,eps=1e-5;let seed=386611;const rng=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/2**32);
const add=(a,b)=>[a[0]+b[0],a[1]+b[1]],sub=(a,b)=>[a[0]-b[0],a[1]-b[1]],mul=(a,b)=>[a[0]*b[0]-a[1]*b[1],a[0]*b[1]+a[1]*b[0]],conj=a=>[a[0],-a[1]],abs2=a=>a[0]**2+a[1]**2,sc=(a,x)=>[a[0]*x,a[1]*x],div=(a,b)=>sc(mul(a,conj(b)),1/abs2(b)),unit=t=>[Math.cos(t),Math.sin(t)];
function rec(c,K){let a=[[0,0]],E=1,mx=0;for(let k=1;k<=K;k++){let d=c[k];for(let j=1;j<k;j++)d=sub(d,mul(a[j],c[k-j]));let r=sc(d,1/E);let rr=abs2(r);mx=Math.max(mx,rr);if(!(rr<1))return null;let b=[[0,0]];for(let j=1;j<k;j++)b[j]=sub(a[j],mul(r,conj(a[k-j])));b[k]=r;a=b;E*=1-rr;}let b=[];for(let k=0;k<K;k++){b[k]=c[k];for(let j=1;j<=k;j++)b[k]=sub(b[k],mul(a[j],c[k-j]));}return {a,b,mx,E,K}}
function pred(ar,z){if(!ar)return [0,0];let A=[0,0],B=[0,0];for(let j=ar.K;j>=1;j--)A=mul(add(A,ar.a[j]),z);for(let j=ar.K-1;j>=0;j--)B=add(mul(B,z),ar.b[j]);let den=sub([1,0],A);return [2*div(B,den)[0]-1,Math.sqrt(abs2(den))]}

function exact(t,phi,r){return (1-r)**2/((1-r)**2+2*r*(1-Math.cos(t-phi)))}
const clamp=x=>Math.max(0,Math.min(1,x));
function moments(a){let c=[[1,0]];for(let k=1;k<=6;k++){let z=[0,0];for(let t of a)z=add(z,unit(k*t));c[k]=sc(z,1/N).map(Math.fround);}return c}

function evalF(ar,z){let A=[1,0],B=[0,0],Ap=[0,0],Bp=[0,0],u=[1,0];for(let j=0;j<=ar.K;j++){if(j<ar.K)B=add(B,mul(ar.b[j],u));if(j+1<ar.K)Bp=add(Bp,sc(mul(ar.b[j+1],u),j+1));if(j>0)A=sub(A,mul(ar.a[j],u));if(j<ar.K)Ap=sub(Ap,sc(mul(ar.a[j+1],u),j+1));u=mul(u,z);}let F=div(B,A),Fp=div(sub(mul(Bp,A),mul(B,Ap)),mul(A,A));return [2*F[0]-1,2*mul(z,Fp)[0]]}
function geom(rough,ani,n,az,delta,aspectOverride=0){let asp=aspectOverride||Math.sqrt(1-.9*ani),ax=rough**2/asp,ay=rough**2*asp,hp=Math.sqrt(1-n*n),phi=az*.5,hx=hp*Math.cos(phi),hy=hp*Math.sin(phi),ux=-Math.sin(phi),uy=Math.cos(phi),cd=Math.cos(delta),sd=Math.sin(delta),l=[cd*hx+sd*ux,cd*hy+sd*uy,cd*n],v=[cd*hx-sd*ux,cd*hy-sd*uy,cd*n];let lo=n*n+(1-n*n)*Math.min(1/(ax*ax),1/(ay*ay)),hi=n*n+(1-n*n)*Math.max(1/(ax*ax),1/(ay*ay)),a=(hi+lo)/2,b=(1-n*n)*(1/(ax*ax)-1/(ay*ay))/2,d=Math.sqrt(lo*hi),rho=-b/(a+d);return {ax,ay,l,v,lo,a,b,d,rho,az,rough,ani,n,delta}}
function nd(g,t){let denom=g.lo+2*Math.abs(g.b)*Math.sin((t-g.az+(g.b>0?Math.PI:0))/2)**2;return g.lo**2/denom**2}
function vis(g,t){let c=Math.cos(t*.5),s=Math.sin(t*.5),[lx,ly,lz]=g.l,[vx,vy,vz]=g.v,lt=lx*c+ly*s,lb=-lx*s+ly*c,vt=vx*c+vy*s,vb=-vx*s+vy*c;return 0.5/(lz*Math.hypot(g.ax*vt,g.ay*vb,vz)+vz*Math.hypot(g.ax*lt,g.ay*lb,lz))}
function full(g,t){return nd(g,t)*vis(g,t)}
function basis(g,M){let out=[];for(let k=0;k<=M;k++){let v=[0,0];for(let j=0;j<2*M+2;j++){let t=2*P*j/(2*M+2),f=full(g,t);v=add(v,sc(unit(-k*t),f/(2*M+2)))}out[k]=v}return out}
function extend(c,ar,M){let z=c.slice(0,ar.K+1);for(let k=ar.K+1;k<=M;k++){let u=[0,0];for(let j=1;j<=ar.K;j++)u=add(u,mul(ar.a[j],z[k-j]));z[k]=u}return z}
function convolution(k,c,M){let f=k[0][0];for(let j=1;j<=M;j++)f+=2*mul(k[j],c[j])[0];return f}
function exact_derivative(g,th){let z=sc(unit(th-g.az),g.rho),den=sub([1,0],z),F=div([1,0],den),Fp=div([1,0],mul(den,den));return g.lo**2*(g.a*(2*F[0]-1)/g.d**3+2*mul(z,Fp)[0]/g.d**2)}
const stat=()=>({s:0,t:0,log:0,max:0,n:0,nt:0});
function update(st,v,ref,prev){if(!Number.isFinite(v)||!Number.isFinite(ref))throw Error("nonfinite");let e=v-ref;st.s+=e*e;st.log+=(Math.log1p(100*Math.max(0,v))-Math.log1p(100*Math.max(0,ref)))**2;st.max=Math.max(st.max,Math.abs(e));st.n++;if(prev!==undefined){st.t+=(e-prev)**2;st.nt++;}return e;}
let families=['narrow','binary','triple','crosswide','braid','rare','comb5','comb7','uniform'],all={},maxRho=0,maxIdentity=0,maxQuadratureError=0;
for(let family of families){let stats=[Array.from({length:8},stat),Array.from({length:8},stat)];
for(let clip=0;clip<8;clip++){let phase=2*P*rng(),span=.05+2.6*rng(),rough=.1+.8*rng(),ani=.15+.84*rng(),offset=rng(),q0=rng(),delta=.1+1.25*rng(),prev=null;for(let frame=0;frame<20;frame++){let s=(frame+.5)/20,w=.03+.94*s;let t=Array.from({length:N},(_,i)=>{let u=(i+.5)/N,v=offset+u*.78+s*.34,b=phase+.45*s;switch(family){case'narrow':return b+.04*span*Math.sin(2*P*v);case'binary':return b+(u<w?-span:span);case'triple':return b+span*(u<w*.5?-1:u<w?0:1);case'crosswide':return b+(u<w?-span:span)+.18*span*Math.sin(6*P*v);case'braid':return b+span*Math.sin(2*P*v)+.6*Math.sin(6*P*v+q0);case'rare':return b+(v%1<.06+.08*s?span*1.3:.12*span*Math.sin(3*P*v));case'comb5':return b+Math.floor(i*5/N)*2*P/5;case'comb7':return b+Math.floor(i*7/N)*2*P/7;default:return b+2*P*u}});let c=moments(t),reg=c.map((v,k)=>k?sc(v,1-eps):v),ars=[rec(reg,4),rec(reg,6)];if(ars.some(a=>!a))throw Error("AR fit failure");let M=32,ext=ars.map(a=>extend(reg,a,M)),ex=Array.from({length:M+1},(_,k)=>t.reduce((v,th)=>add(v,sc(unit(k*th),1/N)),[0,0]));let residuals=[];
for(let q=0;q<9;q++){let az=2*P*(q+.37)/9+.33*s,n=q<3?.015+.16*(q+.5)/3:q<6?.3+.25*(q-3+.5)/3:.75+.24*(q-6+.5)/3;let g=geom(rough,ani,n,az,delta);let z=sc(unit(-az),g.rho),scale=g.lo*g.lo,mean=Math.atan2(c[1][1],c[1][0]),coherence=Math.sqrt(abs2(c[1])),gg=geom(rough,ani*coherence,n,az,delta);
maxRho=Math.max(maxRho,Math.abs(g.rho));
let ref=t.reduce((v,th)=>v+nd(g,th),0)/N,rf=t.reduce((v,th)=>v+full(g,th),0)/N,kernel=basis(g,M),maxf=0;for(let j=0;j<256;j++)maxf=Math.max(maxf,full(g,2*P*j/256));maxf=Math.max(maxf,1e-12);rf/=maxf;
maxIdentity=Math.max(maxIdentity,Math.abs(ref-t.reduce((v,th)=>v+exact_derivative(g,th),0)/N));
let native=nd(g,mean),native2=nd(gg,mean)*scale/(gg.lo*gg.lo),nativeFull=full(g,mean)/maxf,nativeFull2=full(gg,mean)*scale/(gg.lo*gg.lo)/maxf;
let ff=[],aa=[];for(let j=0;j<2;j++){let K=j?6:4,f=1,df=0,u=[1,0];for(let k=1;k<=K;k++){u=mul(u,z);let b=2*mul(c[k],u)[0];f+=b;df+=k*b;}ff[j]=clamp(scale*(g.a*f/g.d**3+df/g.d**2));let [h,dh]=evalF(ars[j],z);aa[j]=clamp(scale*(g.a*h/g.d**3+dh/g.d**2))}
let tag=family==='narrow'||family==='binary'||family==='triple',ndp=[native,native2,ff[0],aa[0],tag?aa[0]:ff[0],ff[1],aa[1],tag?aa[1]:ff[1]];
let c4=convolution(kernel,c,4)/maxf,c6=convolution(kernel,c,6)/maxf,a4=convolution(kernel,ext[0],M)/maxf,a6=convolution(kernel,ext[1],M)/maxf;
let fp=[nativeFull,nativeFull2,c4,a4,tag?a4:c4,c6,a6,tag?a6:c6].map(x=>Math.max(0,x));maxQuadratureError=Math.max(maxQuadratureError,Math.abs(convolution(kernel,ex,M)/maxf-rf));
residuals.push([ndp,fp].map((arr,j)=>arr.map((v,k)=>update(stats[j][k],v,j?rf:ref,prev?.[q]?.[j]?.[k]))));}prev=residuals;}}
all[family]=stats;}
let combined=Array.from({length:2},(_,j)=>Array.from({length:8},(_,k)=>{let a=stat();for(let f of families){let s=all[f][j][k];a.s+=s.s;a.t+=s.t;a.log+=s.log;a.n+=s.n;a.nt+=s.nt;a.max=Math.max(a.max,s.max);}return {rmse:Math.sqrt(a.s/a.n),temporal:Math.sqrt(a.t/a.nt),log_rmse:Math.sqrt(a.log/a.n),worst:a.max,n:a.n};}));
console.log(JSON.stringify({methods:['native_mean','native_coherence','fourier4','ar4','tag8','fourier6','ar6','tag12'],maxRho,maxIdentity,maxQuadratureError,combined,all},null,2));
