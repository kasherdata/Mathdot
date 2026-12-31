// Isotropic 1D slab reference, index matched boundaries; positive angular quadrature and thin-slab doubling.
// Steady radiance transfer. No native/GPU render, no measured transmission claim.
const eye=n=>Array.from({length:n},(_,i)=>Array.from({length:n},(_,j)=>i===j?1:0));
const mat=(n,f)=>Array.from({length:n},(_,i)=>Array.from({length:n},(_,j)=>f(i,j)));
const mul=(a,b)=>mat(a.length,(i,j)=>a[i].reduce((s,x,k)=>s+x*b[k][j],0));
const add=(a,b,sign=1)=>mat(a.length,(i,j)=>a[i][j]+sign*b[i][j]);
const solve=(A,B)=>{let n=A.length,M=A.map((a,i)=>[...a,...B[i]]);for(let i=0;i<n;i++){let p=i;for(let j=i+1;j<n;j++)if(Math.abs(M[j][i])>Math.abs(M[p][i]))p=j;[M[i],M[p]]=[M[p],M[i]];let q=M[i][i];if(Math.abs(q)<1e-13)throw Error("singular");for(let k=i;k<2*n;k++)M[i][k]/=q;for(let j=0;j<n;j++){if(j===i)continue;let v=M[j][i];for(let k=i;k<2*n;k++)M[j][k]-=v*M[i][k]}}return M.map(r=>r.slice(n))};
function gauss(n){let a=[];for(let j=1;j<=n;j++){let x=Math.cos(Math.PI*(j-.25)/(n+.5)),p=0,d=0;for(let k=0;k<30;k++){let p0=1,p1=x;for(let m=2;m<=n;m++){p=((2*m-1)*x*p1-(m-1)*p0)/m;p0=p1;p1=p}p=n===1?x:p1;d=n*(x*p-p0)/(x*x-1);let z=x-p/d;if(Math.abs(z-x)<1e-15){x=z;break}x=z;}a.push([(x+1)/2,1/((1-x*x)*d*d)])}return a.sort((a,b)=>a[0]-b[0]);}
function slab(n,thickness,ss,sa,thin=1e-6){
 let q=gauss(n),mu=q.map(x=>x[0]),w=q.map(x=>x[1]),sigma=ss+sa,t=sigma*thickness,albedo=ss/sigma;
 if(thickness===0)return {R:mat(n,()=>0),T:eye(n),mu,w};
 let steps=Math.max(0,Math.ceil(Math.log2(t/thin))),d=t/2**steps;
 // Exact reflected one-scatter thin-layer term; midpoint thin-layer transmitted one scatter (error controlled by halving).
 let R=mat(n,(i,j)=>albedo*w[j]/2/mu[i]*(-Math.expm1(-d*(1/mu[i]+1/mu[j])))/(1/mu[i]+1/mu[j])),
 T=mat(n,(i,j)=>(i===j?Math.exp(-d/mu[i]):0)+albedo*w[j]/2/mu[i]*d*Math.exp(-.5*d*(1/mu[i]+1/mu[j])));
 for(let k=0;k<steps;k++){let C=solve(add(eye(n),mul(R,R),-1),T);let Tnext=mul(T,C),Rnext=add(R,mul(T,mul(R,C)));R=Rnext;T=Tnext}
 return {R,T,mu,w};
}
function flux(s,j){let {R,T,mu,w}=s;let scale=1/(mu[j]*w[j]);return {r:R.reduce((a,r,i)=>a+r[j]*mu[i]*w[i]*scale,0),t:T.reduce((a,r,i)=>a+r[j]*mu[i]*w[i]*scale,0),tview:T[T.length-1][j]*scale/(2*Math.PI)}}
function nearest(a,x){return a.reduce((p,v,i)=>Math.abs(v-x)<Math.abs(a[p]-x)?i:p,0)}
const SS=[2.19,2.62,3],SA=[.0021,.0041,.0071]; // mm^-1, isotropic reduced scattering assumption
const thick=[.8,1.2,2,3,4,5,8,12],angles=[.95,.68,.35];
function sweep(n,thin=1e-6){let out=[];for(let d of thick){let s=SS.map((v,c)=>slab(n,d,v,SA[c],thin));for(let angle of angles){let j=nearest(s[0].mu,angle);let f=s.map(x=>flux(x,j));out.push({d,request:angle,mu:s[0].mu[j],view:s[0].mu[n-1],r:f.map(x=>x.r),t:f.map(x=>x.t),tview:f.map(x=>x.tview)})}}return out}

