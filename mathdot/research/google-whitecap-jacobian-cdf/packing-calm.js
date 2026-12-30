// Original CPU-only numerical research; node packing-calm.js
const notify=x=>console.error(x);
console.log(JSON.stringify((()=>{const PI=Math.PI,abs=Math.abs,sq=x=>x*x,clamp=(x,a,b)=>Math.max(a,Math.min(b,x));const LOG2=Math.log(2);
function logErfc(x){if(x<0)return Math.log(2-Math.exp(logErfc(-x)));let t=1/(1+.5*x);return Math.log(t)-x*x-1.26551223+t*(1.00002368+t*(.37409196+t*(.09678418+t*(-.18628806+t*(.27886807+t*(-1.13520398+t*(1.48851587+t*(-.82215223+t*.17087277))))))))}
function logPhi(x){if(x<=0)return Math.min(0,logErfc(-x/Math.SQRT2)-LOG2);return Math.log1p(-.5*Math.exp(logErfc(x/Math.SQRT2)))}
const Phi=x=>clamp(x===0?.5:Math.exp(logPhi(x)),0,1);
function diffPhi(a,b){if(a>=b)return 0; if(a>=0)return Math.exp(logPhi(-a))*(-Math.expm1(logPhi(-b)-logPhi(-a)));let m=logPhi(b);return Math.exp(m)*(-Math.expm1(logPhi(a)-m))}
function logadd(a,b){let m=Math.max(a,b);return m+Math.log(Math.exp(a-m)+Math.exp(b-m))}
function centeredMin(u){let C=Math.exp(-u*u/6)/Math.sqrt(3);return clamp(Phi(-u/Math.SQRT2)+C*Phi(u/Math.sqrt(6)),0,1)}
function centeredDet(u,k){let logC=-.5*Math.log(3)-u*u/6;if(k<0)return Math.exp(logC+k/2);let a=Math.sqrt(k),central=diffPhi((-a-u)/Math.SQRT2,(a-u)/Math.SQRT2),sd=Math.sqrt(2/3),tail=logadd(logPhi((-a-u/3)/sd),logPhi((u/3-a)/sd));return clamp(central+Math.exp(logC+k/2+tail),0,1)}
function GL(n){let x=new Float64Array(n),w=new Float64Array(n);for(let i=0;i<Math.ceil(n/2);i++){let z=Math.cos(PI*(i+.75)/(n+.5)),dp=0;for(let j=0;j<30;j++){let a=1,b=z;for(let l=2;l<=n;l++){let c=((2*l-1)*z*b-(l-1)*a)/l;a=b;b=c}dp=n*(z*b-a)/(z*z-1);let dz=b/dp;z-=dz;if(abs(dz)<1e-15)break}x[i]=-z;x[n-1-i]=z;w[i]=w[n-1-i]=2/((1-z*z)*dp*dp)}return{x,w}}
const gls={};function integrate(f,a,b,n=20){if(!(b>a))return 0;let g=gls[n]??(gls[n]=GL(n)),s=0,mid=(a+b)/2,h=(b-a)/2;for(let j=0;j<n;j++)s+=g.w[j]*f(mid+h*g.x[j]);return s*h}
const normal=x=>Math.exp(-.5*x*x)/Math.sqrt(2*PI);
function rice(x,eta){if(x<=0)return 1;if(eta===0)return Math.exp(-x);if(x>800&&eta<80)return 0;let K=Math.ceil(eta+12*Math.sqrt(eta+1)+24),p=Math.exp(-eta),g=Math.exp(-x),h=g,s=p*g;for(let j=1;j<=K;j++){p*=eta/j;h*=x/j;g+=h;s+=p*g}return clamp(s,0,1)}
function isoCDF(u,v,k,kind='min',n=24){let eta=v*v/2,zlim=10,edges=[-zlim,zlim,0];if(kind==='min')edges.push(-u/Math.SQRT2);else if(k>=0){edges.push((Math.sqrt(k)-u)/Math.SQRT2,(-Math.sqrt(k)-u)/Math.SQRT2)}for(let z=-8;z<=8;z+=2)edges.push(z);edges=Array.from(new Set(edges.filter(x=>x>=-zlim&&x<=zlim))).sort((a,b)=>a-b);let f=z=>{let U=u+Math.SQRT2*z,rad=kind==='min'?sq(Math.max(U,0))/2:(U*U-k)/2;return normal(z)*rice(rad,eta)};let sum=0;for(let i=1;i<edges.length;i++)sum+=integrate(f,edges[i-1],edges[i],n);return clamp(sum,0,1)}
let rngSeed=0x7c9a2ed1;function rng(){rngSeed^=rngSeed<<13;rngSeed^=rngSeed>>>17;rngSeed^=rngSeed<<5;return ((rngSeed>>>0)+.5)/2**32}let un=(a,b)=>a+(b-a)*rng();function randn(){return Math.sqrt(-2*Math.log(rng()))*Math.cos(2*PI*rng())}
function chol(A){let L=Array.from({length:3},()=>new Float64Array(3));for(let i=0;i<3;i++)for(let j=0;j<=i;j++){let s=A[i][j];for(let k=0;k<j;k++)s-=L[i][k]*L[j][k];L[i][j]=i===j?Math.sqrt(Math.max(0,s)):(L[j][j]?s/L[j][j]:0)}return L}
function covariance(modes){let a=Array.from({length:3},()=>new Float64Array(3));for(let m of modes){let v=[1,Math.cos(2*m.angle),Math.sin(2*m.angle)],w=m.var;for(let i=0;i<3;i++)for(let j=0;j<3;j++)a[i][j]+=w*v[i]*v[j]}return a}
function determinant(A){return A[0][0]*(A[1][1]*A[2][2]-A[1][2]*A[2][1])-A[0][1]*(A[1][0]*A[2][2]-A[1][2]*A[2][0])+A[0][2]*(A[1][0]*A[2][1]-A[1][1]*A[2][0])}
function isoGuard(S){let q=(S[0][0]/2+S[1][1]+S[2][2])/3;if(!(q>0))return{q,bound:1};let det=determinant(S)/(2*q*q*q);if(!(det>0))return{q,bound:1};let kl=.5*(S[0][0]/(2*q)+S[1][1]/q+S[2][2]/q-3-Math.log(det));return{q,bound:Math.min(1,Math.sqrt(Math.max(0,kl)/2))}}
function detMom(m,S){let d=[1,-1,-1],mean=0,v=0;for(let i=0;i<3;i++){mean+=d[i]*(sq(m[i])+S[i][i]);for(let j=0;j<3;j++)v+=2*d[i]*d[j]*S[i][j]*S[i][j]+4*d[i]*d[j]*m[i]*m[j]*S[i][j]}return{mean,var:Math.max(0,v)}}
function detGauss(m,S,k){let a=detMom(m,S),v=Math.sqrt(a.var);return v?Phi((k-a.mean)/v):+(a.mean<=k)}
function sample(m,L){let z=[randn(),randn(),randn()];return m.map((a,i)=>a+L[i].reduce((s,v,j)=>s+v*z[j],0))}
function J(v){return sq(v[0])-sq(v[1])-sq(v[2])}function E(v){return v[0]-Math.hypot(v[1],v[2])}
function rankOneCDF(m,sigma,angle,k,kind){if(!(sigma>0))return +(kind==='det'?J(m)<=k:E(m)<=k);let c=Math.cos(2*angle),s=Math.sin(2*angle),u=m[0],y=m[1]*c+m[2]*s,z=-m[1]*s+m[2]*c;if(kind==='det'){let A=J(m),factor=2*(u-y);return abs(factor*sigma)>1e-15?Phi((k-A)/abs(factor*sigma)):+(A<=k)}
let c0=u-y-k,a0=u+y-k,b=z;if(c0<0)return 1;if(c0===0)return 1;let threshold=(b*b/c0-a0)/(2*sigma);return Phi(threshold)}
function conditional(m,S,k,kind,n=32){ // integrate two normals, condition X on Y,Z
let h=S[1][1],l=S[2][2],t=S[1][2],det=h*l-t*t;if(det<1e-16||h<=0)return null;let Ly=Math.sqrt(h),Lz1=t/Ly,Lz2=Math.sqrt(Math.max(0,l-Lz1*Lz1)),b1=(S[0][1]*l-S[0][2]*t)/det,b2=(S[0][2]*h-S[0][1]*t)/det,v=Math.max(0,S[0][0]-b1*S[0][1]-b2*S[0][2]),sd=Math.sqrt(v);if(sd<1e-8)return null;let g=gls[n]??(gls[n]=GL(n)),out=0;for(let i=0;i<n;i++){let a=g.x[i]*8,wa=g.w[i]*8*normal(a),Y=m[1]+Ly*a;for(let j=0;j<n;j++){let b=g.x[j]*8,wb=g.w[j]*8*normal(b),Z=m[2]+Lz1*a+Lz2*b,mu=m[0]+b1*(Y-m[1])+b2*(Z-m[2]),R=Y*Y+Z*Z,p;if(kind==='min')p=Phi((k+Math.sqrt(R)-mu)/sd);else if(k+R<0)p=0;else{let h=Math.sqrt(k+R);p=diffPhi((-h-mu)/sd,(h-mu)/sd)}out+=wa*wb*p}}return clamp(out,0,1)}
function half(x){if(x===0)return x;let a=abs(x),s=Math.sign(x),n=Math.floor(Math.log2(a)),u=2**Math.max(-24,n-10),q=a/u,f=Math.floor(q),r=q-f;return s*u*(r===.5?f+f%2:Math.round(q))}

function trunc(a,b){let q=[diffPhi(a,b)];let pa=normal(a),pb=normal(b);for(let k=1;k<=4;k++)q[k]=(Number.isFinite(a)?a**(k-1)*pa:0)-(Number.isFinite(b)?b**(k-1)*pb:0)+(k>=2?(k-1)*q[k-2]:0);return q}
function partial(r,z){if(r<=0)return[Phi(z),-normal(z),Phi(z)-z*normal(z)];let d=Math.sqrt(12*r*r+8*r),A=2*Math.sqrt(2*r)/d,B=2*r/d,u=1/Math.sqrt(r),k=(1+z*d)/r,pc=0,pt=0,I=[0,0,0,0,0];let logC=-.5*Math.log(3)-u*u/6;if(k<0)pt=Math.exp(logC+k/2);else{let a=Math.sqrt(k),w0=(-a-u)/Math.SQRT2,w1=(a-u)/Math.SQRT2;I=trunc(w0,w1);pc=I[0];let sd=Math.sqrt(2/3),tail=logadd(logPhi((-a-u/3)/sd),logPhi((u/3-a)/sd));pt=Math.exp(logC+k/2+tail)}
let v1=A*I[1]+B*I[2],M0=pc+pt,M1=v1-B*pc+pt*(z-B),M2=A*A*I[2]+2*A*B*I[3]+B*B*I[4]-2*B*v1+2*B*B*pc+pt*(z*z-2*B*z+2*B*B);return[M0,M1,M2]}
function softMom(r,z,G,f=partial){if(!(G>0))return 0;let l=z-1/G,a=f(r,l),b=f(r,z);if(!a||!b)return null;return a[0]+G*G*(z*z*(b[0]-a[0])-2*z*(b[1]-a[1])+b[2]-a[2])}
function softRef(r,z,G){let d=Math.sqrt(12*r*r+8*r),u=1/Math.sqrt(r),cdf=z=>centeredDet(u,(1+z*d)/r);return integrate(x=>2*x*cdf(z-x/G),0,1,48)}

function fit(m,v,k){if(!(v>0)||m<=0)return +(m<=k);let q=2*v/(8*m+Math.sqrt(64*m*m+48*v));return centeredDet(Math.sqrt(m/q),k/q)}
function hErr(x){if(x===0)return 2**-25;return 2**(Math.max(-24,Math.floor(Math.log2(abs(x)))-10)-1)}
function F(x){return Math.fround(x)}
let out={};for(let encoding of ['raw-half','center-half','raw-f32','center-f32'])out[encoding]={n:0,invalid:0,meanVarError:0,maxCDF:0,rmse:0,admitCantelli:0,cantelliFalse:0,unsafeDeterministic:0,refuse:0,calm:{n:0,invalid:0,ss:0,max:0}};
for(let i=0;i<18000;i++){let s=10**un(-5,-.2),mu=1+un(-.8,.8)*s,m=mu*mu,q=s*s,v=8*m*q+12*q*q,eps=m+un(-30,30)*Math.sqrt(v),trueP=fit(m,v,eps),raw2=v+m*m;for(let [name,r] of Object.entries(out)){let shift=name.includes('center')?1:0,t=m-shift,u=v+t*t,p=name.includes('half')?half:F,mt=p(t),m2=p(u),varhat=F(m2-F(mt*mt)),mean=F(mt+shift),invalid=!(varhat>0)||mean<=0,guess=invalid?+(mean<=eps):fit(mean,varhat,eps);r.n++;r.invalid+=invalid;r.meanVarError+=abs(varhat-v)/Math.max(v,1e-20);r.maxCDF=Math.max(r.maxCDF,abs(guess-trueP));r.rmse+=sq(guess-trueP);if(s<.005){r.calm.n++;r.calm.invalid+=invalid;r.calm.ss+=sq(guess-trueP);r.calm.max=Math.max(r.calm.max,abs(guess-trueP))}if(invalid&&abs(guess-trueP)>.005)r.unsafeDeterministic++;
let e1=name.includes('half')?hErr(mt):abs(mt-t)+1e-16,e2=name.includes('half')?hErr(m2):abs(m2-u)+1e-16,tl=mt-e1,th=mt+e1,mn=tl+shift,mx=th+shift,sqmin=tl<=0&&th>=0?0:Math.min(tl*tl,th*th),vh=Math.max(0,m2+e2-sqmin);let upper=eps<mn?vh/(vh+sq(mn-eps)):1,lower=eps>mx?1-vh/(vh+sq(eps-mx)):0;if(upper<=.005||lower>=.995){let a=upper<=.005?0:1;r.admitCantelli++;r.cantelliFalse+=abs(a-trueP)>.005+1e-8}else if(invalid)r.refuse++}}
for(let r of Object.values(out)){r.meanVarError/=r.n;r.rmse=Math.sqrt(r.rmse/r.n);r.calm.rmse=Math.sqrt(r.calm.ss/r.calm.n);delete r.calm.ss}
return out;})(),null,2));
