// Research-only scalar normalized GGX cap transfer. No external code.
const PI=Math.PI,rad=x=>x*PI/180;
function kernel(t,q){if(t<=0)return 0;let d=q+(1-q)*(1-t)*.5;return t/(d*d);}
function normalizer(q){let a=(1+q)*.5,j=(1-q)/(1+q);if(j<.02){let sum=0,p=1;for(let n=0;n<16;n++){sum+=(n+1)/(n+2)*p;p*=j;}return sum/(a*a);}return (1/(1-j)+Math.log1p(-j)-1)/(j*j*a*a);}
function avg(m,k,q){let dp=q+(1-q)*(1-m-k)*.5,dm=q+(1-q)*(1-m+k)*.5;if(dp<=0||dm<=0)return Infinity;let A=(dp+dm)*.5,B=(dp-dm)*.5;return (m*A-k*B)/Math.pow(dp*dm,1.5);}
function radial(u,c,s,q){return avg(c*u,s*Math.sqrt(Math.max(0,(1-u)*(1+u))),q);}
const [nodes,weights]=[[-.9602898564975363,-.7966664774136267,-.525532409916329,-.1834346424956498,.1834346424956498,.525532409916329,.7966664774136267,.9602898564975363],[.1012285362903763,.2223810344533745,.3137066458778873,.362683783378362,.362683783378362,.3137066458778873,.2223810344533745,.1012285362903763]];
function gl(f,l,r){let c=(l+r)/2,h=(r-l)/2;return h*nodes.reduce((s,x,i)=>s+weights[i]*f(c+x*h),0);}
function glref(f,l,r){let cost=0;function rec(l,r,whole,eps,depth){let c=(l+r)/2,a=gl(f,l,c),b=gl(f,c,r);cost+=16;if(Math.abs(a+b-whole)<=eps||depth>26)return a+b;return rec(l,c,a,eps/2,depth+1)+rec(c,r,b,eps/2,depth+1);}let val=rec(l,r,gl(f,l,r),1e-11,0);return {val,cost:cost+8};}
function interval(l,r,c,s,q){let m0=c*l,m1=c*r,k0=s*Math.sqrt(Math.max(0,(1-r)*(1+r))),k1=s*Math.sqrt(Math.max(0,(1-l)*(1+l)));if(m0-k0<0||m1-k1<0||m1+k1>1||m0+k0>1)return [0,Infinity];return [(r-l)*avg(m0,k0,q),(r-l)*avg(m1,k1,q)];}
function cert(f,l,r,c,s,q,tol,maxCells){let z=normalizer(q),cells=1;let init=interval(l,r,c,s,q),splits=[[l,r,...init]],lo=init[0],hi=init[1];while((!Number.isFinite(hi)||hi-lo>tol*z)&&cells<maxCells){let idx=0;for(let i=1;i<splits.length;i++)if(splits[i][3]-splits[i][2]>splits[idx][3]-splits[idx][2])idx=i;let [a,b]=splits[idx],mid=(a+b)/2;splits.splice(idx,1,[a,mid,...interval(a,mid,c,s,q)],[mid,b,...interval(mid,b,c,s,q)]);cells++;lo=splits.reduce((sum,v)=>sum+v[2],0);hi=splits.reduce((sum,v)=>sum+v[3],0);}
let accept=hi-lo<=tol*z;return {accept,cells,lo:lo/z,hi:hi/z,val:accept?(lo+hi)/(2*z):null};}
function halton(i){let v=0,b=.5;while(i){v+=(i&1)*b;i>>>=1;b*=.5;}return v;}
function capQMC(n,beta,th,q){let c=Math.cos(th),s=Math.sin(th),u0=Math.cos(beta),sum=0;for(let i=0;i<n;i++){let u=u0+(1-u0)*(i+.5)/n,k=s*Math.sqrt(1-u*u),t=c*u+k*Math.cos(2*PI*halton(i));sum+=kernel(t,q);}return (1-u0)*sum/n/normalizer(q);}
function native(n,beta,th,q){let c=Math.cos(th),s=Math.sin(th),cb=Math.cos(beta),sum=0,w=0;for(let i=0;i<n;i++){let u=halton(i),hz=Math.sqrt((1-u)/(1+(q-1)*u)),t=2*hz*hz-1;if(t<=0)continue;let v=Math.sqrt(1-t*t),phi=2*PI*i/n,inside=t*c+v*s*Math.cos(phi)>cb;sum+=t*inside;w+=t;}return sum/w;}

