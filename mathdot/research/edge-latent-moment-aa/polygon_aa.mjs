const output=(()=>{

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
const stats=[];
for(let kind=0;kind<5;kind++){let S={kind,n:0,unresolved:0,err:Array(7).fill(0),temporal:Array(7).fill(0),max:Array(7).fill(0),momentMax:0,quadWins8:0,quadWins16:0,referenceMax:0};for(let i=0;i<400;i++){
let M=[props(kind),props(kind)],angle=rr(0,2*PI),a=Math.cos(angle),b=Math.sin(angle),c=rr(-.48,.48),theta=rr(0,1.1),d=rr(-.2,.2),V=[-Math.sin(theta+d),0,Math.cos(theta+d)],L=[Math.sin(theta),0,Math.cos(theta)],F=M.map(m=>z=>shade(m.B.map((b,k)=>b+m.A[k]*z),L,V).f),oks=true,prev=null;
for(let ti=0;ti<2;ti++){let C=c+ti*.1,poly=[clip(square,a,b,C,1),clip(square,a,b,C,-1)],mom=poly.map((p,j)=>moments(p,M[j].Z)),ref=poly.reduce((v,p,j)=>v+integrate(p,M[j].Z,F[j],G24),0),ref12=poly.reduce((v,p,j)=>v+integrate(p,M[j].Z,F[j],G12),0);
let re=abs(ref-ref12);S.referenceMax=max(S.referenceMax,re);if(re>max(.00002,.001*abs(ref))){oks=false;break}
let mean=mom.reduce((s,m,j)=>s+m.A*F[j](m.mu),0),gauss=mom.reduce((s,m,j)=>s+quad(m,F[j]),0),center=(a*0+b*0<=C?0:1),pShader=(pos)=>{let j=a*pos[0]+b*pos[1]<=C?0:1;return F[j](M[j].Z(pos));},ms=arr=>avg(arr.map(q=>pShader([q[0]/16-.5,q[1]/16-.5]))),covCenter=mom.reduce((s,m,j)=>s+m.A*F[j](M[j].Z([0,0])),0),value=[pShader([0,0]),covCenter,mean,gauss,ms(ms4),ms(ms8),ms(ms16)];
for(let j=0;j<2;j++)for(let r=0;r<=3;r++){let refmom=integrate(poly[j],M[j].Z,z=>z**r,G12),v=r===0?mom[j].A:mom[j].A*[0,mom[j].mu,mom[j].m2,mom[j].m3][r];S.momentMax=max(S.momentMax,abs(refmom-v));}
let err=value.map(x=>x-ref);if(ti===0){prev={err,ref};}else{S.n+=2;for(let k=0;k<7;k++){S.err[k]+=err[k]**2+prev.err[k]**2;S.max[k]=max(S.max[k],abs(err[k]),abs(prev.err[k]));S.temporal[k]+=(err[k]-prev.err[k])**2;}S.quadWins8+=(abs(err[3])<abs(err[5]))+(abs(prev.err[3])<abs(prev.err[5]));S.quadWins16+=(abs(err[3])<abs(err[6]))+(abs(prev.err[3])<abs(prev.err[6]));}}
if(!oks)S.unresolved++;
}stats.push(S);}
return stats;

})();
console.log(JSON.stringify(output,null,2));
