// Independent CPU research: modeled anisotropic sampling and exact-cell moments, no native calls.
function footage(){
let seed=493017;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32}
const V=(x,y)=>[x,y],dot=(a,b)=>a[0]*b[0]+a[1]*b[1],norm=a=>Math.hypot(...a),rot=(p,t)=>[Math.cos(t)*p[0]-Math.sin(t)*p[1],Math.sin(t)*p[0]+Math.cos(t)*p[1]],scale=(p,s)=>p.map(x=>x*s),det=(a,b)=>a[0]*b[1]-a[1]*b[0];
function sv(a,b){let aa=dot(a,a),bb=dot(b,b),c=dot(a,b),hi=(aa+bb+Math.hypot(aa-bb,2*c))/2,lo=hi>0?det(a,b)**2/hi:0;return [hi,lo]}
function source(a,b,A=16){let x=dot(a,a),y=dot(b,b);return Math.max(Math.min(x,y),Math.max(x,y)/(A*A))}
function exact(a,b,A=16){let [hi,lo]=sv(a,b);return Math.max(lo,hi/(A*A))}
function lower(a,b,A=16){let aa=dot(a,a),bb=dot(b,b),c=Math.abs(dot(a,b)),u=Math.min(aa+bb,Math.max(aa,bb)+c),l=Math.max(Math.max(aa,bb),(aa+bb)/2+c);return u>0?Math.max(det(a,b)**2/u,l/(A*A)):0}
function mip(f,d=4096,m=12){return Math.max(0,Math.min(m,Math.floor(Math.log2(Math.sqrt(f)*d))))}
function make(kind){let major=2**(-3+rnd()*11)/4096,aspect=kind==="ordinary"?2**(2*rnd()):kind==="aligned"?2**(6*rnd()):kind==="rotated"?2**(3+4*rnd()):kind==="rank1"?2**(10+20*rnd()):2**(3*rnd()),minor=major/aspect,t=rnd()*Math.PI,phi=kind==="aligned"?0:rnd()*Math.PI;
if(kind==="shear"){let a=major*(.1+rnd()),b=major*(.1+rnd()),c=minor*.1;return [rot([a,0],t),rot([b,c],t)]}
return [rot([major*Math.cos(phi),minor*Math.sin(phi)],t),rot([-major*Math.sin(phi),minor*Math.cos(phi)],t)]}
let rows=[],controls={count:0,lowerViolations:0,maxFiner:0,maxSourceCoarse:0,minSourceDelta:0,lowerRatioMin:1,roundingOvershoots:0,f32MaxRatio:0,f32PaddedViolations:0,rectConservativeViolations:0,sourceCoarseCases:0};
const f=Math.fround,fa=(a,b)=>f(f(a)+f(b)),fm=(a,b)=>f(f(a)*f(b)),fd=(a,b)=>f(f(a)/f(b));
function lower32(a,b,A){a=a.map(f);b=b.map(f);let aa=fa(fm(a[0],a[0]),fm(a[1],a[1])),bb=fa(fm(b[0],b[0]),fm(b[1],b[1])),c=Math.abs(fa(fm(a[0],b[0]),fm(a[1],b[1]))),u=Math.min(fa(aa,bb),fa(Math.max(aa,bb),c)),l=Math.max(Math.max(aa,bb),fa(fm(fa(aa,bb),.5),c)),d=fa(fm(a[0],b[1]),-fm(a[1],b[0]));return u>0?Math.max(fd(fm(d,d),u),fd(l,A*A)):0}
for(let kind of ["ordinary","aligned","rotated","shear","rank1"]){for(let [w,h] of [[4096,4096],[4096,1024],[1024,4096]])for(let A of [1,4,8,16]){
let q={kind,w,h,A,n:0,nativeCoarser:0,nativeFiner:0,svCoarser:0,svFiner:0,lbCoarser:0,lbFiner:0,deltaLod:0,lbDeltaLod:0,qualityExtra:0,qualityLess:0,bytesNative:0,bytesSV:0,bytesLB:0,meanNativeGap:0,maxNativeGap:-99};
for(let i=0;i<3000;i++){let [a,b]=make(kind),m=Math.min(w,h),tx=[a[0]*w,a[1]*h],ty=[b[0]*w,b[1]*h],E=exact(tx,ty,A),S=source(a,b,16),G=exact(a,b,A),L=lower(a,b,A),e=mip(E,1),s=mip(S,m),g=mip(G,m),l=mip(L,m);
q.n++;q.nativeCoarser+=s>e;q.nativeFiner+=s<e;q.svCoarser+=g>e;q.svFiner+=g<e;q.lbCoarser+=l>e;q.lbFiner+=l<e;q.deltaLod+=g-s;q.lbDeltaLod+=l-s;q.qualityExtra+=l<s;q.qualityLess+=l>s;q.bytesNative+=4**(-s);q.bytesSV+=4**(-g);q.bytesLB+=4**(-l);q.meanNativeGap+=Math.log2(Math.sqrt(S*m*m/E));q.maxNativeGap=Math.max(q.maxNativeGap,Math.log2(Math.sqrt(S*m*m/E)));
controls.count++;controls.rectConservativeViolations+=G*m*m>E*(1+1e-12);controls.lowerViolations+=L>G*(1+1e-12);controls.lowerRatioMin=Math.min(controls.lowerRatioMin,L/G);controls.maxFiner=Math.max(controls.maxFiner,Math.log2(Math.sqrt(G/L)));controls.maxSourceCoarse=Math.max(controls.maxSourceCoarse,Math.log2(Math.sqrt(S/(exact(a,b,16)))));controls.minSourceDelta=Math.min(controls.minSourceDelta,Math.log2(Math.sqrt(S/exact(a,b,16))));controls.sourceCoarseCases+=s>e;
let af=a.map(f),bf=b.map(f),ef=exact(af,bf,A),lf=lower32(af,bf,A);controls.roundingOvershoots+=lf>ef;controls.f32MaxRatio=Math.max(controls.f32MaxRatio,lf/ef);controls.f32PaddedViolations+=lf*(1-2**-20)>ef;
}rows.push(q)}}
return{rows,controls};}
function moments(){
let seed=821407;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32}
const clamp=(x,a,b)=>Math.min(b,Math.max(a,x)),dot=(a,b)=>a[0]*b[0]+a[1]*b[1];
function P(u,A,c,x,y){let d=1+c[0]*x+c[1]*y;return [u[0]+(A[0][0]*x+A[0][1]*y)/d,u[1]+(A[1][0]*x+A[1][1]*y)/d]}
function bilinear(v,p,B=0){let [x,y]=p;if(B){x=Math.round(x*2**B)/2**B;y=Math.round(y*2**B)/2**B}return (1-x)*(1-y)*v[0]+x*(1-y)*v[1]+(1-x)*y*v[2]+x*y*v[3]}
function mean(A,c){let [a,b]=A,[p,q]=c;return -(a*p+b*q)/12-a*(p**3/80+3*p*q*q/144)-b*(q**3/80+3*q*p*p/144)}
function second(A,B,c){let [a,b]=A,[d,e]=B,[p,q]=c;return (a*d+b*e)/12+3*(a*d*(p*p/80+q*q/144)+b*e*(q*q/80+p*p/144)+(a*e+b*d)*2*p*q/144)}
function geom(u,A,c){let rho=(Math.abs(c[0])+Math.abs(c[1]))/2,M=A.map(r=>(Math.abs(r[0])+Math.abs(r[1]))/2),corn=[];for(let x of [-.5,.5])for(let y of [-.5,.5])corn.push(P(u,A,c,x,y));let inside=rho<1&&corn.every(p=>p.every(q=>q>=0&&q<=1)),tight=inside&&corn.every(p=>p.every(q=>q>=.002&&q<=.998)),simple=rho<1&&M.every((m,i)=>m/(1-rho)<=Math.min(u[i],1-u[i]));
let dm=A.map(a=>mean(a,c)),m=u.map((x,i)=>x+dm[i]),s=second(A[0],A[1],c),cov=s-dm[0]*dm[1],margin=m.map(x=>Math.min(x,1-x)),du=margin[0]*.5;if(du>0&&Math.abs(cov/du)>.95*margin[1])du=.95*margin[0];let dv=du>0?cov/du:0,feasible=margin.every(x=>x>=0)&&du>0&&Math.abs(dv)<=.95*margin[1],
bound=M.reduce((s,m)=>s+m*rho**5/(1-rho*rho),0)+2*M[0]*M[1]*rho**4*(5-3*rho*rho)/(1-rho*rho)**2;
return{rho,M,inside,tight,simple,dm,m,cov,du,dv,feasible,bound}}
function two(v,g,B){if(Math.abs(g.cov)<1e-16)return bilinear(v,g.m,B);let a=[g.m[0]+g.du,g.m[1]+g.dv],b=[g.m[0]-g.du,g.m[1]-g.dv];return .5*(bilinear(v,a,B)+bilinear(v,b,B))}
function gauss2(v,u,A,c,B){let s=0,t=1/Math.sqrt(12);for(let x of [-t,t])for(let y of [-t,t])s+=bilinear(v,P(u,A,c,x,y),B);return s/4}
// 16 Gauss Legendre nodes on [-1/2,1/2], independent reference (32-panel midpoint secondary)
const gn=[.09501250983763744,.2816035507792589,.4580167776572274,.6178762444026438,.755404408355003,.8656312023878318,.9445750230732326,.9894009349916499],gw=[.1894506104550685,.1826034150449236,.16915651939500254,.14959598881657673,.12462897125553387,.09515851168249278,.06225352393864789,.027152459411754095];let nodes=[];for(let i=0;i<8;i++)for(let sign of [-1,1])nodes.push([sign*gn[i]/2,gw[i]/2]);
function ref(v,u,A,c){let s=0;for(let [x,w] of nodes)for(let [y,z] of nodes)s+=w*z*bilinear(v,P(u,A,c,x,y));return s}
function Afrom(maj,min,t,p){let ca=Math.cos(t),sa=Math.sin(t),cp=Math.cos(p),sp=Math.sin(p);return [[ca*maj*cp-sa*min*sp,-ca*maj*sp-sa*min*cp],[sa*maj*cp+ca*min*sp,-sa*maj*sp+ca*min*cp]]}
let out=[],ctrl={tested:0,inside:0,feasibleFail:0,boundViolations:0,affineMax:0,quantBoundViolations:0,quantMax:0,convergenceMax:0};
for(let rho of [0,.02,.1,.2,.35,.5])for(let family of ["small","shear","ordinary","large"]){let R={rho,family,n:0,inside:0,simple:0,guard:0,one:0,two:0,feasibleFail:0,methods:{}};for(let k of ["center","twoMajor","twoDiag","gauss4","moment2","center8","twoMajor8","twoDiag8","gauss4_8","moment2_8","adaptive"])R.methods[k]={sq:0,mae:0,max:0,n:0};
for(let i=0;i<4000;i++){let maj=family==="small"?.05+.45*rnd():family==="large"?.7+3*rnd():family==="shear"?.1+1.2*rnd():.1+.9*rnd(),minor=family==="shear"?maj*(.02+.15*rnd()):maj*(.4+.6*rnd()),A=Afrom(maj,minor,rnd()*Math.PI,rnd()*Math.PI),u=[rnd(),rnd()],r=rnd(),c=[rho*2*r*(rnd()<.5?-1:1),rho*2*(1-r)*(rnd()<.5?-1:1)],g=geom(u,A,c),v=Array.from({length:4},()=>rnd());R.n++;ctrl.tested++;
if(!g.inside)continue;R.inside++;ctrl.inside++;R.simple+=g.simple;if(!g.feasible){R.feasibleFail++;ctrl.feasibleFail++;continue}
let ex=ref(v,u,A,c),m=two(v,g,0),m8=two(v,g,8),bound=g.bound;
if(Math.abs(m-ex)>bound+2e-13)ctrl.boundViolations++;if(rho===0)ctrl.affineMax=Math.max(ctrl.affineMax,Math.abs(m-ex));if(Math.abs(m8-ex)>bound+1/256+2e-13)ctrl.quantBoundViolations++;ctrl.quantMax=Math.max(ctrl.quantMax,Math.abs(m8-ex));
if(i%141===0){let s=0;for(let x=0;x<96;x++)for(let y=0;y<96;y++)s+=bilinear(v,P(u,A,c,(x+.5)/96-.5,(y+.5)/96-.5));ctrl.convergenceMax=Math.max(ctrl.convergenceMax,Math.abs(s/96**2-ex))}
let aa=dot([A[0][0],A[1][0]],[A[0][0],A[1][0]]),bb=dot([A[0][1],A[1][1]],[A[0][1],A[1][1]]),off=A[0][0]*A[0][1]+A[1][0]*A[1][1],theta=.5*Math.atan2(2*off,aa-bb),t=1/Math.sqrt(12);
function twod(x,y,B=0){return .5*(bilinear(v,P(u,A,c,x,y),B)+bilinear(v,P(u,A,c,-x,-y),B))}
let major=twod(t*Math.cos(theta),t*Math.sin(theta)),diag=twod(t,t),major8=twod(t*Math.cos(theta),t*Math.sin(theta),8),diag8=twod(t,t,8);
let adv=bilinear(v,u,8),budget=.0015; // ideal value bound, ignore phase modeled separately
if(g.tight&&bound<=budget){R.guard++;if(bound+2*Math.abs(g.cov)<=budget){R.one++;adv=bilinear(v,g.m,8)}else{R.two++;adv=m8}}
for(let [k,z] of Object.entries({center:bilinear(v,u),twoMajor:major,twoDiag:diag,gauss4:gauss2(v,u,A,c),moment2:m,center8:bilinear(v,u,8),twoMajor8:major8,twoDiag8:diag8,gauss4_8:gauss2(v,u,A,c,8),moment2_8:m8,adaptive:adv})){let e=Math.abs(z-ex),s=R.methods[k];s.n++;s.sq+=e*e;s.mae+=e;s.max=Math.max(s.max,e)}
}
for(let S of Object.values(R.methods))if(S.n){S.rmse=Math.sqrt(S.sq/S.n);S.mean=S.mae/S.n}out.push(R)}
return{out,ctrl};}
function projective(){
let seed=83184;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32}
let f=Math.fround,fa=(a,b)=>f(f(a)+f(b)),fm=(a,b)=>f(f(a)*f(b)),fd=(a,b)=>f(f(a)/f(b)),norm=a=>Math.hypot(...a),err=(a,b)=>norm(a.map((x,i)=>x-b[i]))/Math.max(1e-30,norm(b));
let rows=[];for(let domain of ["unit","tile1000","tile1e6"])for(let rho of [.02,.2,.5]){let s={domain,rho,n:0,raw:0,num:0,rescaled:0,rawMax:0,numMax:0,rescaledMax:0,zeroDeriv:0,rebase:0,rebaseMax:0};
for(let i=0;i<30000;i++){let w=2**(-10+20*rnd()),r=rnd(),c=[rho*2*r*(rnd()<.5?-1:1),rho*2*(1-r)*(rnd()<.5?-1:1)],scale=2**(-17+13*rnd()),A=[(rnd()*2-1)*scale,(rnd()*2-1)*scale],B=[(rnd()*2-1)*scale,(rnd()*2-1)*scale],mag=domain==="unit"?1:domain==="tile1000"?1e3:1e6,U=[(rnd()-.5)*mag,(rnd()-.5)*mag],origin=U.map(Math.floor),dir=rnd()<.5?-1:1,ww=w*(1+dir*c[0]);if(ww<=0)continue;
let current=U.map(f),neighbor=U.map((x,j)=>f(x+dir*A[j]/(1+dir*c[0]))),w0=f(w),w1=f(ww),dw=dir*fa(w1,-w0),raw=current.map((x,j)=>dir*fa(neighbor[j],-x)),num=current.map((u,j)=>fd(fa(dir*fa(fm(neighbor[j],w1),-fm(u,w0)),-fm(u,dw)),w0)),rescaled=raw.map(x=>fm(x,fd(w1,w0)));
// rebased UV as authored *before* binary32 interpolation; not recoverable by subtracting from rounded UV
let currLocal=U.map((x,j)=>f(x-origin[j])),nextLocal=U.map((x,j)=>f(x-origin[j]+dir*A[j]/(1+dir*c[0]))),rebased=currLocal.map((x,j)=>fm(dir*fa(nextLocal[j],-x),fd(w1,w0)));
s.n++;s.zeroDeriv+=norm(raw)===0;for(let [k,D] of [["raw",raw],["num",num],["rescaled",rescaled],["rebase",rebased]]){let e=err(D,A);s[k]+=e;s[k+"Max"]=Math.max(s[k+"Max"],e)}}for(let k of ["raw","num","rescaled","rebase"])s[k+"Mean"]=s[k]/s.n;rows.push(s)}
return rows;}
function filtering(){
let seed=121093;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32}
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),N=64,pi=Math.PI;
function P(u,A,c,x,y){let d=1+c[0]*x+c[1]*y;return [u[0]+(A[0][0]*x+A[0][1]*y)/d,u[1]+(A[1][0]*x+A[1][1]*y)/d]}
function mean(A,c){let [a,b]=A,[p,q]=c;return -(a*p+b*q)/12-a*(p**3/80+3*p*q*q/144)-b*(q**3/80+3*q*p*p/144)}
function second(A,B,c){let [a,b]=A,[d,e]=B,[p,q]=c;return (a*d+b*e)/12+3*(a*d*(p*p/80+q*q/144)+b*e*(q*q/80+p*p/144)+(a*e+b*d)*2*p*q/144)}
function make(kind){let m=Float64Array.from({length:N*N},(_,i)=>{let x=i%N,y=i/N|0;switch(kind){case"checker":return ((x>>1)+(y>>1))%2;case"stripes":return .5+.45*Math.sin(2*pi*(x+.43*y)/5);case"diagonal":return .5+.45*Math.sin(2*pi*(x-y)/7);case"ramp":return .5+.3*Math.sin(2*pi*x/N)+.15*Math.cos(2*pi*y/N);case"random":return rnd();default:return .1+.9*(Math.sin(2*pi*x/9)*Math.sin(2*pi*y/11)>.4)}});
let levels=[{m,n:N}],n=N;while(n>1){let h=n/2,Z=new Float64Array(h*h);for(let j=0;j<h;j++)for(let i=0;i<h;i++)Z[j*h+i]=(m[2*j*n+2*i]+m[2*j*n+2*i+1]+m[(2*j+1)*n+2*i]+m[(2*j+1)*n+2*i+1])/4;m=Z;n=h;levels.push({m,n})}return levels}
function sample(M,u,l){let n=M.n,m=M.m,x=u[0]/2**l-.5,y=u[1]/2**l-.5,i=Math.floor(x),j=Math.floor(y),a=x-i,b=y-j,W=(x)=>(x%n+n)%n,z=m[W(j)*n+W(i)],q=m[W(j)*n+W(i+1)],r=m[W(j+1)*n+W(i)],s=m[W(j+1)*n+W(i+1)];return (1-b)*((1-a)*z+a*q)+b*((1-a)*r+a*s)}
function tri(M,u,l){l=clamp(l,0,M.length-1);let j=Math.floor(l),t=l-j;return (1-t)*sample(M[j],u,j)+t*sample(M[Math.min(j+1,M.length-1)],u,j+1)}
function eig(xx,yy,xy){let hi=(xx+yy+Math.hypot(xx-yy,2*xy))/2,lo=Math.max(0,(xx+yy-Math.hypot(xx-yy,2*xy))/2),t=.5*Math.atan2(2*xy,xx-yy);return{major:Math.sqrt(hi),minor:Math.sqrt(lo),t,xx,yy,xy}}
function shape(A){return eig(A[0][0]**2+A[0][1]**2,A[1][0]**2+A[1][1]**2,A[0][0]*A[1][0]+A[0][1]*A[1][1])}
function approx(u,A,c){let dm=A.map(a=>mean(a,c)),m=u.map((x,i)=>x+dm[i]),xx=12*(second(A[0],A[0],c)-dm[0]**2),yy=12*(second(A[1],A[1],c)-dm[1]**2),xy=12*(second(A[0],A[1],c)-dm[0]*dm[1]);return {m,...eig(xx,yy,xy)}}
function line(M,u,K,Amax=16){let {major,minor,t}=K,lod=Math.log2(Math.max(1,minor,major/Amax)),q=Math.max(1,Math.min(Amax,Math.ceil(major/Math.max(1,minor,major/Amax)))),s=0;for(let i=0;i<q;i++){let z=(i+.5)/q-.5,p=[u[0]+z*major*Math.cos(t),u[1]+z*major*Math.sin(t)];s+=tri(M,p,lod)}return s/q}
function basic(M,u,A){let a=Math.hypot(A[0][0],A[1][0]),b=Math.hypot(A[0][1],A[1][1]),k=a>=b?0:1;return line(M,u,{major:Math.max(a,b),minor:Math.min(a,b),t:Math.atan2(A[1][k],A[0][k])})}
function ewa(M,u,K){let {major,minor,t}=K,lo=Math.max(1,minor,major/16),l=Math.max(0,Math.floor(Math.log2(lo)));l=Math.min(l,M.length-1);let d=2**l,uu=u.map(x=>x/d),a=Math.max(.7,major/(2*d)),b=Math.max(.7,minor/(2*d)),ca=Math.cos(t),sa=Math.sin(t),rx=Math.hypot(a*ca,b*sa),ry=Math.hypot(a*sa,b*ca),S=0,W=0,n=M[l].n,m=M[l].m;
for(let j=Math.floor(uu[1]-ry-.5);j<=Math.ceil(uu[1]+ry-.5);j++)for(let i=Math.floor(uu[0]-rx-.5);i<=Math.ceil(uu[0]+rx-.5);i++){let dx=i+.5-uu[0],dy=j+.5-uu[1],q=((ca*dx+sa*dy)/a)**2+((-sa*dx+ca*dy)/b)**2;if(q>=1)continue;let w=Math.exp(-2*q)-Math.exp(-2),v=m[((j%n+n)%n)*n+(i%n+n)%n];S+=w*v;W+=w}return W>0?S/W:tri(M,u,l)}
function ewaHQ(M,u,K){let {major,minor,t}=K,ca=Math.cos(t),sa=Math.sin(t),a=major/Math.sqrt(12),b=minor/Math.sqrt(12),nodes=[-2.8569700138728056,-1.355626179974266,0,1.355626179974266,2.8569700138728056],weights=[.0112574113277207,.2220759220056126,.5333333333333333,.2220759220056126,.0112574113277207],S=0;for(let i=0;i<5;i++)for(let j=0;j<5;j++){let x=nodes[i]*a,y=nodes[j]*b;S+=weights[i]*weights[j]*sample(M[0],[u[0]+ca*x-sa*y,u[1]+sa*x+ca*y],0)}return S}
function gauss4x(M,u,A,c){let gn=[-.4305681557970263,-.1699905217924281,.1699905217924281,.4305681557970263],gw=[.1739274225687269,.3260725774312731,.3260725774312731,.1739274225687269],s=0;for(let i=0;i<4;i++)for(let j=0;j<4;j++)s+=gw[i]*gw[j]*sample(M[0],P(u,A,c,gn[i],gn[j]),0);return s}
function exact(M,u,A,c,Ns=48){let s=0;for(let i=0;i<Ns;i++)for(let j=0;j<Ns;j++)s+=sample(M[0],P(u,A,c,(i+.5)/Ns-.5,(j+.5)/Ns-.5),0);return s/Ns**2}
function Afrom(maj,min,t,p){let ca=Math.cos(t),sa=Math.sin(t),cp=Math.cos(p),sp=Math.sin(p);return [[ca*maj*cp-sa*min*sp,-ca*maj*sp-sa*min*cp],[sa*maj*cp+ca*min*sp,-sa*maj*sp+ca*min*cp]]}
let rows=[],ctrl={n:0,convergence:0};for(let kind of ["checker","stripes","diagonal","ramp","random","flecks"]){let M=make(kind);for(let rho of [0,.05,.2,.4])for(let family of ["small","shear","minify"]){let S={kind,rho,family,n:0,inside:0,admitted:0,methods:{}};for(let k of ["center","iso","column","svd","svdSecant","momentAware","ewa","ewaMoment","ewaHQ","ewaHQMoment","gauss16"])S.methods[k]={s:0,max:0,reg:0};for(let i=0;i<256;i++){let maj=family==="small"?.1+.9*rnd():family==="shear"?.8+12*rnd():2+20*rnd(),min=family==="shear"?maj/(4+28*rnd()):maj*(.4+.6*rnd()),A=Afrom(maj,min,rnd()*pi,rnd()*pi),u=[rnd()*N,rnd()*N],r=rnd(),c=[2*rho*r*(rnd()<.5?-1:1),2*rho*(1-r)*(rnd()<.5?-1:1)],sh=shape(A),K=approx(u,A,c),sec=A.map(a=>a.map((x,j)=>x/(1+c[j]))),ex=exact(M,u,A,c);
if(i%61===0)ctrl.convergence=Math.max(ctrl.convergence,Math.abs(ex-exact(M,u,A,c,96)));
let base=line(M,u,sh),z={center:sample(M[0],u,0),iso:tri(M,u,Math.log2(Math.max(1,Math.hypot(A[0][0],A[1][0]),Math.hypot(A[0][1],A[1][1])))),column:basic(M,u,A),svd:base,svdSecant:line(M,u,shape(sec)),momentAware:line(M,K.m,K),ewa:ewa(M,u,sh),ewaMoment:ewa(M,K.m,K),ewaHQ:ewaHQ(M,u,sh),ewaHQMoment:ewaHQ(M,K.m,K),gauss16:gauss4x(M,u,A,c)};
let e=Math.abs(base-ex);S.n++;ctrl.n++;for(let [k,v] of Object.entries(z)){let x=Math.abs(v-ex),q=S.methods[k];q.s+=x*x;q.max=Math.max(q.max,x);q.reg+=x>e+1e-7}}
for(let q of Object.values(S.methods))q.rmse=Math.sqrt(q.s/S.n);rows.push(S)}}
return{rows,ctrl};}
console.log(JSON.stringify({footprint:footage(),moments:moments(),projective:projective(),filtering:filtering()},null,2));