// Reference normal perpendicular beam unit irradiance, target outgoing RGB radiance = tview * mu.
function target(row){return row.tview.map(v=>v*row.mu)}
function leaf(d,c){let K=SA[c],S=SS[c]/2,k=Math.sqrt(K*(K+2*S)),p=S/(K+S+k),o=Math.exp(-k*d);return o*(1-p*p)/(1-p*p*o*o)}
function native(row,c,l,boost=0){let z=row.d/row.mu;return Math.exp(-((z/l)**2))*Math.min(1,Math.max(0,boost+row.mu))/Math.PI}
function leafraw(row,c,path){return leaf(row.d/(path?row.mu:1),c)*row.mu/Math.PI}
function fit(ref){
 const training=ref.filter(x=>x.request===.95),a=training.find(x=>x.d===3),Y=target(a);
 // Physically mapped scale ~1/geomean kappa, per RGB amplitude anchored only at 3 mm.
 const ks=SS.map((s,c)=>Math.sqrt(3*SA[c]*(s+SA[c]))),l=1/Math.cbrt(ks.reduce((s,v)=>s*v,1));
 const anchorRaw=(f)=>Y.map((y,c)=>y/f(a,c));
 const pred=(f,A)=>r=>A.map((v,c)=>v*f(r,c));
 const f=(r,c)=>native(r,c,l),raw=(r,c)=>leafraw(r,c,false),ray=(r,c)=>leafraw(r,c,true);
 let best={s:Infinity};for(let b of [0,.1,.2,.4,.7,1])for(let k=0;k<120;k++){let L=.3*Math.exp(k/119*Math.log(100/.3));const F=(r,c)=>native(r,c,L,b);let h=Y.map((y,c)=>{let x=training.map(r=>F(r,c)),y2=training.map(r=>target(r)[c]);return x.reduce((s,v,i)=>s+v*y2[i],0)/x.reduce((s,v)=>s+v*v,0)});let s=training.reduce((s,r)=>s+h.reduce((z,v,c)=>z+(v*F(r,c)-target(r)[c])**2,0),0);if(s<best.s)best={s,L,b,h}}
 const fitNative=(r,c)=>native(r,c,best.L,best.b),tex=Object.fromEntries(training.map(q=>[q.d,target(q).map((v,c)=>v/fitNative(q,c))]));
 const calibrations={native_anchor:anchorRaw(f),leaf_normal_anchor:anchorRaw(raw),leaf_ray_anchor:anchorRaw(ray)};
 let models={native_anchor:pred(f,calibrations.native_anchor),native_all_thickness_fit:pred(fitNative,best.h),native_static_rgb_texture:r=>tex[r.d].map((v,c)=>v*fitNative(r,c)),leaf_normal_anchor:pred(raw,calibrations.leaf_normal_anchor),leaf_ray_anchor:pred(ray,calibrations.leaf_ray_anchor),leaf_normal_unscaled:r=>[0,1,2].map(c=>raw(r,c))};
 const metrics=rows=>Object.fromEntries(Object.entries(models).map(([n,P])=>{let errors=rows.flatMap(r=>target(r).map((v,c)=>P(r)[c]-v)),mae=errors.reduce((s,e)=>s+Math.abs(e),0)/errors.length,rms=Math.sqrt(errors.reduce((s,e)=>s+e*e,0)/errors.length);
 let chrom=rows.flatMap(r=>{let x=target(r),y=P(r),norm=a=>a.map(v=>v/Math.max(1e-15,a.reduce((s,v)=>s+v,0)));return norm(x).map((v,c)=>norm(y)[c]-v)});
 return [n,{mae,rms,chrom_rms:Math.sqrt(chrom.reduce((s,e)=>s+e*e,0)/chrom.length)}]}));
 return {calibrations,best,anchorL:l,train:metrics(training),heldout_thickness:metrics(training.filter(r=>r.d!==3)),heldout_angles:metrics(ref.filter(r=>r.request!==.95)),rows:ref.map(r=>({...r,target:target(r),models:Object.fromEntries(Object.entries(models).map(([n,P])=>[n,P(r)]))}))};
}
function checks(){
let r=sweep(24,5e-7),training=r.filter(x=>x.request===.95), a=new Map(training.map(x=>[x.d,x]));
let models={
 static_no_exponent:x=>target(a.get(x.d)).map(v=>v*x.mu/a.get(x.d).mu),
 static_depth20:x=>target(a.get(x.d)).map(v=>v*x.mu/a.get(x.d).mu*Math.exp(-((x.d/x.mu/20)**2)+((x.d/a.get(x.d).mu/20)**2))),
 leaf_normal_static:x=>target(a.get(x.d)).map(v=>v*x.mu/a.get(x.d).mu),
 leaf_ray_static:x=>target(a.get(x.d)).map((v,c)=>v*x.mu/a.get(x.d).mu*leaf(x.d/x.mu,c)/leaf(x.d/a.get(x.d).mu,c))
}; let metrics=Object.fromEntries(Object.entries(models).map(([k,p])=>{let e=r.filter(x=>x.request!==.95).flatMap(x=>p(x).map((v,c)=>v-target(x)[c]));return [k,Math.sqrt(e.reduce((s,v)=>s+v*v,0)/e.length)]}));
let fine=sweep(24,2.5e-7),maxdiff=Math.max(...r.flatMap((x,i)=>x.tview.map((v,c)=>Math.abs(v-fine[i].tview[c])))),energyMax=Math.max(...r.flatMap(x=>x.r.map((v,c)=>v+x.t[c])));
const diffuse=(n,thin)=>{let out=[];for(let d of [0.8,3,12])for(let c=0;c<3;c++){let s=slab(n,d,SS[c],SA[c],thin);let f=s.mu.map((u,j)=>flux(s,j));let T=f.reduce((v,x,j)=>v+2*s.mu[j]*s.w[j]*x.t,0),R=f.reduce((v,x,j)=>v+2*s.mu[j]*s.w[j]*x.r,0);out.push({d,c,R,T});}return out};
let lo=diffuse(16,5e-7),hi=diffuse(32,2.5e-7);let angular=Math.max(...lo.flatMap((x,i)=>[Math.abs(x.T-hi[i].T),Math.abs(x.R-hi[i].R)]));
return {metrics,maxdiff,energyMax,angular,lo,hi,maxTexture:Math.max(...training.flatMap(x=>target(x).map((v,c)=>v/native(x,c,4.847959388182353,0)))),maxTexture20:Math.max(...training.flatMap(x=>target(x).map((v,c)=>v/native(x,c,20,0))))};
}
console.log(JSON.stringify({fit:fit(sweep(24,5e-7)),controls:checks()},null,2));
