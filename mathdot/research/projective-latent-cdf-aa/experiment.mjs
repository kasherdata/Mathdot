/* Standalone, authored two-surface scalar-latent numerical prototype. Node.js 18+. */
function run(){

let seed=591721,rnd=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296},rr=(a,b)=>a+(b-a)*rnd(),abs=Math.abs,max=Math.max,min=Math.min,PI=Math.PI,clamp=(v,a,b)=>max(a,min(b,v)),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.hypot(...a),avg=a=>a.reduce((x,y)=>x+y,0)/a.length,variance=a=>{let m=avg(a);return avg(a.map(x=>(x-m)**2))};
function shade(m,L,V,derivative=false){let [al,r,sx,sy]=m,len=Math.hypot(sx,sy,1),N=[sx/len,sy/len,1/len],S=L.map((x,i)=>x+V[i]),ls=norm(S),H=S.map(x=>x/ls),nl=dot(N,L),nv=dot(N,V),nh=dot(N,H),lh=clamp(dot(L,H),0,1),F=.04+.96*(1-lh)**5;if(nl<=0||nv<=0||nh<=0)return {f:max(0,nl)*al/PI,grad:[max(0,nl)/PI,0,0,0],ok:false,nl,nv,nh};
let alpha=r*r,denD=1-nh*nh+alpha*alpha*nh*nh,D=(alpha/denD)**2/PI,denV=2*nl*nv*(1-alpha)+(nl+nv)*alpha,Vg=.5/denV,di=al*nl/PI,spec=nl*D*Vg*F,total=di+spec,da=nl/PI,dr=spec*(4/r-8*r*r*r*nh*nh/denD-2*r*(nl+nv-2*nl*nv)/denV);
let g=[da,dr];for(let j=0;j<2;j++){let dn=N.map((v,i)=>((j===i?1:0)-v*N[j])/len),dl=dot(dn,L),dv=dot(dn,V),dh=dot(dn,H),dV=(2*(1-alpha)*nv+alpha)*dl+(2*(1-alpha)*nl+alpha)*dv;g.push(al*dl/PI+spec*(dl/nl+4*(1-alpha*alpha)*nh*dh/denD-dV/denV));}
return{f:total,grad:g,ok:true,nl,nv,nh};}
function solve(A,b){let M=A.map((r,i)=>r.concat(b[i])),n=b.length;for(let i=0;i<n;i++){let p=i;for(let j=i+1;j<n;j++)if(abs(M[j][i])>abs(M[p][i]))p=j;[M[i],M[p]]=[M[p],M[i]];if(abs(M[i][i])<1e-16)return null;let d=M[i][i];for(let k=i;k<=n;k++)M[i][k]/=d;for(let j=0;j<n;j++)if(i!==j){let d=M[j][i];for(let k=i;k<=n;k++)M[j][k]-=d*M[i][k]}}return M.map(r=>r[n]);}

