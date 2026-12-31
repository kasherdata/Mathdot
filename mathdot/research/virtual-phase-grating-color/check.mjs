// Independent virtual optical material model; purely mathematical scalar far-field renderer.
"use strict";
const PI=Math.PI,T=2*PI, SQ=Math.sqrt(Math.PI), clamp=(x,a,b)=>Math.max(a,Math.min(b,x)), exp=Math.exp;
function coeff(beta,M=22,phi=0){let a=[];let h=beta/2;let lead=1;
 for(let m=0;m<=M;m++){if(m)lead*=h/m;let t=lead,s=t;for(let j=1;j<120;j++){t*=-h*h/(j*(m+j));s+=t;if(Math.abs(t)<1e-18*Math.max(1,Math.abs(s)))break}a[m]=s}
 return Array.from({length:2*M+1},(_,i)=>{let m=i-M,abs=Math.abs(m),J=a[abs]*((m<0&&abs%2)?-1:1),angle=m*(PI/2+phi);return {m,re:J*Math.cos(angle),im:J*Math.sin(angle),J}})}
function tail(beta,M){let h=Math.abs(beta)/2,t=1;for(let m=1;m<=M+1;m++)t*=h/m;return 2*exp(h*h)*t/(1-h/(M+2));}
function direct(beta,rho,p,phi=0,N=720){let re=0,im=0,sum=0;for(let i=0;i<N;i++){let x=-8+16*(i+.5)/N,w=exp(-x*x/2),z=rho*x,b=beta*Math.cos(T*z+phi)-T*p*z;re+=w*Math.cos(b);im+=w*Math.sin(b);sum+=w;}return (re*re+im*im)/(sum*sum)}
function directEmitter(beta,rho,p,phi,tau,N=720,Q=49){let y=0,s=0;for(let j=0;j<(tau===0?1:Q);j++){let u=tau===0?0:-6+12*(j+.5)/Q,w=exp(-u*u/2);y+=w*direct(beta,rho,p+tau*u,phi,N);s+=w}return y/s;}
function closed(c,rho,p,tau=0,diagonal=false){let a=T*rho,a2=a*a,D=1+2*a2*tau*tau,inv=1/Math.sqrt(D),v=0,bound=0;
 for(let i=0;i<c.length;i++){const A=c[i];v+=A.J*A.J*exp(-a2*(p-A.m)**2/D)*inv;
  for(let j=i+1;j<c.length;j++){const B=c[j],overlap=exp(-a2*(A.m-B.m)**2/4),f=2*overlap*exp(-a2*(p-(A.m+B.m)/2)**2/D)*inv;
  bound+=f*Math.abs(A.J*B.J);if(!diagonal)v+=f*(A.re*B.re+A.im*B.im)}}return {I:v,bound,D}}