function ringS(t,q){let b=(1-q)*.5;return q*t/(q+b*(1-t));}
function ringT(x,q){let a=(1+q)*.5,b=(1-q)*.5;return a*x/(q+b*x);}
function intT(l,r,q){let a=(1+q)*.5,b=(1-q)*.5;if(b<.02){let s=0,p=1;for(let k=0;k<18;k++){s+=p*(r**(k+2)-l**(k+2))/(k+2);p*=-b/q;}return a*s/q;}let w=r-l,h=b*w/(q+b*l);let ratio;if(Math.abs(h)<.01){let v=h/2,c=h*h;for(let i=3;i<14;i++){v+=((i%2===0)?1:-1)*c/i;c*=h;}ratio=v;}else ratio=1-Math.log1p(h)/h;return a/b*w*(b*l/(q+b*l)+q/(q+b*l)*ratio);}
function frac(t,c,s,cb){if(s<1e-15)return t>=cb?1:0;let k=s*Math.sqrt(Math.max(0,(1-t)*(1+t)));if(k<1e-15)return c*t>=cb?1:0;let d=(cb-c*t)/k;if(d<=-1)return 1;if(d>=1)return 0;return Math.acos(d)/PI;}
function ring(beta,th,q,n){let c=Math.cos(th),s=Math.sin(th),cb=Math.cos(beta),nrm=intT(0,1,q),br=[0,1];for(let angle of [Math.abs(th-beta),th+beta])if(angle<PI/2)br.push(ringS(Math.cos(angle),q));br.sort((a,b)=>a-b);let total=0;
for(let k=1;k<br.length;k++){let l=br[k-1],r=br[k],w=r-l;if(w<=0)continue;let f=frac(ringT((l+r)/2,q),c,s,cb);if(f===0)continue;if(f===1){total+=intT(l,r,q);continue;}
let g=u=>{let a=PI*u/2,xx=l+w*Math.sin(a)**2,dt=w*PI*.5*Math.sin(PI*u),t=ringT(xx,q);return t*frac(t,c,s,cb)*dt;};for(let j=0;j<n;j++)total+=gl(g,j/n,(j+1)/n);}
return total/nrm;}

let seed=0xb3a2f91d;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}
let rows=[];for(let i=0;i<4096;i++){let r=Math.exp(Math.log(.012)+(0-Math.log(.012))*rand()),bd=Math.exp(Math.log(.1)+(Math.log(10)-Math.log(.1))*rand()),beta=rad(bd),thd=i%4===0?rand()*100:i%4===1?bd*(.5+rand()):i%4===2?Math.max(0,bd+(rand()-.5)*10*r*r*180/PI):80+20*rand(),th=rad(thd),q=r**4;let ref=ring(beta,th,q,128);let v8=ring(beta,th,q,1),v16=ring(beta,th,q,2),v32=ring(beta,th,q,4),v64=ring(beta,th,q,8);rows.push({r,bd,thd,ref,v8,v16,v32,v64});}
let metrics={};for(let k of ["v8","v16","v32","v64"]){let e=rows.map(x=>Math.abs(x[k]-x.ref));metrics[k]={mean:e.reduce((s,v)=>s+v,0)/e.length,max:Math.max(...e),under1e4:e.filter(x=>x<=1e-4).length,under1e5:e.filter(x=>x<=1e-5).length};}console.log(JSON.stringify({cases:rows.length,metrics,rows}));