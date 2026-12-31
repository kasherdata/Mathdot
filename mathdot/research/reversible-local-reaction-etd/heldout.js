// Generic reversible toy chemistry; no physical atmosphere calibration.
// State A,B,C,D,E,F. Reactions A+B<->C, C+D<->E, B<->D, E<->F.
const R=[[0,1,2],[2,3,4],[1,-1,3],[4,-1,5]];
const add=(x,y,h)=>x.map((v,i)=>v+h*y[i]);
const ok=x=>x.every(v=>Number.isFinite(v)&&v>=0);
function invariant(x){return [x[0]+x[2]+x[4]+x[5],x[1]+x[2]+x[3]+2*(x[4]+x[5])]}
function rhs(x,k,counts,J=false,skip=-1){
 counts.rhs++;let out=Array(6).fill(0),j=Array.from({length:6},()=>Array(6).fill(0));
 for(let q=0;q<4;q++){if(q===skip)continue;let [a,b,c]=R[q],kf=k[2*q],kb=k[2*q+1],rate=kf*x[a]*(b<0?1:x[b])-kb*x[c],idx=b<0?[a,c]:[a,b,c],sign=b<0?[-1,1]:[-1,-1,1];
  for(let p=0;p<idx.length;p++){let i=idx[p];out[i]+=sign[p]*rate;
   if(J){j[i][a]+=sign[p]*kf*(b<0?1:x[b]);if(b>=0)j[i][b]+=sign[p]*kf*x[a];j[i][c]-=sign[p]*kb;}}
 }
 return {out,j}
}
function pair(x,k,q,h,counts){
 counts.pair++;let y=x.slice(),[a,b,c]=R[q],kf=k[2*q],kb=k[2*q+1],S=x[a]+x[c],T=b<0?0:x[b]+x[c],u;
 if(b<0){let z=kf/(kf+kb)*S;u=z+(x[c]-z)*Math.exp(-(kf+kb)*h)}
 else{
  let beta=kb/kf,D=Math.sqrt((S-T)**2+2*beta*(S+T)+beta*beta),r1=2*S*T/(S+T+beta+D),r2=(S+T+beta+D)/2;
  let z=(x[c]-r1)/(x[c]-r2)*Math.exp(-kf*D*h);u=r1+(r1-r2)*z/(1-z)
 }
 y[c]=u;y[a]=S-u;if(b>=0)y[b]=T-u;
 return ok(y)?y:null;
}
function strang(x,k,h,counts){
 let y=x;for(let q of [0,1,2,3,3,2,1,0]){y=pair(y,k,q,h/2,counts);if(y===null)return null}return y
}
function rk4(x,k,h,c){
 let a=rhs(x,k,c).out,b=rhs(add(x,a,h/2),k,c).out,d=rhs(add(x,b,h/2),k,c).out,e=rhs(add(x,d,h),k,c).out;
 let y=x.map((v,i)=>v+h*(a[i]+2*b[i]+2*d[i]+e[i])/6);
 return ok(y)?y:null
}
function solve(A,b){
 A=A.map(a=>a.slice());b=b.slice();
 for(let i=0;i<6;i++){let p=i;for(let j=i+1;j<6;j++)if(Math.abs(A[j][i])>Math.abs(A[p][i]))p=j;
  if(Math.abs(A[p][i])<1e-15)return null;
  [A[i],A[p]]=[A[p],A[i]];[b[i],b[p]]=[b[p],b[i]];
  for(let j=i+1;j<6;j++){let u=A[j][i]/A[i][i];for(let m=i;m<6;m++)A[j][m]-=u*A[i][m];b[j]-=u*b[i]}}
 for(let i=5;i>=0;i--){for(let j=i+1;j<6;j++)b[i]-=A[i][j]*b[j];b[i]/=A[i][i]}
 return b
}
function mid(x,k,h,c){
 let y=x.slice();
 for(let it=0;it<12;it++){
  let z=x.map((v,i)=>(v+y[i])/2),{out,j}=rhs(z,k,c,true),res=y.map((v,i)=>v-x[i]-h*out[i]);
  if(Math.max(...res.map(Math.abs))<1e-12)return ok(y)?y:null;
  let M=j.map((r,i)=>r.map((v,j)=>(i===j?1:0)-h*v/2));c.solve++;
  let d=solve(M,res.map(x=>-x));if(!d)return null;y=add(y,d,1);if(!y.every(Number.isFinite))return null;
 }
 return null
}
// ETD2 integrates exact linear E<->F mode and applies explicit second-order
// interpolation to remaining slow reaction RHS. Only fast-isolated fixture uses it.
function etd(x,k,h,c){
 let l=k[6]+k[7],p=k[7]/l,s=l*h,em=Math.exp(-s),
 phi1=s<1e-5?1-s/2+s*s/6-s*s*s/24:-Math.expm1(-s)/s,
 phi2=s<1e-4?.5-s/6+s*s/24-s*s*s/120:(Math.expm1(-s)+s)/(s*s);
 function matrix(v,a,b){let y=v.map(x=>a*x),w=v[4]+v[5],d=v[4]-p*w;
  y[4]=a*p*w+b*d;y[5]=a*(1-p)*w-b*d;return y}
 let g0=rhs(x,k,c,false,3).out,pred=add(matrix(x,1,em),matrix(g0,1,phi1),h);
 if(!ok(pred))return null;
 let g1=rhs(pred,k,c,false,3).out;
 let y=add(pred,matrix(g1.map((v,i)=>v-g0[i]),.5,phi2),h);
 return ok(y)?y:null
}
function integrate(x,k,step,p,tol){
 let c={rhs:0,pair:0,solve:0,accept:0,reject:0},t=0,h=.05,history=[],init=invariant(x),maxDrift=0,min=Math.min(...x),y=x;
 for(let frame=1;frame<=20;frame++){
  let end=frame/20;
  while(t<end-1e-14){
   h=Math.min(h,end-t);if(h<1e-12||c.accept+c.reject>200000)return {failed:true,c};
   let full=step(y,k,h,c),half=step(y,k,h/2,c);if(half)half=step(half,k,h/2,c);
   let error=Infinity;
   if(full&&half)error=Math.max(...half.map((v,i)=>Math.abs(v-full[i])/((2**p-1)*tol*(.1+Math.max(Math.abs(y[i]),Math.abs(v))))));
   if(error<=1){y=half;t+=h;c.accept++;min=Math.min(min,...y);let inv=invariant(y);maxDrift=Math.max(maxDrift,...inv.map((v,i)=>Math.abs(v-init[i])))}
   else c.reject++;
   h*=Number.isFinite(error)?Math.max(.2,Math.min(2,.9*(Math.max(error,1e-10)**(-1/(p+1))))):.2;
  }
  history.push(y.slice())
 }
 return {c,history,min,maxDrift};
}
function rng(seed){let x=seed|0;return()=>{x^=x<<13;x^=x>>>17;x^=x<<5;return(x>>>0)/4294967296}}
function test(){
 let out=[];
 for(let family of ["moderate","fast_isolated","fast_coupled","imbalanced"])for(let seed=1;seed<=8;seed++){
  let r=rng(seed*1739),x=Array.from({length:6},()=>.03+.9*r()),k=Array.from({length:8},()=>.3+3*r());
  if(family==="fast_isolated"){k[6]*=1000;k[7]*=1000}
  if(family==="fast_coupled"){for(let i=0;i<6;i++)k[i]*=300}
  if(family==="imbalanced"){k[0]*=800;k[2]*=300;k[5]*=100;x[1]*=.0001}
  let ref=integrate(x,k,rk4,4,1e-10),reference2=integrate(x,k,mid,2,1e-8);
  if(ref.failed||reference2.failed)throw Error("reference failed");
  let maxdiff=(a,b)=>Math.max(...a.flatMap((q,i)=>q.map((v,j)=>Math.abs(v-b[i][j]))));
  let compare=maxdiff(ref.history,reference2.history);
  let result={family,seed,refChecks:compare,methods:{}};
  for(let [name,fn,p] of [["rk4",rk4,4],["mid",mid,2],["strang",strang,2],["etd2",etd,2]]){
   let a=integrate(x,k,fn,p,1e-5);
   result.methods[name]=a.failed?a:{c:a.c,min:a.min,maxDrift:a.maxDrift,error:maxdiff(ref.history,a.history)};
  }
  out.push(result)
 }
 return out
}
function heldout(){
 let out=[];
 for(let level of [100,1000,10000])for(let seed=41;seed<47;seed++){
  let r=rng(seed*3121),x=Array.from({length:6},()=>.001+1.2*r()),k=Array.from({length:8},()=>.2+3*r());
  k[6]*=level;k[7]*=level;
  let ratio=(k[6]+k[7])/(Math.max(...k.slice(0,6))*Math.max(1,x.reduce((s,v)=>s+v,0))),gate=ratio>=100;
  if(!gate){out.push({seed,level,ratio,gate});continue}
  let ref=integrate(x,k,mid,2,1e-9); // tighter independently solved midpoint reference
  if(ref.failed)throw Error("heldout reference failed");
  const maxdiff=(a,b)=>Math.max(...a.flatMap((q,i)=>q.map((v,j)=>Math.abs(v-b[i][j]))));
  let methods={},times={mid:[],etd2:[]};
  for(let order of [["mid","etd2"],["etd2","mid"],["mid","etd2"]])for(let name of order){
   let now=Date.now(),z=integrate(x,k,name==="mid"?mid:etd,2,1e-5);times[name].push(Date.now()-now);
   if(z.failed)throw Error("heldout method failed");
   methods[name]={error:maxdiff(ref.history,z.history),drift:z.maxDrift,min:z.min,c:z.c};
  }
  out.push({seed,level,ratio,gate,methods,times})
 }
 return out
}
console.log(JSON.stringify(heldout(),null,2));
