// Original mathematical detail model; coordinates in authored coarse texel units.
const TAU=2*Math.PI;
function rng(s){return ()=>((s=(Math.imul(s,1664525)+1013904223)>>>0)/4294967296)}
function sinc(x){return Math.abs(x)<1e-5?1-x*x/6:Math.sin(x)/x}
function build(r,f){let m=[];for(let j=0;j<10;j++){let angle=f===0?TAU*r():f===1?.19*(r()-.5):(j%2?Math.PI/2:0)+.07*(r()-.5),freq=TAU*(f===3?.08+.4*r():1.3+4.7*r());m.push([.1*(.4+.6*r()),freq*Math.cos(angle),freq*Math.sin(angle),TAU*r()]);}return m;}
function raw(m,x,y){let h=0,dx=0,dy=0;for(let [a,k,l,p] of m){let ph=k*x+l*y+p;h+=a*Math.cos(ph);dx-=a*k*Math.sin(ph);dy-=a*l*Math.sin(ph)}return [h,dx,dy]}
function mean(m,i,j){let sum=0;for(let [a,k,l,p] of m)sum+=a*Math.cos(k*(i+.5)+l*(j+.5)+p)*sinc(k/2)*sinc(l/2);return sum}
function detail(m,x,y,kind){let [h,dx,dy]=raw(m,x,y),i=Math.floor(x),j=Math.floor(y),u=x-i,v=y-j,mu=mean(m,i,j);
 if(kind===1)return [h-mu,dx,dy]; // discontinuous block subtraction; gradient ignores boundary impulse
 if(kind===2){let a=1-Math.cos(TAU*u),b=1-Math.cos(TAU*v);return [h-mu*a*b,dx-mu*TAU*Math.sin(TAU*u)*b,dy-mu*a*TAU*Math.sin(TAU*v)]}
 return [h,dx,dy];
}
// Separate base color/material that is continuous but not reconstructed from detail.
// One explicitly authored joint detail model: albedo and roughness perturbations
// are affine in one latent height; normals follow its analytic derivatives.
function material(m,x,y,kind){let [h,dx,dy]=detail(m,x,y,kind),base=.47+.06*Math.cos(.2*x+.1*y),rough=.57+.045*Math.sin(.1*x-.2*y);let n=[-.025*dx,-.025*dy,1],L=Math.hypot(...n);return [base+.075*h,rough-.06*h,n[0]/L,n[1]/L,n[2]/L]}
function gauss(n){let a=[];for(let j=0;j<n;j++){let x=Math.cos(Math.PI*(j+.75)/(n+.5)),dp;for(let k=0;k<20;k++){let p=1,q=x;for(let i=2;i<=n;i++){let r=((2*i-1)*x*q-(i-1)*p)/i;p=q;q=r;}dp=n*(x*q-p)/(x*x-1);let t=x-q/dp;if(Math.abs(t-x)<1e-15){x=t;break}x=t;}a.push([(x+1)*.5,1/((1-x*x)*dp*dp)]);}return a}
const Q=gauss(24),Q2=gauss(32);
function integr(m,i,j,kind,q){let sum=0;for(let [u,w] of q)for(let [v,z] of q)sum+=w*z*detail(m,i+u,j+v,kind)[0];return sum}
function run(seed){const r=rng(seed),rows=[];for(let f=0;f<4;f++){let n=0,meanSq=[0,0,0],energy=[0,0,0],edgeEnergy=[0,0,0],insideEnergy=[0,0,0],edgeN=0,insideN=0,jump=[0,0,0],normalJump=[0,0,0],gradientMax=0,maxMean=0,refGap=0,rangeViol=0,materialN=0,gridMean=[0,0,0],meanBoundRatio=[];for(let t=0;t<8;t++){let m=build(r,f);meanBoundRatio.push(m.reduce((s,[a,k,l])=>s+Math.abs(a*sinc(k/2)*sinc(l/2)),0)/m.reduce((s,[a])=>s+Math.abs(a),0));for(let i=-3;i<3;i++)for(let j=-3;j<3;j++){n++;for(let k=0;k<3;k++){let z=integr(m,i,j,k,Q);meanSq[k]+=z*z;if(k===2){maxMean=Math.max(maxMean,Math.abs(z));refGap=Math.max(refGap,Math.abs(z-integr(m,i,j,k,Q2)));}}
 // independent boundary and interior points: check values and normal continuity across cell edges.
 for(let s=0;s<8;s++){let u=r(),v=r(),eps=1e-7;for(let k=0;k<3;k++){let a=detail(m,i-eps,j+v,k),b=detail(m,i+eps,j+v,k);jump[k]=Math.max(jump[k],Math.abs(a[0]-b[0]));let ma=material(m,i-eps,j+v,k),mb=material(m,i+eps,j+v,k);normalJump[k]=Math.max(normalJump[k],Math.hypot(ma[2]-mb[2],ma[3]-mb[3],ma[4]-mb[4]));let c=detail(m,i+u,j+v,k);energy[k]+=c[0]*c[0];let d=detail(m,i+.02*r(),j+v,k);edgeEnergy[k]+=d[0]*d[0];let h=detail(m,i+.4+.2*r(),j+.4+.2*r(),k);insideEnergy[k]+=h[0]*h[0];}
 edgeN++;insideN++;let x=i+u,y=j+v,eps2=1e-5,a=detail(m,x,y,2);if(u>eps2&&u<1-eps2&&v>eps2&&v<1-eps2)gradientMax=Math.max(gradientMax,Math.abs(a[1]-(detail(m,x+eps2,y,2)[0]-detail(m,x-eps2,y,2)[0])/(2*eps2)),Math.abs(a[2]-(detail(m,x,y+eps2,2)[0]-detail(m,x,y-eps2,2)[0])/(2*eps2)));let mat=material(m,x,y,2);materialN++;if(mat[0]<0||mat[0]>1||mat[1]<0||mat[1]>1||Math.abs(Math.hypot(...mat.slice(2))-1)>1e-12)rangeViol++;
 }
 }
}rows.push({f,n,materialN,meanRMS:meanSq.map(s=>Math.sqrt(s/n)),maxMean,refGap,energy:energy.map(s=>s/edgeN),edgeEnergy:edgeEnergy.map(s=>s/edgeN),insideEnergy:insideEnergy.map(s=>s/insideN),jump,normalJump,gradientMax,rangeViol,meanBoundRatio})}return rows}

