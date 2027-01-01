function run(){
let rrseed=43873521,R=()=>((rrseed=Math.imul(rrseed,1664525)+1013904223>>>0)/4294967296);
const X=[-2.930637420257244,-1.981656756695843,-1.157193712446780,-.381186990207322,.381186990207322,1.157193712446780,1.981656756695843,2.930637420257244];
const W=[.0001996040722113676,.017077983007413475,.20780232581489188,.6611470125582413,.6611470125582413,.20780232581489188,.017077983007413475,.0001996040722113676].map(w=>w/Math.sqrt(Math.PI));
const add=(a,b)=>[a[0]+b[0],a[1]+b[1]],mul=(a,b)=>[a[0]*b[0]-a[1]*b[1],a[0]*b[1]+a[1]*b[0]],sc=(a,s)=>[a[0]*s,a[1]*s],norm=a=>Math.hypot(...a);
const pow=(z,m)=>{let a=[1,0];for(let i=0;i<m;i++)a=mul(a,z);return a};
const peak=m=>m?Math.pow(m/Math.E,m/2):1;
const stamp=(x,y,m)=>sc(pow([x,y],m),Math.exp(-.5*(x*x+y*y))/peak(m));
function setup(x,y,a,b,c){let ds=a*c-b*b;if(a<0||c<0||ds<-1e-12*Math.max(1,a*c))return null;ds=Math.max(0,ds);let d=1+a+c+ds,muX=((1+c)*x-b*y)/d,muY=((1+a)*y-b*x)/d;
let vx=(a+ds)/d,vy=(c+ds)/d,cv=b/d;
return {mx:muX,my:muY,vx,vy,cv,amp:Math.exp(-.5*(x*muX+y*muY))/Math.sqrt(d)}}
function exact(x,y,a,b,c,m){let s=setup(x,y,a,b,c),z=[s.mx,s.my],k=[s.vx-s.vy,2*s.cv],U=[1,0],V=z;if(m===0)return sc(U,s.amp);
for(let j=2;j<=m;j++){let T=add(mul(z,V),sc(mul(k,U),j-1));U=V;V=T}return sc(V,s.amp/peak(m))}
function iso(x,y,a,m){let q=1/(1+a);return sc(stamp(x*Math.sqrt(q),y*Math.sqrt(q),m),Math.pow(q,1+m/2))}
function chol(a,b,c){let l=Math.sqrt(Math.max(0,a)),m=l?b/l:0,n=Math.sqrt(Math.max(0,c-m*m));return [l,m,n]}
function quadrature(x,y,a,b,c,m,conditioned,clip=false){let s=conditioned?setup(x,y,a,b,c):{mx:x,my:y,vx:a,vy:c,cv:b,amp:1},[l,n,p]=chol(s.vx,s.cv,s.vy),v=[0,0];
for(let i=0;i<8;i++)for(let j=0;j<8;j++){let u=s.mx+Math.SQRT2*l*X[i],w=s.my+Math.SQRT2*(n*X[i]+p*X[j]),z=conditioned?sc(pow([u,w],m),1/peak(m)):stamp(u,w,m);if(clip&&(Math.abs(u)>1||Math.abs(w)>1))z=[0,0];v=add(v,sc(z,W[i]*W[j]*s.amp))}
return v}
let rows={},data=[];for(let family of ["isotropic","anisotropic rotated","near delta","wide footprint","rank1"]){for(let t=0;t<1200;t++){let m=t%13,x=(R()*2-1)*Math.sqrt(m+1)*3,y=(R()*2-1)*Math.sqrt(m+1)*3,r=R()*Math.PI,A=10**(R()*3-2),B=A;
if(family==="anisotropic rotated")B=A*10**(R()*2);
if(family==="near delta"){A=1e-12*R();B=1e-9*R();}
if(family==="wide footprint"){A=10+R()*100;B=10+R()*100;}
if(family==="rank1"){A=3*R();B=0;}
let a=A*Math.cos(r)**2+B*Math.sin(r)**2,c=A*Math.sin(r)**2+B*Math.cos(r)**2,b=(A-B)*Math.cos(r)*Math.sin(r);data.push([family,x,y,a,b,c,m])}}
for(let [f,x,y,a,b,c,m] of data){let t=rows[f]??={n:0,maxExact:0,sq8:0,sqIso:0,maxIso:0,exactErrOver1e10:0};let p=exact(x,y,a,b,c,m),q=quadrature(x,y,a,b,c,m,true),naive=quadrature(x,y,a,b,c,m,false),is=iso(x,y,(a+c)/2,m),e=norm(add(p,sc(q,-1))),e8=norm(add(naive,sc(q,-1))),ei=norm(add(is,sc(q,-1)));t.n++;t.maxExact=Math.max(t.maxExact,e);t.sq8+=e8*e8;t.sqIso+=ei*ei;t.maxIso=Math.max(t.maxIso,ei);t.exactErrOver1e10+=+(e>1e-10)}
for(let t of Object.values(rows)){t.rmsOrdinaryGH8=Math.sqrt(t.sq8/t.n);t.rmsIsotropicShortcut=Math.sqrt(t.sqIso/t.n);delete t.sq8;delete t.sqIso}
function integral(x,y,a,b,c,m,N,clip=false){let [l,n,p]=chol(a,b,c),step=18/N,z=[0,0],w=[];for(let i=0;i<N;i++){let t=-9+(i+.5)*step;w.push([t,Math.exp(-t*t/2)*step/Math.sqrt(2*Math.PI)])}for(let [t,wt] of w){if(p===0){let u=x+l*t,v=y+n*t;if(!clip||Math.abs(u)<=1&&Math.abs(v)<=1)z=add(z,sc(stamp(u,v,m),wt));continue}for(let [s,ws] of w){let u=x+l*t,v=y+n*t+p*s;if(!clip||Math.abs(u)<=1&&Math.abs(v)<=1)z=add(z,sc(stamp(u,v,m),wt*ws))}}return z}
let direct={};for(let [f,x,y,a,b,c,m] of data.filter((_,i)=>i%100===17)){let d=direct[f]??={n:0,maxFineError:0,maxCoarseFine:0},v=integral(x,y,a,b,c,m,360),u=integral(x,y,a,b,c,m,240),p=exact(x,y,a,b,c,m);d.n++;d.maxFineError=Math.max(d.maxFineError,norm(add(p,sc(v,-1))));d.maxCoarseFine=Math.max(d.maxCoarseFine,norm(add(v,sc(u,-1))))}
let controls={n:0,ordinaryGaussianMax:0,firstDerivativeMax:0};for(let [f,x,y,a,b,c] of data.filter((_,i)=>i%20===0)){let d=(1+a)*(1+c)-b*b,G=(u,v)=>Math.exp(-.5*((1+c)*u*u-2*b*u*v+(1+a)*v*v)/d)/Math.sqrt(d),h=1e-5,q=exact(x,y,a,b,c,0),p=exact(x,y,a,b,c,1),g=[-(G(x+h,y)-G(x-h,y))/(2*h)*Math.exp(.5),-(G(x,y+h)-G(x,y-h))/(2*h)*Math.exp(.5)];controls.n++;controls.ordinaryGaussianMax=Math.max(controls.ordinaryGaussianMax,norm(add(q,[-G(x,y),0])));controls.firstDerivativeMax=Math.max(controls.firstDerivativeMax,norm(add(p,sc(g,-1))))}
let clip={maxDifference:0,n:0};for(let t=0;t<100;t++){let x=R()*3-1.5,y=R()*3-1.5,m=t%5,a=.1+R(),b=0,c=a;let p=exact(x,y,a,b,c,m),q=quadrature(x,y,a,b,c,m,true,true);clip.maxDifference=Math.max(clip.maxDifference,norm(add(p,sc(q,-1))));clip.n++}
let base=[],fast=[];for(let t=0;t<8;t++){for(let mode of (t%2?[1,0]:[0,1])){let start=Date.now(),sum=0;for(let rep=0;rep<4;rep++)for(let [,x,y,a,b,c,m] of data){let p=mode?exact(x,y,a,b,c,m):quadrature(x,y,a,b,c,m,true);sum+=p[0]}(mode?fast:base).push(Date.now()-start);if(!Number.isFinite(sum))throw Error("finite")}}
base.sort((a,b)=>a-b);fast.sort((a,b)=>a-b);return {rows,direct,controls,clip,timing:{queriesPerRun:data.length*4,baselineMedianMs:(base[3]+base[4])/2,candidateMedianMs:(fast[3]+fast[4])/2}}
}
console.log(JSON.stringify(run(),null,2));