function mono(beta,rho,p,phi,tau,M=22){let c=coeff(beta,M,phi),A=closed(c,rho,p,tau),B=closed(c,rho,p,tau,true);return {I:A.I,diag:B.I,bound:A.bound,tail:tail(beta,M)}}
function witness(){let max=0,maxRefDiff=0,diagFail=0,admit=0,miss=0,neg=0,rows=[];
 for(const beta of [0,.6,2.8,5.4])for(const rho of [.18,.55,2.2,5])for(const tau of [0,.07,.31])for(const phi of [0,.71])for(const p of [.12,.87,1.43]){let r=mono(beta,rho,p,phi,tau),ref=directEmitter(beta,rho,p,phi,tau,720,49),e=Math.abs(r.I-ref),d=Math.abs(r.I-r.diag);max=Math.max(max,e);if(d>r.bound+1e-13)miss++;if(r.bound<=.001){admit++;if(d>.001+1e-13)diagFail++}if(r.I<-1e-14)neg++;
 if(e>2e-7){let strong=directEmitter(beta,rho,p,phi,tau,1440,241);maxRefDiff=Math.max(maxRefDiff,Math.abs(strong-ref));ref=strong;}
 rows.push({beta,rho,tau,phi,p,closed:r.I,direct:ref,diag:r.diag,bound:r.bound,tail:r.tail,err:Math.abs(r.I-ref)})}
 // For fixed beta, normalized 1D density in p: (a/sqrt(pi))*I; integral by Parseval.
 const energy=[];for(const beta of [0,2.8,5.4])for(const rho of [.18,.55,2.2,5])for(const tau of [0,.31]){let c=coeff(beta,22,.71),a=T*rho,E=0;for(let i=0;i<3600;i++){let p=-18+36*(i+.5)/3600;E+=closed(c,rho,p,tau).I*a/SQ*.01}energy.push({beta,rho,tau,E})}
 return {n:rows.length,maxInitialReferenceError:max,maxRefDiff,maxRefinedErr:Math.max(...rows.map(x=>x.err)),admit,diagFail,miss,neg,energy,rows}
}
// Wyman-Sloan-Shirley 2013 Eq. 4 analytic CIE fit (math implemented independently, not source code).
function xyz(w){let g=(m,l,r)=>exp(-.5*((w-m)/(w<m?l:r))**2);return [1.056*g(599.8,37.9,31)+.362*g(442,16,26.7)-.065*g(501.1,20.4,26.2),.821*g(568.8,46.9,40.5)+.286*g(530.9,16.3,31.1),1.217*g(437,11.8,36)+.681*g(459,26,13.8)]}
const cmf=Array.from({length:61},(_,i)=>{let lambda=380+6*i;return {lambda,xyz:xyz(lambda)}}),Ynorm=cmf.reduce((s,x)=>s+x.xyz[1],0);
let seed=8123;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),mul=(a,k)=>a.map(x=>x*k),add=(a,b)=>a.map((x,i)=>x+b[i]),unit=a=>mul(a,1/Math.hypot(...a)),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
function linrgb(c){let [x,y,z]=c;return [3.2406*x-1.5372*y-.4986*z,-.9689*x+1.8758*y+.0415*z,.0557*x-.2040*y+1.057*z]}
const cache=new Map();
function cachedCoeff(beta){let v=beta*512,k=Math.floor(v),t=v-k;for(let i of [k,k+1])if(!cache.has(i))cache.set(i,coeff(i/512,14,0));let a=cache.get(k),b=cache.get(k+1);return a.map((x,i)=>({m:x.m,J:x.J+(b[i].J-x.J)*t}));}
// Multi-period profile: cross terms bounded below 1e-12 in this visual domain.
function diagFast(c,rho,p,tau){let a=T*rho,a2=a*a,D=1+2*a2*tau*tau,s=0;for(let i=0;i<c.length;i++){let z=(p-c[i].m)**2*a2/D;if(z<42)s+=c[i].J*c[i].J*exp(-z)}return s/Math.sqrt(D);}
function waveColor(qx,qy,betaScale,lightStd,rho=2.2,rhoY=.5,step=1){let A=[0,0,0];const period=1350; // virtual wavelength-coordinate scale, no fabrication use
 for(let i=0;i<cmf.length;i+=step){const {lambda,xyz:W}=cmf[i],p=qx*period/lambda,py=qy*period/lambda,tau=lightStd*period/lambda,beta=betaScale*550/lambda,c=cachedCoeff(beta),a=T*rho,ay=T*rhoY,Dy=1+2*ay*ay*tau*tau;
 let ix=diagFast(c,rho,p,tau)*a/SQ,iy=exp(-ay*ay*py*py/Dy)*ay/(SQ*Math.sqrt(Dy)),I=ix*iy*(period/lambda)**2;
 for(let j=0;j<3;j++)A[j]+=W[j]*I*step/Ynorm;
 }return linrgb(A)}
// Strong incoherent delta-order baseline: same Bessel weights but infinitesimal spatial-order widths,
// broadened only by Gaussian emitter. Retains finite y-window modeled identically.
function orderColor(qx,qy,betaScale,lightStd,rhoY=.5,step=1){let A=[0,0,0],period=1350;for(let i=0;i<cmf.length;i+=step){const {lambda,xyz:W}=cmf[i],p=qx*period/lambda,py=qy*period/lambda,tau=Math.max(1e-6,lightStd*period/lambda),beta=betaScale*550/lambda,c=cachedCoeff(beta),ay=T*rhoY,Dy=1+2*ay*ay*tau*tau;let ix=0;
 for(const h of c){let z=(p-h.m)/tau;if(Math.abs(z)<8)ix+=h.J*h.J*exp(-z*z/2)/(Math.sqrt(2*PI)*tau)}
 let iy=exp(-ay*ay*py*py/Dy)*ay/(SQ*Math.sqrt(Dy)),I=ix*iy*(period/lambda)**2;for(let j=0;j<3;j++)A[j]+=W[j]*I*step/Ynorm;}return linrgb(A)}
