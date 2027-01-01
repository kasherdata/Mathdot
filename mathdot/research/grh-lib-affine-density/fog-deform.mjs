function fog(){
let seed=20270101;function R(){seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return(seed>>>0)/4294967296};let U=(a,b)=>a+(b-a)*R();
const id=[1,0,0,0,1,0,0,0,1],dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.hypot(...a),mul=(a,b)=>Array.from({length:9},(_,k)=>{let i=k/3|0,j=k%3;return a[3*i]*b[j]+a[3*i+1]*b[j+3]+a[3*i+2]*b[j+6]}),tr=a=>a[0]+a[4]+a[8],det=a=>a[0]*(a[4]*a[8]-a[5]*a[7])-a[1]*(a[3]*a[8]-a[5]*a[6])+a[2]*(a[3]*a[7]-a[4]*a[6]),mv=(a,v)=>[dot(a.slice(0,3),v),dot(a.slice(3,6),v),dot(a.slice(6,9),v)];let rows={},bad=0,detDelta=0;
const ks=['isotropic','tracefree','shear','general'],qs=[.05,.15,.3,.5];
for(const k of ks)for(const q of qs)for(let t=0;t<300;t++){
 let E=Array.from({length:9},()=>U(-1,1));
 if(k==='isotropic'){let sign=R()<.5?-1:1;E=id.map(x=>sign*x)}
 if(k==='tracefree'){const a=tr(E)/3;E=E.map((x,i)=>x-a*id[i])}
 if(k==='shear')E=E.map((x,i)=>i===1||i===2||i===5?x:0);
 E=E.map(x=>x*q/norm(E));
 let F=E.map((x,i)=>x+id[i]);let d=det(F);if(!(d>0))throw Error('nonpositive');
 let E2=mul(E,E),detPoly=1+tr(E)+(tr(E)**2-tr(E2))/2+det(E);
 detDelta=Math.max(detDelta,Math.abs(d-detPoly));
 let v=[U(-1,1),U(-1,1),U(-1,1)];v=v.map(x=>x/norm(v));
 let l=norm(mv(F,v)),tau0=2**U(-5,2),T=tau0*l/d,alpha=-Math.expm1(-T),naive=-Math.expm1(-tau0*l);
 let pow=E.slice(),approx=0;
 for(let m=1;m<=4;m++){
  let b=3*q**(m+1)/((m+1)*(1-q));approx+=((m%2?1:-1)*tr(pow)/m);pow=mul(pow,E);
  let T0=tau0*l*Math.exp(-approx),a=-Math.expm1(-T0),alo=-Math.expm1(-T0*Math.exp(-b)),ahi=-Math.expm1(-T0*Math.exp(b));
  const ae=Math.abs(a-alpha),G=Math.max(a-alo,ahi-a),le=Math.abs(approx-Math.log(d));
  if(le>b+1e-12||alpha<alo-1e-12||alpha>ahi+1e-12||ae>G+1e-12)bad++;
  (rows[k+','+q+','+m]??=[]).push([ae,G,Math.abs(naive-alpha),le]);
 }
}
let agg=[];for(const q of [...qs,'all'])for(let m=1;m<=4;m++){let ar=Object.entries(rows).filter(([key])=>{let [k,Q,M]=key.split(',');return (q==='all'||+Q===q)&&+M===m}).flatMap(x=>x[1]);agg.push({q,m,n:ar.length,rmsError:Math.sqrt(ar.reduce((s,r)=>s+r[0]*r[0],0)/ar.length),maxError:Math.max(...ar.map(r=>r[0])),boundAdmit:ar.filter(r=>r[1]<=1/255).length,observedPass:ar.filter(r=>r[0]<=1/255).length,uncorrectedRMS:Math.sqrt(ar.reduce((s,r)=>s+r[2]*r[2],0)/ar.length),uncorrectedOver1Code:ar.filter(r=>r[2]>1/255).length})}
return{agg,bad,detDelta}
}
console.log(JSON.stringify(fog(),null,2));
