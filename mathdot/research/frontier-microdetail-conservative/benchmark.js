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
const a=run(74124),b=run(1239914),v=run(9533129);const guard=rows=>rows.map(x=>({f:x.f,accepted:x.meanBoundRatio.filter(r=>r<=.15).length,total:x.meanBoundRatio.length}));console.log(JSON.stringify({train:a,holdout:b,validation:v,guard:{train:guard(a),holdout:guard(b),validation:guard(v)}},null,2));
if([...a,...b,...v].some(x=>x.maxMean>1e-11||x.refGap>1e-11||x.gradientMax>1e-5||x.rangeViol||x.jump[2]>1e-4||x.normalJump[2]>1e-4))process.exitCode=1;