function clip(poly,a,b,c,sign){let out=[];for(let i=0;i<poly.length;i++){let p=poly[i],q=poly[(i+1)%poly.length],v=sign*(a*p[0]+b*p[1]-c),w=sign*(a*q[0]+b*q[1]-c);if(v<=0)out.push(p);if((v<=0)!==(w<=0)){let t=v/(v-w);out.push([p[0]+t*(q[0]-p[0]),p[1]+t*(q[1]-p[1])]);}}return out;}
const square=[[-.5,-.5],[.5,-.5],[.5,.5],[-.5,.5]],area=(a,b,c)=>abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))*.5;
function moments(poly,Z){let A=0,M=[0,0,0,0];for(let j=1;j+1<poly.length;j++){let p=poly[0],q=poly[j],r=poly[j+1],a=area(p,q,r),z=[Z(p),Z(q),Z(r)];A+=a;M[0]+=a;for(let k=1;k<=3;k++){let sum=0;for(let x=0;x<=k;x++)for(let y=0;y<=k-x;y++){let zpow=k-x-y;sum+=z[0]**x*z[1]**y*z[2]**zpow;}M[k]+=a*2*sum/((k+1)*(k+2));}}return{A,mu:A?M[1]/A:0,m2:A?M[2]/A:0,m3:A?M[3]/A:0};}
function gauss(n){let x=[],w=[];for(let i=0;i<n;i++){let z=Math.cos(PI*(i+.75)/(n+.5));for(let k=0;k<20;k++){let p0=1,p1=z;for(let j=2;j<=n;j++){let p=((2*j-1)*z*p1-(j-1)*p0)/j;p0=p1;p1=p;}let dp=n*(z*p1-p0)/(z*z-1),dz=p1/dp;z-=dz;if(abs(dz)<1e-15)break;}let p0=1,p1=z;for(let j=2;j<=n;j++){let p=((2*j-1)*z*p1-(j-1)*p0)/j;p0=p1;p1=p;}let dp=n*(z*p1-p0)/(z*z-1);x.push((z+1)/2);w.push(1/((1-z*z)*dp*dp));}return{x,w}}
const G12=gauss(12),G24=gauss(24);
function integrate(poly,Z,F,G){let sum=0;for(let j=1;j+1<poly.length;j++){let p=poly[0],q=poly[j],r=poly[j+1],a=area(p,q,r);for(let i=0;i<G.x.length;i++)for(let k=0;k<G.x.length;k++){let u=G.x[i],v=(1-u)*G.x[k],pos=[p[0]+u*(q[0]-p[0])+v*(r[0]-p[0]),p[1]+u*(q[1]-p[1])+v*(r[1]-p[1])];sum+=2*a*G.w[i]*G.w[k]*(1-u)*F(Z(pos));}}return sum;}
function quad(M,F){if(M.A<1e-13)return 0;let mu=M.mu,v=M.m2-mu*mu;if(v<1e-14)return M.A*F(mu);let t=M.m3-3*mu*M.m2+2*mu**3,R=t/v,s=Math.sqrt(R*R+4*v),u0=(R-s)/2,u1=(R+s)/2,w0=u1/(u1-u0),w1=1-w0;return M.A*(w0*F(mu+u0)+w1*F(mu+u1));}
const ms4=[[6,2],[14,6],[2,10],[10,14]],ms8=[[9,5],[7,11],[13,9],[5,3],[3,13],[1,7],[11,15],[15,1]],ms16=[[9,9],[7,5],[5,10],[12,7],[3,6],[10,13],[13,11],[11,3],[6,14],[8,1],[4,2],[2,12],[0,8],[15,4],[14,15],[1,0]];
// Vulkan table 16 uses (0.875,.9375)=(14,15), not (14,0).
function props(kind){let b=[rr(.12,.85),.45,rr(-.12,.12),rr(-.1,.1)],A=[rr(-.2,.2),.075,rr(-.075,.075),rr(-.075,.075)];if(kind===1){b[1]=.16;A[1]=.13;A[2]=rr(-.12,.12);A[3]=rr(-.12,.12);}if(kind===2){A=[0,0,0,0];b[1]=rr(.15,.65);}if(kind===3){b[1]=.035;A[1]=.55;A[2]=rr(-.6,.6);A[3]=rr(-.6,.6);}if(kind===4){b[1]=.35;A[1]=.35;A[2]=rr(-.8,.8);A[3]=rr(-.8,.8);}let theta=rr(0,2*PI),grad=rr(.02,.96),z0=.5,Z=pos=>z0+grad*(Math.cos(theta)*pos[0]+Math.sin(theta)*pos[1])/(abs(Math.cos(theta))+abs(Math.sin(theta)));return {B:b,A,Z};}

function projected(mag){let ang=rr(0,2*PI),hmag=rr(0,mag),hx=hmag*Math.cos(ang),hy=hmag*Math.sin(ang),rho=.5*(abs(hx)+abs(hy)),theta=rr(0,2*PI),amp=rr(.04,.85)*(1-rho)/(abs(Math.cos(theta))+abs(Math.sin(theta))),gx=amp*Math.cos(theta),gy=amp*Math.sin(theta),D=x=>1+hx*x[0]+hy*x[1],Z=x=>.5+(gx*x[0]+gy*x[1])/D(x),ZA=x=>.5+gx*x[0]+gy*x[1];return{D,Z,ZA,rho};}
function distribution(poly,P){let ts=[],A=0,lo=Infinity,hi=-Infinity;for(let i=1;i+1<poly.length;i++){let v=[poly[0],poly[i],poly[i+1]],w=area(...v);if(w<1e-15)continue;let z=v.map(q=>({z:P.Z(q),d:P.D(q)})).sort((a,b)=>a.z-b.z);lo=min(lo,z[0].z);hi=max(hi,z[2].z);A+=w;ts.push({w,z});}return{ts,A,lo,hi};}
function triCDF(s,t){let z=s.z;if(z[2].z-z[0].z<1e-14)return t>=z[0].z?1:0;if(t<=z[0].z)return 0;if(t>=z[2].z)return 1;let p=z.map(x=>x.d*(x.z-t));if(t<z[1].z){let a=-p[0]/(p[1]-p[0]),b=-p[0]/(p[2]-p[0]);return a*b;}else{let a=p[2]/(p[2]-p[0]),b=p[2]/(p[2]-p[1]);return 1-a*b;}}
function cdf(D,t){return D.ts.reduce((s,x)=>s+x.w*triCDF(x,t),0)/D.A;}
function quantile(D,p){let lo=D.lo,hi=D.hi;if(hi-lo<1e-14)return lo;for(let i=0;i<24;i++){let m=(lo+hi)*.5;if(cdf(D,m)<p)lo=m;else hi=m;}return(lo+hi)*.5;}
const Q2=gauss(2),Q4=gauss(4);
function qint(D,F,G){if(D.A<1e-13)return 0;let s=0;for(let i=0;i<G.x.length;i++)s+=G.w[i]*F(quantile(D,G.x[i]));return D.A*s;}

