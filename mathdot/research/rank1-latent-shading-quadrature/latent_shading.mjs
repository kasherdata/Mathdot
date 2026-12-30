const output=(()=>{

let seed=591721,rnd=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296},rr=(a,b)=>a+(b-a)*rnd(),abs=Math.abs,max=Math.max,min=Math.min,PI=Math.PI,clamp=(v,a,b)=>max(a,min(b,v)),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.hypot(...a),avg=a=>a.reduce((x,y)=>x+y,0)/a.length,variance=a=>{let m=avg(a);return avg(a.map(x=>(x-m)**2))};
function shade(m,L,V,derivative=false){let [al,r,sx,sy]=m,len=Math.hypot(sx,sy,1),N=[sx/len,sy/len,1/len],S=L.map((x,i)=>x+V[i]),ls=norm(S),H=S.map(x=>x/ls),nl=dot(N,L),nv=dot(N,V),nh=dot(N,H),lh=clamp(dot(L,H),0,1),F=.04+.96*(1-lh)**5;if(nl<=0||nv<=0||nh<=0)return {f:max(0,nl)*al/PI,grad:[max(0,nl)/PI,0,0,0],ok:false,nl,nv,nh};
let alpha=r*r,denD=1-nh*nh+alpha*alpha*nh*nh,D=(alpha/denD)**2/PI,denV=2*nl*nv*(1-alpha)+(nl+nv)*alpha,Vg=.5/denV,di=al*nl/PI,spec=nl*D*Vg*F,total=di+spec,da=nl/PI,dr=spec*(4/r-8*r*r*r*nh*nh/denD-2*r*(nl+nv-2*nl*nv)/denV);
let g=[da,dr];for(let j=0;j<2;j++){let dn=N.map((v,i)=>((j===i?1:0)-v*N[j])/len),dl=dot(dn,L),dv=dot(dn,V),dh=dot(dn,H),dV=(2*(1-alpha)*nv+alpha)*dl+(2*(1-alpha)*nl+alpha)*dv;g.push(al*dl/PI+spec*(dl/nl+4*(1-alpha*alpha)*nh*dh/denD-dV/denV));}
return{f:total,grad:g,ok:true,nl,nv,nh};}
function solve(A,b){let M=A.map((r,i)=>r.concat(b[i])),n=b.length;for(let i=0;i<n;i++){let p=i;for(let j=i+1;j<n;j++)if(abs(M[j][i])>abs(M[p][i]))p=j;[M[i],M[p]]=[M[p],M[i]];if(abs(M[i][i])<1e-16)return null;let d=M[i][i];for(let k=i;k<=n;k++)M[i][k]/=d;for(let j=0;j<n;j++)if(i!==j){let d=M[j][i];for(let k=i;k<=n;k++)M[j][k]-=d*M[i][k]}}return M.map(r=>r[n]);}

function setup(kind){
 let b=[rr(.15,.75),.45,rr(-.1,.1),rr(-.1,.1)],A=[rr(-.14,.14),.07,rr(-.07,.07),rr(-.07,.07)];
 if(kind===1){b[1]=.18;A[1]=.10;A[2]=rr(-.10,.10);A[3]=rr(-.10,.10);}
 if(kind===2){b[1]=.065;A[1]=.635;}
 if(kind===3){b[1]=.035;A[1]=.565;b[2]=rr(-.09,.09);A[2]=rr(-.06,.06);}
 if(kind===4){b[1]=.25;A[1]=.4;b[2]=rr(-.5,.5);b[3]=rr(-.5,.5);A[2]=rr(-1.1,1.1);A[3]=rr(-1.1,1.1);}
 if(kind===5){b[1]=.08;A[1]=.22;b[2]=rr(-.5,.5);A[2]=rr(-.7,.7);A[3]=rr(-.7,.7);}
 if(kind===6){b[1]=rr(.25,.65);A[1]=rr(-.12,.12);A[2]=rr(-.12,.12);A[3]=rr(-.12,.12);}
 let z=[];for(let i=0;i<64;i++){let x=(i%8+.5)/8,y=((i>>3)+.5)/8,p=Math.sin(2*PI*x)*Math.cos(2*PI*y),t;if(kind===0||kind===1)t=.5+.42*p+.07*rr(-1,1);else if(kind===2)t=i%3===0?0:1;else if(kind===3)t=i%32===0?0:1;else if(kind===6)t=rr(.35,.65);else t=rnd();z.push(Math.round(clamp(t,0,1)*15)/15);}
 return{b,A,z};
}

function half(x){if(x===0)return x;let sg=Math.sign(x),v=abs(x),e=Math.floor(Math.log2(v)),step=e<-14?2**-24:2**(e-10),q=v/step,lo=Math.floor(q),frac=q-lo,iv=frac>.5?lo+1:frac<.5?lo:lo%2?lo+1:lo;return sg*iv*step;}
function quantGauss(z,f,kind,truth){let center=kind===1?.5:0,raw=[avg(z.map(t=>t-center)),avg(z.map(t=>(t-center)**2)),avg(z.map(t=>(t-center)**3))],mu,v,m3;if(kind===2){mu=half(avg(z));v=half(avg(z.map(t=>(t-avg(z))**2)));m3=half(avg(z.map(t=>(t-avg(z))**3)));}else{let [m1,m2,m3raw]=raw.map(half);mu=m1+center;v=m2-m1*m1;m3=m3raw-3*m1*m2+2*m1**3;}if(v<=1e-14)return{ok:false,why:"variance",v};let ratio=m3/v,s=Math.sqrt(ratio*ratio+4*v),u0=.5*(ratio-s),u1=.5*(ratio+s),p0=u1/(u1-u0),p1=1-p0,a=mu+u0,b=mu+u1,lo=min(...z),hi=max(...z);if(a<lo-1e-8||b>hi+1e-8||p0<0||p0>1||!Number.isFinite(p0))return{ok:false,why:"support",v};let q=p0*f(a).f+p1*f(b).f;return{ok:true,err:abs(q-truth),q};}

const result={groups:[],total:{n:0,invalid:0,quadMomentMax:0,negativeLinear:0,negativeQuad:0,negativeGaussCV:0}};
for(let k=0;k<7;k++){let S={kind:k,n:0,varMC:0,varDerivative:0,varSecant:0,varLagrange:0,varGaussCV:0,varGuard:0,varOptimalLinear:0,varOptimalQuadratic:0,varStrat2:0,meanBias:0,quadBias:0,gaussBias:0,negDerivative:0,negQuad:0,negGaussCV:0,derivWins:0,quadWins:0,gaussCVWins:0,eligible:0,guardWins:0,maxQuadRegress:0,maxGaussMomentErr:0,packed:[{ok:0,variance:0,support:0,err2:0,maxErr:0},{ok:0,variance:0,support:0,err2:0,maxErr:0},{ok:0,variance:0,support:0,err2:0,maxErr:0}]};
for(let j=0;j<1000;j++){
 let {b,A,z}=setup(k),theta=rr(0,1.2),delta=rr(-.3,.3),phi=rr(-PI,PI),L=[Math.sin(theta),0,Math.cos(theta)],v=theta+delta,V=[-Math.sin(v)*Math.cos(phi*.2),Math.sin(v)*Math.sin(phi*.2),Math.cos(v)];
 let M=t=>b.map((x,i)=>x+A[i]*t),f=t=>shade(M(t),L,V),F=z.map(t=>f(t).f),mu=avg(z),dz=z.map(x=>x-mu),m2=avg(dz.map(x=>x*x)),m3=avg(dz.map(x=>x*x*x)),zlo=min(...z),zhi=max(...z),truth=avg(F),vMC=variance(F),center=f(mu),g0=center.f;
 if(m2<1e-14||zhi-zlo<1e-7)continue;
 let bder=dot(center.grad,A),Yder=F.map((v,i)=>v-bder*dz[i]);
 let flo=f(zlo).f,fhi=f(zhi).f,bsec=(fhi-flo)/(zhi-zlo),Ysec=F.map((v,i)=>v-bsec*dz[i]);
 let x0=zlo-mu,x1=zhi-mu;
 if(abs(x0*x1*(x1-x0))<1e-12)continue;
 let d=(fhi-g0)/x1,e=(flo-g0)/x0,q=(d-e)/(x1-x0),l=e-q*x0,Yquad=F.map((v,i)=>v-l*dz[i]-q*(dz[i]**2-m2));
 let vquad=variance(Yquad),bquad=g0+q*m2-truth;
 let ratio=m3/m2,u0=.5*(ratio-Math.sqrt(ratio*ratio+4*m2)),u1=.5*(ratio+Math.sqrt(ratio*ratio+4*m2)),p0=u1/(u1-u0),p1=1-p0;let z0=mu+u0,z1=mu+u1;
 if(z0<zlo-1e-10||z1>zhi+1e-10||p0<0||p0>1){result.total.invalid++;continue;}
 let gaussMomentErr=max(abs(p0*u0+p1*u1),abs(p0*u0*u0+p1*u1*u1-m2),abs(p0*u0**3+p1*u1**3-m3));S.maxGaussMomentErr=max(S.maxGaussMomentErr,gaussMomentErr); 
 for(let mode=0;mode<3;mode++){let zq=quantGauss(z,f,mode,truth),T=S.packed[mode];if(zq.ok){T.ok++;T.err2+=zq.err*zq.err;T.maxErr=max(T.maxErr,zq.err);}else T[zq.why]++;}let fg0=f(z0).f,fg1=f(z1).f,G=p0*fg0+p1*fg1,sl=(fg1-fg0)/(z1-z0),Yg=F.map((v,i)=>v-sl*dz[i]);let vg=variance(Yg);
 let bOpt=avg(dz.map((x,i)=>x*(F[i]-truth)))/m2,Yopt=F.map((v,i)=>v-bOpt*dz[i]);
 let qq=dz.map(x=>x*x-m2),mq=avg(qq.map(x=>x*x)),c=avg(dz.map((x,i)=>x*qq[i])),g1=avg(dz.map((x,i)=>x*(F[i]-truth))),g2=avg(qq.map((x,i)=>x*(F[i]-truth))),det=m2*mq-c*c,lopt=det>1e-20?(mq*g1-c*g2)/det:bOpt,qopt=det>1e-20?(m2*g2-c*g1)/det:0,Yoq=F.map((v,i)=>v-lopt*dz[i]-qopt*qq[i]);
 let vder=variance(Yder),vsec=variance(Ysec);
 let ml=M(zlo),mh=M(zhi),rmin=min(ml[1],mh[1]),slopeSpan=Math.hypot(A[2],A[3])*(zhi-zlo),eligible=rmin>=.20&&abs(A[1])*(zhi-zlo)<=.15&&slopeSpan<=.15&&f(zlo).nl>.15&&f(zhi).nl>.15&&f(mu).nl>.15;
 S.n++;S.varMC+=vMC;S.varDerivative+=vder;S.varSecant+=vsec;S.varLagrange+=vquad;S.varGaussCV+=vg;S.varGuard+=eligible?vquad:vMC;S.varOptimalLinear+=variance(Yopt);S.varOptimalQuadratic+=variance(Yoq);S.varStrat2+=.25*(variance(F.slice(0,32))+variance(F.slice(32)));S.meanBias+=(g0-truth)**2;S.quadBias+=bquad*bquad;S.gaussBias+=(G-truth)**2;S.negDerivative+=Yder.filter(v=>v<0).length;S.negQuad+=Yquad.filter(v=>v<0).length;S.negGaussCV+=Yg.filter(v=>v<0).length;S.derivWins+=vder<vMC;S.quadWins+=vquad<vMC;S.gaussCVWins+=vg<vMC;S.eligible+=eligible;S.guardWins+=eligible&&vquad<vMC;S.maxQuadRegress=max(S.maxQuadRegress,vquad/(vMC+1e-20));
}result.groups.push(S);result.total.n+=S.n;result.total.quadMomentMax=max(result.total.quadMomentMax,S.maxGaussMomentErr);result.total.negativeLinear+=S.negDerivative;result.total.negativeQuad+=S.negQuad;result.total.negativeGaussCV+=S.negGaussCV;}
return result;

})();
console.log(JSON.stringify(output,null,2));
