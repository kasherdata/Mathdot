const {build,scene,sum,evalGroups,att}=require('./model.js');
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.hypot(...a),max=a=>Math.max(...a.map(Math.abs)),sub=(a,b)=>a.map((x,i)=>x-b[i]),f=Math.fround;
function half(x){if(!Number.isFinite(x)||Math.abs(x)>65519)return Math.sign(x)*Infinity;if(x===0)return x;let a=Math.abs(x),step=2**Math.max(-24,Math.floor(Math.log2(a))-10),v=a/step,l=Math.floor(v),r=v-l,q=l+(r>.5||(r===.5&&l%2===1)?1:0);return Math.sign(x)*q*step;}
function hsum(B,p,n){
 const N=n.map(half),v=[0,0,0];
 for(const L of B.binned){let d=sub(L.p,p),r=norm(d),A=half(att(r,L.R,L.d));if(!(A>2**-14)||!(r>0))continue;
  let u=d.map(x=>half(x/r)),nd=0;for(let i=0;i<3;i++)nd=half(nd+half(N[i]*u[i]));nd=Math.max(0,Math.min(nd,1));let br=half(nd*half(1/Math.PI));
  for(let c=0;c<3;c++)v[c]=half(v[c]+half(half(half(L.c[c])*br)*A));
 }return v;
}
function run(seed,kind,rho,eps,Q=128){
 const S=scene(seed,kind,rho,256),B=build(S.lights,rho);let pad=0;
 for(const g of B.groups){for(let c=0;c<3;c++){let m=g.M[c].map(f),j=g.J[c].map(v=>v.map(f));let mErr=norm(sub(m,g.M[c])),jErr=Math.hypot(...j.flatMap((v,i)=>sub(v,g.J[c][i])));g.e0[c]+=mErr;g.e1[c]+=mErr+rho*jErr;pad=Math.max(pad,mErr+rho*jErr);g.M[c]=m;g.J[c]=j;}}
 let maxHalfSource=0,maxCandidateToHalf=0,maxCandidateIdeal=0,viol=0,nonfinite=0;
 for(let k=0;k<Q;k++){let p=S.sphere().map(x=>x*rho*Math.cbrt(S.rnd())); // inside ball even independent radial draws
  let n=S.sphere(),y=sum(S.lights,p,n),h=hsum(B,p,n),a=evalGroups(B,p,n,eps,'affineOnly');
  if(h.some(x=>!Number.isFinite(x))){nonfinite++;continue;}
  maxHalfSource=Math.max(maxHalfSource,max(sub(y,h)));maxCandidateToHalf=Math.max(maxCandidateToHalf,max(sub(a.value,h)));maxCandidateIdeal=Math.max(maxCandidateIdeal,max(sub(a.value,y)));if(sub(a.value,y).some((x,i)=>Math.abs(x)>a.err[i]+1e-10))viol++;
 }
 return {seed,kind,rho,eps,Q,pad,maxHalfSource,maxCandidateToHalf,maxCandidateIdeal,viol,nonfinite};
}
if(typeof module!=='undefined')module.exports={run};