function ggx(N,L,V,Tg,Bg){let H=unit(add(L,V)),ci=Math.max(1e-6,dot(N,L)),co=Math.max(1e-6,dot(N,V)),cos=Math.max(1e-6,dot(N,H)),ax=.12,ay=.32,x=dot(Tg,H)/ax,y=dot(Bg,H)/ay,d=1/(PI*ax*ay*(x*x+y*y+cos*cos)**2);let l=v=>{let c=Math.max(1e-6,dot(N,v)),a=dot(Tg,v)*ax,b=dot(Bg,v)*ay;return (-1+Math.sqrt(1+(a*a+b*b)/(c*c)))/2};return d/(4*ci*co*(1+l(L)+l(V)))}
function pixel(x,y,view,source,method){let rr=x*x+y*y;if(rr>1)return [17,21,28];let N=unit([.65*x,.65*y,Math.sqrt(Math.max(0,1-.4225*rr))]),L=unit([.32,-.12,.94]),V=unit([view,-.03,1]),theta=Math.atan2(y,x)+.32*Math.sin(5*Math.sqrt(rr))+.25*Math.sin(8*x)*Math.cos(8*y),Tg=unit(add([Math.cos(theta),Math.sin(theta),0],mul(N,-dot(N,[Math.cos(theta),Math.sin(theta),0])))),Bg=cross(N,Tg),sum=add(L,V),qx=dot(sum,Tg),qy=dot(sum,Bg),ci=Math.max(0,dot(N,L)),co=Math.max(0,dot(N,V));
 // Fixed beta across emitter: specialist approximation; actual incidence variation checked separately.
 let betaScale=1.65*(ci+co)/2,pattern=.55+.45*Math.sin(14*Math.sqrt(rr)+3*Math.atan2(y,x))**2;
 let v;if(method==="GGX"){let z=0,w=0,tx=dot(Tg,L),ty=dot(Bg,L);for(let i=-3;i<=3;i++)for(let j=-3;j<=3;j++){let sx=tx+i*source,sy=ty+j*source,s=sx*sx+sy*sy;if(s>=1)continue;let zc=Math.sqrt(1-s),g=exp(-.5*(i*i+j*j)),Li=add(add(mul(Tg,sx),mul(Bg,sy)),mul(N,zc));z+=g*ggx(N,Li,V,Tg,Bg)*zc/Math.max(1e-6,ci);w+=g}z/=Math.max(w,1e-6);v=[z,z,z]}else if(method==="ORDERS")v=orderColor(qx,qy,betaScale,source);else v=waveColor(qx,qy,betaScale,source,2.2,.5,method==="COARSE"?5:1);
 // Matched virtual decorative alloy: small matte base, 0.65 spec strength, common exposure.
 let out=v.map((a,j)=>.028*(.7+.3*ci)+.65*ci*(.15+.85*pattern)*Math.max(0,a));return out.map(z=>Math.round(255*clamp(Math.pow(z/(1+z),1/2.2),0,1)))
}
function png(w,h,rgb){const out=[137,80,78,71,13,10,26,10],u=n=>[(n>>>24)&255,(n>>>16)&255,(n>>>8)&255,n&255],app=a=>{for(let i=0;i<a.length;i++)out.push(a[i])};function crc(a){let c=0xffffffff;for(const v of a){c^=v;for(let j=0;j<8;j++)c=(c>>>1)^((c&1)?0xedb88320:0)}return (c^0xffffffff)>>>0}function ch(name,data){let n=[...name].map(x=>x.charCodeAt(0));app(u(data.length));app(n);app(data);app(u(crc(n.concat(data))))}ch("IHDR",[...u(w),...u(h),8,2,0,0,0]);let z=[120,1],raw=[];for(let j=0;j<h;j++){raw.push(0);for(let i=0;i<w*3;i++)raw.push(rgb[j*w*3+i])}let a=1,b=0;for(const v of raw){a=(a+v)%65521;b=(b+a)%65521}for(let i=0;i<raw.length;i+=65535){let n=Math.min(65535,raw.length-i),q=65535-n;z.push(i+n===raw.length?1:0,n&255,n>>8,q&255,q>>8);for(let j=i;j<i+n;j++)z.push(raw[j])}z.push(...u((b<<16)|a));ch("IDAT",z);ch("IEND",[]);const abc="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";let B="";for(let i=0;i<out.length;i+=3){let x=(out[i]<<16)|((out[i+1]||0)<<8)|(out[i+2]||0);B+=abc[(x>>>18)&63]+abc[(x>>>12)&63]+(i+1<out.length?abc[(x>>>6)&63]:"=")+(i+2<out.length?abc[x&63]:"=")}return B}
function render(source=.009,view=.1,res=96){let methods=["GGX","ORDERS","WAVE","COARSE"],w=4*res+15,h=res+6,rgb=new Array(w*h*3).fill(20),err={order:0,coarse:0,n:0};for(let y=0;y<res;y++)for(let x=0;x<res;x++){let a=2.08*((x+.5)/res-.5),b=2.08*(.5-(y+.5)/res),P=methods.map(m=>pixel(a,b,view,source,m));if(a*a+b*b<=1){err.n++;for(let j=0;j<3;j++){err.order+=(P[1][j]-P[2][j])**2;err.coarse+=(P[3][j]-P[2][j])**2}}for(let m=0;m<4;m++){let i=3*(x+3+m*(res+3)+(y+3)*w);rgb[i]=P[m][0];rgb[i+1]=P[m][1];rgb[i+2]=P[m][2]}}return {source,view,res,w,h,methods,rmseOrder:Math.sqrt(err.order/(3*err.n)),rmseCoarse:Math.sqrt(err.coarse/(3*err.n)),n:err.n,png:png(w,h,rgb)}}
function varyingWitness(){const rows=[];for(const si of [-.85,-.45,.1,.65])for(const so of [-.65,-.2,.4,.75])for(const source of [.009,.065,.18])for(const lambda of [450,550,650]){let d=1350,ci=Math.sqrt(1-si*si),co=Math.sqrt(1-so*so),sc=1.65/2*550/lambda,beta=sc*(ci+co),tau=source*d/lambda,p=(si+so)*d/lambda,rho=2.2,a=T*rho;let fix=diagFast(cachedCoeff(beta),rho,p,tau),v=0,vfixed=0,S=0,clipped=0,maxdb=0;const Q=361;for(let j=0;j<Q;j++){let t=-6+12*(j+.5)/Q,w=exp(-t*t/2),s=si+source*t;S+=w;if(Math.abs(s)>=1){clipped+=w;continue;}let b=sc*(Math.sqrt(1-s*s)+co),pp=(s+so)*d/lambda;v+=w*diagFast(cachedCoeff(b),rho,pp,0);vfixed+=w*diagFast(cachedCoeff(beta),rho,pp,0);maxdb=Math.max(maxdb,Math.abs(b-beta));}v/=S-clipped;vfixed/=S-clipped;rows.push({si,so,source,lambda,clipped:clipped/S,fix,conditionalFixed:vfixed,exactVarying:v,maxdb,error:Math.abs(fix-v),variationOnly:Math.abs(vfixed-v)})}return {n:rows.length,summary:[.009,.065,.18].map(s=>{let r=rows.filter(x=>x.source===s);return {source:s,max:Math.max(...r.map(x=>x.error)),rms:Math.sqrt(r.reduce((a,x)=>a+x.error*x.error,0)/r.length),maxClipped:Math.max(...r.map(x=>x.clipped)),maxVariation:Math.max(...r.map(x=>x.variationOnly))}}),rows}}
if(typeof process!=="undefined"&&process.stdout)console.log(JSON.stringify(process.argv.includes("--render")?render(+(process.argv[3]||.009),+(process.argv[4]||.1),+(process.argv[5]||96)):process.argv.includes("--varying")?varyingWitness():witness()));
