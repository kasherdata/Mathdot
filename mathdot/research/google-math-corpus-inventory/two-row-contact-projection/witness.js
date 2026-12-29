// Two-row frictionless frozen linear contact projection in mass-normalized coordinates.
// Run with node witness.js. Independent 2D reference uses geometric intersection.
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0), norm=a=>Math.sqrt(dot(a,a));
const add=(a,b,s=1)=>a.map((x,i)=>x+s*b[i]), scale=(a,s)=>a.map(x=>s*x);
const tol=1e-10;
function exact2(a,b,r,s) {
  const c=dot(a,b),det=1-c*c;
  if(det<1e-6) return null; // deliberately refuse ill-conditioned/dependent rows
  if(r<=0&&s<=0)return [0,0];
  if(r>=0&&c*r>=s)return [r,0];
  if(s>=0&&c*s>=r)return [0,s];
  let l=[(r-c*s)/det,(s-c*r)/det];
  if(l.some(x=>x<0)||Math.max(r-l[0]-c*l[1],s-c*l[0]-l[1])>tol*(1+Math.abs(r)+Math.abs(s)))return null;
  return l;
}
function ref2(a,b,r,s) {
 let candidates=[[0,0],scale(a,r),scale(b,s)];
 let det=a[0]*b[1]-a[1]*b[0];
 if(Math.abs(det)>1e-13)candidates.push([(r*b[1]-s*a[1])/det,(s*a[0]-r*b[0])/det]);
 return candidates.filter(x=>dot(a,x)>=r-tol*(1+norm(x))&&dot(b,x)>=s-tol*(1+norm(x))).sort((x,y)=>dot(x,x)-dot(y,y))[0]||null;
}
function pgs(c,r,s,k,l=[0,0]) {
 l=l.slice(); for(let i=0;i<k;i++){l[0]=Math.max(0,r-c*l[1]);l[1]=Math.max(0,s-c*l[0]);}return l;
}
let rng=m=>()=>{m=(Math.imul(m,1664525)+1013904223)>>>0;return m/4294967296};
const sweeps=[1,2,4,8,16,32];
function run(seed,N) {
 const random=rng(seed), U=(a,b)=>a+(b-a)*random();
 let results={};
 for(let regime of ['acute','obtuse','orthogonal','near_parallel','near_opposite','duplicate','infeasible','mixed']) {
  let out={n:0,adm:0,refused:0,oracleInfeasible:0,maxError:0,maxFejerExcess:0,baseline:sweeps.map(k=>({k,warmErr:0,coldErr:0,warmViol:0,coldViol:0,warmPass:0,coldPass:0}))};
  for(let j=0;j<N;j++) {
   let theta=regime==='acute'?U(.05,1.3):regime==='obtuse'?U(1.85,3.05):regime==='orthogonal'?U(1.45,1.7):regime==='near_parallel'?U(1e-5,1e-4):regime==='near_opposite'?Math.PI-U(1e-5,1e-4):regime==='duplicate'?0:regime==='infeasible'?Math.PI:U(.03,3.11);
   let phi=U(-Math.PI,Math.PI),a=[Math.cos(phi),Math.sin(phi)],b=[Math.cos(phi+theta),Math.sin(phi+theta)],c=dot(a,b);
   if(regime==='duplicate') b=a.slice();
   if(regime==='infeasible'){b=scale(a,-1);c=-1;}
   let prev=out.baseline.map(()=>[0,0]);
   for(let t=0;t<10;t++){
    let r=U(-1,1),s=U(-1,1);
    // persistent warm sequence, offset bounded smooth change after initial frame
    if(t>0){r=last[0]+U(-.06,.06);s=last[1]+U(-.06,.06);}
    if(regime==='infeasible'){r=.5;s=.5;}
    var last=[r,s];out.n++;
    let ref=ref2(a,b,r,s), l=exact2(a,b,r,s);
    if(!ref)out.oracleInfeasible++;
    if(!l){out.refused++;continue;}
    if(!ref) throw Error('false admission');
    out.adm++;let x=add(scale(a,l[0]),b,l[1]),den=1+norm(ref);
    out.maxError=Math.max(out.maxError,norm(add(x,ref,-1))/den);
    // choose a feasible reference plus outward step satisfying both constraints
    let z=add(ref,add(a,b),U(0,2)), eta=U(.01,1.99);
    let excess=dot(add(scale(x,eta),z,-1),add(scale(x,eta),z,-1))-dot(z,z)+eta*(2-eta)*dot(x,x);
    out.maxFejerExcess=Math.max(out.maxFejerExcess,excess/(1+dot(z,z)));
    for(let i=0;i<sweeps.length;i++){
     let q=out.baseline[i],cc=pgs(c,r,s,q.k),ww=pgs(c,r,s,q.k,prev[i]);prev[i]=ww;
     for(let [k,v] of [['cold',cc],['warm',ww]]){let y=add(scale(a,v[0]),b,v[1]),e=norm(add(y,ref,-1))/den,vi=Math.max(0,r-dot(a,y),s-dot(b,y))/den;q[k+'Err']+=e;q[k+'Viol']+=vi;q[k+'Pass']+=+(e<1e-5&&vi<1e-5);}
    }
   }
  }
  for(let q of out.baseline)for(let k of ['coldErr','warmErr','coldViol','warmViol'])q[k]/=Math.max(1,out.adm);
  results[regime]=out;
 }
 return results;
}
const result={design:run(154354,200),heldout:run(89763241,200)};
console.log(JSON.stringify(result,null,2));