// Exact axis-aligned box average of the C1 conservative residual,
// integrating whole raw field then subtracting cell correction contributions.
function split(lo,hi){let a=[];for(let i=Math.floor(lo);i<Math.ceil(hi);i++){let l=Math.max(lo,i),h=Math.min(hi,i+1);if(h>l)a.push([i,l,h]);}return a}
function windowIntegral(lo,hi){let len=hi-lo,mid=(lo+hi)/2,x=Math.PI*len,co=Math.cos(TAU*mid),delta=Math.abs(x)<.001?x*x/6-x**4/120:1-sinc(x);return len*(2*Math.sin(Math.PI*mid)**2+co*delta)}
function boxExact(m,x,y,w,h){let xs=split(x-w/2,x+w/2),ys=split(y-h/2,y+h/2);let v=0;for(let [a,k,l,p] of m)v+=a*Math.cos(k*x+l*y+p)*sinc(k*w/2)*sinc(l*h/2);for(let [i,a,b] of xs)for(let [j,c,d] of ys)v-=mean(m,i,j)*windowIntegral(a-i,b-i)*windowIntegral(c-j,d-j)/(w*h);return [v,xs.length*ys.length]}
function numerical(m,x,y,w,h,q){let s=0;for(let [i,a,b] of split(x-w/2,x+w/2))for(let [j,c,d] of split(y-h/2,y+h/2)){let mu=mean(m,i,j);for(let [u,z] of q)for(let [v,t] of q){let X=a+(b-a)*u,Y=c+(d-c)*v;let h0=raw(m,X,Y)[0],h1=h0-mu*(1-Math.cos(TAU*(X-i)))*(1-Math.cos(TAU*(Y-j)));s+=z*t*(b-a)*(d-c)*h1/(w*h)}}return s}
function mid(m,x,y,w,h,n){let q=0;for(let i=0;i<n;i++)for(let j=0;j<n;j++)q+=detail(m,x+w*((i+.5)/n-.5),y+h*((j+.5)/n-.5),2)[0]/(n*n);return q}
const q=gauss(24),q2=gauss(32);
function motion(seed){let r=rng(seed),rows=[];for(let f=0;f<3;f++)for(let ratio of [1,8]){let n=0,tn=0,err=[0,0,0],tem=[0,0,0],maxEx=0,maxRef=0,maxCells=0,meanCells=0,maxAligned=0;for(let p=0;p<20;p++){let m=build(r,f),x=r()*4-2,y=r()*4-2,width=.08+2.3*r(),prev=null,pr=0;maxAligned=Math.max(maxAligned,Math.abs(boxExact(m,0,0,2,2)[0]));for(let t=0;t<12;t++){let w=width*(.6+.8*t/11),h=w/ratio,xx=x+.034*t,yy=y+.024*t;let [v,cells]=boxExact(m,xx,yy,w,h);let a=numerical(m,xx,yy,w,h,q),b=numerical(m,xx,yy,w,h,q2);maxEx=Math.max(maxEx,Math.abs(v-b));maxRef=Math.max(maxRef,Math.abs(a-b));maxCells=Math.max(maxCells,cells);meanCells+=cells;let vals=[detail(m,xx,yy,2)[0],mid(m,xx,yy,w,h,4),v];n++;if(prev)tn++;for(let k=0;k<3;k++){err[k]+=(vals[k]-b)**2;if(prev)tem[k]+=(vals[k]-prev[k]-(b-pr))**2}prev=vals;pr=b;}}rows.push({f,ratio,n,tn,rms:err.map(s=>Math.sqrt(s/n)),temporal:tem.map(s=>Math.sqrt(s/tn)),maxEx,maxRef,maxCells,meanCells:meanCells/n,maxAligned});}return rows}

