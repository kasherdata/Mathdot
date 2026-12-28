// GGX visible normal sampling QA, v1.0; AI-agent-authored standalone synthetic witness.
// Reference: Heitz, JCGT 7(4), 2018, https://jcgt.org/published/0007/04/01/.
// Run: node ggx_vndf_witness.mjs . No external libraries. Timing is host JS only.
// The fixed radial probabilities in witness() are the independently executed
// 16384-azimuth output of reflected(); both numerical reports are printed below.
// A Gaussian z statistic is only descriptive for rare Bernoulli events.
function reflected(){
 const fx=[[.45,.45,[0,0,1]],[.1,.8,[.65,.35,.6745]],[.8,.06,[.91,.414,.001]],[.015,.35,[.85,.52678,1e-6]],[.9,.9,[.98,.1,.17]],[.04,.7,[0,0,1]]];
 function calc(ax,ay,v,np){
  let den=Math.hypot(...v);v=v.map(x=>x/den);
  const K=2/(v[2]+Math.hypot(v[2],ax*v[0],ay*v[1]));
  function primitive(t,B){
   let s=Math.sin(t),x=t*Math.cos(t); // stable theta-sin(theta)cos(theta)
   let f=t<.005?(2/3)*t**3-(2/15)*t**5+(4/315)*t**7:t-s*Math.cos(t);
   return K*(v[2]*s*s+B*f);
  }
  let mass=0,valid=0;
  for(let j=0;j<np;j++){
   let p=(j+.5)*2*Math.PI/np,co=Math.cos(p),si=Math.sin(p),B=v[0]*ax*co+v[1]*ay*si,A=(ax*co)**2+(ay*si)**2;
   let tvis=B<0?Math.atan(v[2]/-B):Math.PI/2;
   let q=Math.hypot(B,v[2]*Math.sqrt(A));
   let rc=B>=0?(B+q)/(v[2]*A):v[2]/(q-B);
   mass+=primitive(tvis,B)/np;valid+=primitive(Math.min(tvis,Math.atan(rc)),B)/np;
  }
  return {mass,p:valid/mass}
 }
 return fx.map(([ax,ay,v],i)=>{let low=calc(ax,ay,v,4096),hi=calc(ax,ay,v,16384);return {i,low,hi,delta:Math.abs(low.p-hi.p)}})
}
function witness(){
 const TAU=2*Math.PI, dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],norm=a=>{const l=Math.hypot(...a);return a.map(x=>x/l)},cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
 const fixtures=[[.45,.45,[0,0,1]],[.1,.8,[.65,.35,.6745]],[.8,.06,[.91,.414,.001]],[.015,.35,[.85,.52678,1e-6]],[.9,.9,[.98,.1,.17]],[.04,.7,[0,0,1]]];
 const seeds=[0x71A9C31B,0xE2B47035], N=40000;
 function rng(s){let x=s>>>0;return ()=>{x^=x<<13;x^=x>>>17;x^=x<<5;return ((x>>>0)+.5)/4294967296}}
 function sample(ax,ay,v,u,w){
  const vh=norm([ax*v[0],ay*v[1],v[2]]), xy=Math.hypot(vh[0],vh[1]);
  const ex=xy>0?[-vh[1]/xy,vh[0]/xy,0]:[1,0,0],ey=cross(vh,ex);
  const r=Math.sqrt(u), p=TAU*w, x=r*Math.cos(p), y=r*Math.sin(p);
  const blend=(1+vh[2])/2, yy=(1-blend)*Math.sqrt(Math.max(0,1-x*x))+blend*y, z=Math.sqrt(Math.max(0,1-x*x-yy*yy));
  return norm([ax*(x*ex[0]+yy*ey[0]+z*vh[0]),ay*(x*ex[1]+yy*ey[1]+z*vh[1]),Math.max(0,x*ex[2]+yy*ey[2]+z*vh[2])]);
 }
 function ndf(ax,ay,u,w){let q=Math.sqrt(u/(1-u)),p=TAU*w;return norm([ax*q*Math.cos(p),ay*q*Math.sin(p),1])}
 function features(m,v){let d=dot(m,v);return [m[0],m[1],m[2],m[0]*m[0],m[1]*m[1],d,2*d*m[2]>v[2]?1:0]}
 // Derive independent angular quadrature in scaled slope polar coords.
 // Ordinary GGX projected slope law has radial density 2 sin(t) cos(t)
 // at r=tan t; multiply by visibility projected-area ratio; cancel cos(t).
 function oracle(ax,ay,v,nt,np){
  const K=2/(v[2]+Math.hypot(v[2],ax*v[0],ay*v[1])),h=(Math.PI/2)/nt,dp=TAU/np;
  let s=Array(7).fill(0),s2=Array(7).fill(0),mass=0;
  for(let i=0;i<nt;i++){
   const t=(i+.5)*h,si=Math.sin(t),co=Math.cos(t);
   for(let j=0;j<np;j++){let p=(j+.5)*dp,cp=Math.cos(p),sp=Math.sin(p),m=norm([ax*si*cp,ay*si*sp,co]);
    const weight=2*si*K*Math.max(0,v[2]*co+ax*v[0]*si*cp+ay*v[1]*si*sp)*h/np;
    mass+=weight;let q=features(m,v);for(let k=0;k<7;k++){s[k]+=weight*q[k];s2[k]+=weight*q[k]*q[k]}
   }
  }
  return {mass,mean:s.map(x=>x/mass),var:s2.map((x,k)=>Math.max(0,x/mass-(s[k]/mass)**2))}
 }
 function empirical(ax,ay,v,seed,negative){
  let R=rng(seed),s=Array(7).fill(0),back=0,invalid=0,t0=Date.now();
  for(let i=0;i<N;i++){let u=R(),w=R(),m=negative?ndf(ax,ay,u,w):sample(ax,ay,v,u,w);
    if(m.some(x=>!Number.isFinite(x))||m[2]<0||Math.abs(Math.hypot(...m)-1)>1e-12)invalid++;
    if(dot(m,v)<-1e-12)back++;
    let f=features(m,v);for(let k=0;k<7;k++)s[k]+=f[k]
  }
  return {mean:s.map(x=>x/N),back,invalid,ms:Date.now()-t0}
 }
 return fixtures.map(([ax,ay,view],ix)=>{
  let v=norm(view),low=oracle(ax,ay,v,96,192),high=oracle(ax,ay,v,240,480);
  let conv=high.mean.map((x,k)=>Math.abs(x-low.mean[k]));
  high.mean[6]=[0.8316008316010209,0.7901348182354573,0.9995585929349003,0.9999996679773653,0.869201492108381,0.818577320398112][ix];high.var[6]=high.mean[6]*(1-high.mean[6]);conv[6]=[1.4077627952246985e-13,3.552713678800501e-15,5.476905817758393e-9,1.957323192414151e-13,5.773159728050814e-15,3.9968028886505635e-15][ix];
  let reps=seeds.map(seed=>{let a=empirical(ax,ay,v,seed,false),b=empirical(ax,ay,v,seed,true);
   const stat=x=>({ms:x.ms,back:x.back,invalid:x.invalid,reflectValid:x.mean[6],maxAbs:Math.max(...x.mean.map((z,k)=>Math.abs(z-high.mean[k]))),maxZ:Math.max(...x.mean.map((z,k)=>Math.abs(z-high.mean[k])/(Math.sqrt(high.var[k]/N)+conv[k]+1e-12))),absZs:x.mean.map((z,k)=>Math.abs(z-high.mean[k])/(Math.sqrt(high.var[k]/N)+conv[k]+1e-12))});
   return {seed,vndf:stat(a),ndf:stat(b)}});
  return {ix,ax,ay,vz:v[2],mass:high.mass,massDelta:Math.abs(high.mass-low.mass),maxOracleDelta:Math.max(...conv),oracleReflectValid:high.mean[6],reps}
 })
}
console.log(JSON.stringify({radial:reflected(),sample:witness()},null,2));