function triPDF(s,t){let z=s.z;if(z[2].z-z[0].z<1e-14||t<=z[0].z||t>=z[2].z)return 0;let p=z.map(x=>x.d*(x.z-t));if(t<z[1].z){let den1=p[1]-p[0],den2=p[2]-p[0],a=-p[0]/den1,b=-p[0]/den2,da=z[0].d*z[1].d*(z[1].z-z[0].z)/(den1*den1),db=z[0].d*z[2].d*(z[2].z-z[0].z)/(den2*den2);return da*b+a*db;}let den1=p[2]-p[0],den2=p[2]-p[1],a=p[2]/den1,b=p[2]/den2,da=z[2].d*z[0].d*(z[0].z-z[2].z)/(den1*den1),db=z[2].d*z[1].d*(z[1].z-z[2].z)/(den2*den2);return -(da*b+a*db);}
function pdf(D,t){return D.ts.reduce((s,x)=>s+x.w*triPDF(x,t),0)/D.A;}
let iterations={n:0,total:0,bisections:0,refused:0,maxErr:0,maxCdf:0,shadeNodes:0};
function quantileFast(D,p){let lo=D.lo,hi=D.hi;if(hi-lo<1e-14)return lo;let t=lo+(hi-lo)*p,i=0;for(;i<8;i++){let e=cdf(D,t)-p;if(e>0)hi=t;else lo=t;if(abs(e)<1e-7||hi-lo<1e-6)break;let der=pdf(D,t),q=t-e/der;if(!Number.isFinite(q)||q<=lo||q>=hi){q=(lo+hi)/2;iterations.bisections++;}t=q;}iterations.n++;iterations.total+=i+1;let er=abs(cdf(D,t)-p);iterations.maxCdf=max(iterations.maxCdf,er);if(er>1e-4){iterations.refused++;return quantile(D,p);}return t;}
function qintFast(D,F,G){if(D.A<1e-13)return 0;let s=0;for(let i=0;i<G.x.length;i++){s+=G.w[i]*F(quantileFast(D,G.x[i]));iterations.shadeNodes++;}return D.A*s;}

const stats=[];
for(let kind=0;kind<5;kind++){let S={kind,n:0,unresolved:0,err:Array(7).fill(0),temporal:Array(7).fill(0),max:Array(7).fill(0),refMax:0,cdfBad:0,win8:0,win16:0};for(let j=0;j<180;j++){let M=[props(kind),props(kind)],P=[projected(1.15),projected(1.15)],angle=rr(0,2*PI),a=Math.cos(angle),b=Math.sin(angle),c=rr(-.46,.46),theta=rr(0,1.05),d=rr(-.2,.2),V=[-Math.sin(theta+d),0,Math.cos(theta+d)],L=[Math.sin(theta),0,Math.cos(theta)],F=M.map(m=>z=>shade(m.B.map((b,k)=>b+m.A[k]*z),L,V).f),prev=null,ok=true;
for(let ti=0;ti<2;ti++){let C=c+ti*.1,poly=[clip(square,a,b,C,1),clip(square,a,b,C,-1)],D=poly.map((p,i)=>distribution(p,P[i])),ref=poly.reduce((s,p,i)=>s+integrate(p,P[i].Z,F[i],G24),0),ref12=poly.reduce((s,p,i)=>s+integrate(p,P[i].Z,F[i],G12),0),re=abs(ref-ref12);S.refMax=max(S.refMax,re);if(re>max(.00002,.001*abs(ref))){ok=false;break;}
let affine=poly.reduce((s,p,i)=>s+quad(moments(p,P[i].ZA),F[i]),0),q2=D.reduce((s,z,i)=>s+qint(z,F[i],Q2),0),q4=D.reduce((s,z,i)=>s+qint(z,F[i],Q4),0),qfast=D.reduce((s,z,i)=>s+qintFast(z,F[i],Q4),0),center=M.map((m,i)=>F[i](P[i].Z([0,0]))),areaCenter=D.reduce((s,z,i)=>s+z.A*center[i],0),pShade=pos=>{let i=(a*pos[0]+b*pos[1]<=C?0:1);return F[i](P[i].Z(pos));},ms=arr=>avg(arr.map(q=>pShade([q[0]/16-.5,q[1]/16-.5])));
let e=[areaCenter,affine,q2,q4,ms(ms8),ms(ms16),qfast].map(v=>v-ref);for(let x of D){if(x.A<1e-13)continue;for(let k of [.1,.3,.5,.7,.9]){let z=quantile(x,k);if(abs(cdf(x,z)-k)>1e-4&&x.hi-x.lo>1e-8)S.cdfBad++;}}
if(!ti)prev=e;else{S.n+=2;for(let k=0;k<7;k++){S.err[k]+=e[k]**2+prev[k]**2;S.max[k]=max(S.max[k],abs(e[k]),abs(prev[k]));S.temporal[k]+=(e[k]-prev[k])**2;}S.win8+=(abs(e[2])<abs(e[4]))+(abs(prev[2])<abs(prev[4]));S.win16+=(abs(e[3])<abs(e[5]))+(abs(prev[3])<abs(prev[5]));}}
if(!ok)S.unresolved++;
}stats.push(S);}return {stats,iterations};

}
const result=run();
console.log(JSON.stringify(result,null,2));