// Tiny footprint guard: average minus center bounded by Lipschitz * half-diagonal.
// This mathematical guard is not a floating-point certification. Near huge coordinates
// phase arithmetic/endpoint representation need distinct treatment.
function guard(m,x,y,w,h){let mu=m.reduce((s,[a,k,l])=>s+Math.abs(a*sinc(k/2)*sinc(l/2)),0);let L=m.reduce((s,[a,k,l])=>s+Math.abs(a)*Math.hypot(k,l),0)+2*Math.SQRT2*TAU*mu;let lim=L*Math.hypot(w,h)/2;if(lim<1e-6)return {v:detail(m,x,y,2)[0],lim,route:"point"};return {v:boxExact(m,x,y,w,h)[0],lim,route:"analytic"}}
const r=rng(2881441),rows=[];for(let scale of [1e-3,1e-5,1e-7,1e-9,1e-12,1e-15]){let maxPointDiff=0,maxGuardDiff=0,maxRawDiff=0,nonfinite=0,collapsed=0,guarded=0,viol=0;for(let i=0;i<480;i++){let m=build(r,i%3),x=Math.floor(r()*8)-4+(i%2?5e-13:r()),y=(r()-.5)*8,w=scale,h=scale/8;let ref=detail(m,x,y,2)[0],raw=boxExact(m,x,y,w,h)[0],v=guard(m,x,y,w,h);let delta=Math.abs(v.v-ref);if(v.route==="point")guarded++;if(!Number.isFinite(raw))nonfinite++;if(x+w/2===x-w/2||y+h/2===y-h/2)collapsed++;maxGuardDiff=Math.max(maxGuardDiff,delta);maxRawDiff=Math.max(maxRawDiff,Math.abs(raw-ref));if(delta>v.lim+1e-8)viol++;}rows.push({scale,n:480,maxGuardDiff,maxRawDiff,nonfinite,collapsed,guarded,viol})}console.log(JSON.stringify(rows,null,2));if(rows.some(r=>r.viol))process.exitCode=1;
