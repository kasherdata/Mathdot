// Synthetic scalar axial-glint experiment, not a physical hair BSDF.
const P=Math.PI,N=192,K=4,Q=31,eps=1e-5;let seed=9328753;const rng=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/2**32);
const F=process.argv.includes("--double")||process.argv.includes("--input-only") ? x=>x : Math.fround; const QF=process.argv.includes("--double")?x=>x:Math.fround;
const add=(a,b)=>[F(a[0]+b[0]),F(a[1]+b[1])],sub=(a,b)=>[F(a[0]-b[0]),F(a[1]-b[1])],mul=(a,b)=>[F(F(a[0]*b[0])-F(a[1]*b[1])),F(F(a[0]*b[1])+F(a[1]*b[0]))],conj=a=>[a[0],-a[1]],abs2=a=>F(F(a[0]*a[0])+F(a[1]*a[1])),sc=(a,x)=>[F(a[0]*x),F(a[1]*x)],div=(a,b)=>sc(mul(a,conj(b)),F(1/abs2(b))),unit=t=>[F(Math.cos(t)),F(Math.sin(t))];
function rec(c){let a=[[0,0]],E=1,mx=0;for(let k=1;k<=K;k++){let d=c[k];for(let j=1;j<k;j++)d=sub(d,mul(a[j],c[k-j]));let r=sc(d,F(1/E));let rr=abs2(r);mx=Math.max(mx,rr);if(!(rr<1))return null;let b=[[0,0]];for(let j=1;j<k;j++)b[j]=sub(a[j],mul(r,conj(a[k-j])));b[k]=r;a=b;E=F(E*F(1-rr));}let b=[];for(let k=0;k<K;k++){b[k]=c[k];for(let j=1;j<=k;j++)b[k]=sub(b[k],mul(a[j],c[k-j]));}return {a,b,mx,E}}
function predict(ar,z){if(!ar)return 0;let A=[0,0],B=[0,0];for(let j=K;j>=1;j--)A=mul(add(A,ar.a[j]),z);for(let j=K-1;j>=0;j--)B=add(mul(B,z),ar.b[j]);return F(F(2*div(B,sub([1,0],A))[0])-1)}
function ori(a){let c=[[1,0]],hist=Array(8).fill(0);for(let k=1;k<=K;k++){let u=[0,0];for(let t of a)u=add(u,unit(k*t));c[k]=sc(u,1/N)}for(let t of a){let v=(t/(2*P)*8)%8;if(v<0)v+=8;let b=Math.floor(v),w=v-b;hist[b]+=(1-w)/N;hist[(b+1)%8]+=w/N;}return {c,hist}}
function exact(t,phi,r){return (1-r)**2/((1-r)**2+2*r*(1-Math.cos(t-phi)))}
function est(a,phi,r){let {c,hist}=a,z=sc(unit(-phi),r),u=[1,0],f=1,fe=1;for(let k=1;k<=K;k++){u=mul(u,z);let b=2*mul(c[k],u)[0];f+=b;fe+=(1-k/(K+1))*b;}let C=(1-r)/(1+r),h=0;for(let k=0;k<8;k++)h+=hist[k]*exact(k*P/4,phi,r);return [h,Math.max(0,f*C),fe*C,predict(a.ar,z)*C,predict(a.ar32,z)*C]}
function cluster4(a){let v=a.map(t=>((t%(2*P))+2*P)%(2*P)).sort((x,y)=>x-y),gap=-1,g=0;for(let i=0;i<N;i++){let d=(i+1===N?v[0]+2*P:v[i+1])-v[i];if(d>gap){gap=d;g=(i+1)%N}}v=v.slice(g).concat(v.slice(0,g).map(t=>t+2*P));let ctr=Array.from({length:4},(_,j)=>v[Math.floor((j+.5)*N/4)]);let mass;for(let step=0;step<12;step++){let sums=Array.from({length:4},()=>[0,0]);mass=Array(4).fill(0);for(let t of a){let j=0,d=Infinity;for(let k=0;k<4;k++){let x=1-Math.cos(t-ctr[k]);if(x<d){j=k;d=x}}sums[j]=add(sums[j],unit(t));mass[j]++;}for(let j=0;j<4;j++)if(mass[j])ctr[j]=Math.atan2(sums[j][1],sums[j][0]);}return ctr.map((t,j)=>[t,mass[j]/N])}
function c4eval(c,phi,r){return c.reduce((z,[t,w])=>z+w*exact(t,phi,r),0)}

seed=802119;let results={};
for(let family of ["point","narrow","two","four","mixed"]){
let st={fit_fail:0,fit_ok:0,nonfinite:0,bad_bounds:0,worst_error:0,sum_sq:0,comparisons:0,most_negative:0,max_over:0};
for(let case_id=0;case_id<2000;case_id++){
let phase=2*P*rng(),span=Math.pow(10,-6+6*rng()),theta=[phase,phase+2*P*rng(),phase+2*P*rng(),phase+2*P*rng()];
let a=Array.from({length:N},(_,i)=>{let u=(i+.5)/N;switch(family){case "point":return phase;case "narrow":return phase+span*(2*u-1);case "two":return theta[i%2];case "four":return theta[i%4];default:return i<150?phase+span*Math.sin(2*P*u):phase+2*P*u;}});
let c=[[1,0]];
for(let k=1;k<=K;k++){let r=0,j=0;for(let t of a){r+=Math.cos(k*t);j+=Math.sin(k*t);}c.push([QF(r*(1-eps)/N),QF(j*(1-eps)/N)]);}
let model=rec(c);if(!model){st.fit_fail++;continue;} st.fit_ok++;
for(let rho of [.93,.98,.995,.999])for(let q=0;q<12;q++){
let phi=q===0?phase:phase+(2*P*q/12)+span*(rng()-.5),actual=a.reduce((z,t)=>z+exact(t,phi,rho),0)/N;
let value=F(predict(model,sc(unit(-phi),F(rho)))*F((1-rho)/(1+rho)));
if(!Number.isFinite(value)){st.nonfinite++;continue;} if(value < -1e-6 || value > 1+1e-6)st.bad_bounds++;st.most_negative=Math.min(st.most_negative,value);st.max_over=Math.max(st.max_over,value-1);let error=value-actual;st.worst_error=Math.max(st.worst_error,Math.abs(error));st.sum_sq+=error*error;st.comparisons++;
}}
st.rmse=Math.sqrt(st.sum_sq/st.comparisons);delete st.sum_sq;results[family]=st;}
console.log(JSON.stringify(results,null,2));
