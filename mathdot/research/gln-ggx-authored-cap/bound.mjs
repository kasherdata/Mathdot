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

function ringBound(beta,th,q,tol,maxCells){let c=Math.cos(th),s=Math.sin(th),cb=Math.cos(beta),den=intT(0,1,q),br=[0,1];for(let t of [Math.cos(Math.abs(th-beta)),Math.cos(th+beta),c/cb])if(t>0&&t<1)br.push(ringS(t,q));br.sort((a,b)=>a-b);let seg=[];
function envelope(l,r){let t0=ringT(l,q),t1=ringT(r,q),f0=frac(t0,c,s,cb),f1=frac(t1,c,s,cb),fm=frac((t0+t1)*.5,c,s,cb); // boundary t=1 exactly at cap edge requires one-sided value .5, use conservative full [0,1]
if(t0===1||t0===0&&s<1e-15)f0=fm;if(t1===1&&Math.abs(c-cb)<1e-14){f1=.5;}let w=intT(l,r,q)/den;return [l,r,w*Math.min(f0,f1,fm),w*Math.max(f0,f1,fm)];}
if(s<1e-15)return {accept:true,n:1,lo:(intT(ringS(cb,q),1,q)/den),hi:(intT(ringS(cb,q),1,q)/den)};
for(let i=1;i<br.length;i++)if(br[i]>br[i-1])seg.push(envelope(br[i-1],br[i]));let lo=seg.reduce((s,v)=>s+v[2],0),hi=seg.reduce((s,v)=>s+v[3],0);while(hi-lo>tol&&seg.length<maxCells){let i=0;for(let j=1;j<seg.length;j++)if(seg[j][3]-seg[j][2]>seg[i][3]-seg[i][2])i=j;let [l,r]=seg[i],m=(l+r)/2;let a=envelope(l,m),b=envelope(m,r);seg.splice(i,1,a,b);lo=seg.reduce((s,v)=>s+v[2],0);hi=seg.reduce((s,v)=>s+v[3],0);}return{accept:hi-lo<=tol,n:seg.length,lo,hi};}
let rows=[];for(let rough of [.015,.03,.06,.12,.25,.5,.75,1])for(let bd of [.25,1,2,5])for(let thd of [0,bd*.5,bd,bd*1.5,bd*3,15,30,60,80,89,90,91,95]){let beta=rad(bd),th=rad(thd),q=rough**4,ref=ring(beta,th,q,128),v8=ring(beta,th,q,1),b=ringBound(beta,th,q,1e-4,256);rows.push({rough,bd,thd,ref,v8,b});}let a=rows.filter(x=>x.b.accept),violations=a.filter(x=>x.ref<x.b.lo-1e-7||x.ref>x.b.hi+1e-7),allViolations=rows.filter(x=>x.ref<x.b.lo-1e-7||x.ref>x.b.hi+1e-7);console.log(JSON.stringify({cases:rows.length,accepts:a.length,violations:violations.length,allViolations:allViolations.length,meanCells:a.reduce((s,x)=>s+x.b.n,0)/a.length,rows}));