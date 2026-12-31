// Original synthetic procedural sinusoid filter: analytic local affine average.
// Run node benchmark.js. No engine or GPU data. All phases in radians.
const PI=Math.PI;
function rng(seed){return ()=>{seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296}}
function sinc(x){return Math.abs(x)<1e-4?1-x*x/6+x*x*x*x/120:Math.sin(x)/x}
// Phase on a normalized pixel [-1/2,1/2]^2. Coefficients include footprint Jacobian.
function phase(p,u,v){let [c,x,y,a,b,d]=p;return c+x*u+y*v+(a*u*u+2*b*u*v+d*v*v)/2}
function point(p,n){let s=0;for(let i=0;i<n;i++)for(let j=0;j<n;j++)s+=Math.cos(phase(p,(i+.5)/n-.5,(j+.5)/n-.5));return s/(n*n)}
function local(p,n){let s=0;for(let i=0;i<n;i++)for(let j=0;j<n;j++){let u=(i+.5)/n-.5,v=(j+.5)/n-.5;let gx=p[1]+p[3]*u+p[4]*v,gy=p[2]+p[4]*u+p[5]*v;s+=Math.cos(phase(p,u,v))*sinc(gx/(2*n))*sinc(gy/(2*n))}return s/(n*n)}
// |cos(A+R)-cos(A)|<=|R|; average absolute bound <=
// (|a|+|d|)/(24*n^2)+|b|/(16*n^2), since E[u^2]=1/(12*n²), E|uv|=1/(16*n²).
function bound(p,n){return (Math.abs(p[3])+Math.abs(p[5]))/(24*n*n)+Math.abs(p[4])/(16*n*n)}
// Independent high-resolution product Gauss-Legendre reference formed numerically.
function gauss(n){let q=[];for(let i=1;i<=Math.ceil(n/2);i++){let z=Math.cos(PI*(i-.25)/(n+.5)),d;for(let k=0;k<30;k++){let p=1,m=0;for(let j=1;j<=n;j++){let t=m;m=p;p=((2*j-1)*z*m-(j-1)*t)/j}d=n*(z*p-m)/(z*z-1);let nz=z-p/d;if(Math.abs(nz-z)<1e-15){z=nz;break}z=nz}let w=1/((1-z*z)*d*d);q.push([-z/2,w]);if(i<=Math.floor(n/2))q.push([z/2,w])}return q}
const g4=gauss(4),g64=gauss(64),g96=gauss(96);
function ref(p,g){let s=0;for(const [x,wx] of g)for(const [y,wy] of g)s+=wx*wy*Math.cos(phase(p,x,y));return s}
function make(r,f){let angle=2*PI*r(),freq=[2,12,32,64,90][f%5]*(.7+.6*r());let curv=[0,.8,4,16,48][Math.floor(f/5)];return [2*PI*r(),freq*Math.cos(angle),freq*Math.sin(angle),curv*(2*r()-1),curv*(2*r()-1),curv*(2*r()-1)]}
function trial(seed){let r=rng(seed),rows=[],maxRef=0,viol=0,maxExact=0;for(let f=0;f<25;f++){let sq=[0,0,0,0,0],mx=[0,0,0,0,0],sumB=0;let n=48;for(let j=0;j<n;j++){let p=make(r,f),truth=ref(p,g96),truth2=ref(p,g64);maxRef=Math.max(maxRef,Math.abs(truth-truth2));let a=point(p,4),b=local(p,4),c=local(p,2),d=local(p,1);let es=[a,b,c,d,ref(p,g4)].map(x=>Math.abs(x-truth));for(let k=0;k<5;k++){sq[k]+=es[k]*es[k];mx[k]=Math.max(mx[k],es[k])}let lim=bound(p,4);sumB+=lim;for(let k of [1,2,3])if(es[k]>bound(p,[0,4,2,1][k])+2e-12)viol++;if(f<5)maxExact=Math.max(maxExact,Math.abs(d-truth));}rows.push({family:f,n,rms:sq.map(x=>Math.sqrt(x/n)),max:mx,meanBound:sumB/n})}return {seed,rows,maxRef,viol,maxExact}}

// Moving pixel relative to a fixed quadratic phase field. Independent path seed.
function translate(p,u,v){return [phase(p,u,v),p[1]+p[3]*u+p[4]*v,p[2]+p[4]*u+p[5]*v,p[3],p[4],p[5]]}
const r=rng(491742),rows=[];for(let c=0;c<5;c++){let sq=[0,0,0,0],tsq=[0,0,0,0],mx=[0,0,0,0],n=0,tn=0,maxRef=0;for(let j=0;j<40;j++){let p=make(r,c*5+j%5),ang=r()*2*PI,step=.015+.085*r(),prev=null,pr=null;for(let frame=0;frame<32;frame++){let q=translate(p,frame*step*Math.cos(ang),frame*step*Math.sin(ang)),truth=ref(q,g96);maxRef=Math.max(maxRef,Math.abs(truth-ref(q,g64)));let ev=[point(q,4),ref(q,g4),local(q,2),local(q,4)];n++;for(let k=0;k<4;k++){let e=ev[k]-truth;sq[k]+=e*e;mx[k]=Math.max(mx[k],Math.abs(e));if(prev){let d=ev[k]-prev[k]-(truth-pr);tsq[k]+=d*d;}}if(prev)tn++;prev=ev;pr=truth;}}rows.push({curvature:[0,.8,4,16,48][c],n,tn,maxRef,rms:sq.map(x=>Math.sqrt(x/n)),temporal:tsq.map(x=>Math.sqrt(x/tn)),max:mx})}console.log(JSON.stringify(rows,null,2));
