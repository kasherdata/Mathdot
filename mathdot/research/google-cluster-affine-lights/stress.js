const {att,bounds,matrix}=require('./model.js');
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.hypot(...a),sub=(a,b)=>a.map((x,i)=>x-b[i]),unit=a=>a.map(x=>x/norm(a));
function run(seed,N=20000){
 let s=seed;const r=()=>((s=(Math.imul(s,1664525)+1013904223)>>>0)/4294967296),v=()=>unit([r()-.5,r()-.5,r()-.5]);
 let max0=0,max1=0,viol0=0,viol1=0,refused=0,accepted=0;
 for(let k=0;k<N;k++){const d=8*r(),rcenter=10**(-3+6*r()),rho=rcenter*(.001+.7*r()),rad=rcenter*(.7+2*r());
  const a=rcenter-rho,b=rcenter+rho;if(a<=1e-4||b>=rad||att(b,rad,d)<=1.01*2**-14){refused++;continue;}
  const u=v(),L={p:u.map(x=>x*rcenter),R:rad,d},p=v().map(x=>x*rho),F=matrix(L),R=sub(L.p,p),dr=norm(R),exact=R.map(x=>x/dr*att(dr,rad,d));
  const approx=F.F.map((x,i)=>x+dot(F.J[i],p)),D=bounds(a,b,rad,d);
  const e0=norm(sub(F.F,exact)),e1=norm(sub(approx,exact)),b0=D.D*rho,b1=D.H*rho*rho/2;
  max0=Math.max(max0,e0/b0);max1=Math.max(max1,e1/b1);
  if(e0>b0*(1+1e-11)+1e-13)viol0++;if(e1>b1*(1+1e-11)+1e-13)viol1++;
  accepted++;
 }
 return {seed,N,accepted,refused,max0,max1,viol0,viol1};
}if(typeof module!=='undefined')module.exports={run};
