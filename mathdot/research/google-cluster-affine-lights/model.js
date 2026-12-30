// Independent light aggregation experiment. Ideal linear Lambert radiance, not native timing.
const PI=Math.PI, dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0), norm=a=>Math.hypot(...a), add=(a,b)=>a.map((x,i)=>x+b[i]), sub=(a,b)=>a.map((x,i)=>x-b[i]), mul=(a,s)=>a.map(x=>x*s), unit=a=>mul(a,1/norm(a)), clamp=(x,a,b)=>Math.max(a,Math.min(b,x)), zeros=()=>[0,0,0], maxabs=a=>Math.max(...a.map(Math.abs)), HMIN=2**-14;
const axes=[[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]];
function att(r,R,d){return Math.max(1-(r/R)**4,0)**2*Math.max(r,1e-4)**(-d);}
function deriv(r,R,d){const a=1-(r/R)**4,F=a*a,Fp=-8*r**3/R**4*a;return (Fp-d*F/r)*r**(-d);}
function bounds(r0,r1,R,d){
 const F=(1-(r0/R)**4)**2, F1=8*r1**3/R**4*(1-(r0/R)**4),F2=24*r1**2/R**4+56*r1**6/R**8;
 const A=F*r0**(-d),A1=(F1+d*F/r0)*r0**(-d),A2=(F2+2*d*F1/r0+d*(d+1)*F/r0**2)*r0**(-d);
 return {A,A1,H:A2+2*A1/r0+2/Math.sqrt(3)*A/r0**2,D:Math.max(A1,A/r0)};
}
function exact(L,p,n){const v=sub(L.p,p),r=norm(v);if(!(r>0))return zeros();const a=att(r,L.R,L.d);if(a<=HMIN)return zeros();return mul(L.c,a*Math.max(dot(n,mul(v,1/r)),0)/PI);}
function matrix(L){const r=norm(L.p),u=mul(L.p,1/r),A=att(r,L.R,L.d),A1=deriv(r,L.R,L.d);
 return {u,F:mul(u,A),J:u.map((x,i)=>u.map((y,j)=>-(A1*x*y+A/r*((i===j?1:0)-x*y))))};
}
function build(Ls,rho){
 let group=axes.map(axis=>({axis,ls:[],beta:0,e0:zeros(),e1:zeros(),M:Array.from({length:3},zeros),J:Array.from({length:3},()=>Array.from({length:3},zeros))})),remain=[],drop=[];
 let binned=Ls.filter(l=>norm(l.p)<=l.R+rho);
 for(const L of binned){let r=norm(L.p),r0=r-rho,r1=r+rho;
  // For exact omission, abs color also guards negative radiance; unsupported features not dropped.
  let maxA=att(Math.max(0,r0),L.R,L.d),ub=L.c.map(c=>Math.abs(c)*maxA/PI);
  if(!L.special)drop.push({L,ub});
  if(L.special||L.c.some(c=>c<0)||L.d<0||!(r0>1e-4)||!(r1<L.R)||!(att(r1,L.R,L.d)>1.01*HMIN)){remain.push(L);continue;}
  const {u,F,J}=matrix(L),k=axes.reduce((a,b,i)=>dot(u,b)>dot(u,axes[a])?i:a,0),g=group[k];
  const beta=Math.acos(clamp(dot(u,g.axis),-1,1))+Math.asin(rho/r);
  if(beta>=PI/2-1e-9){remain.push(L);continue;}
  const B=bounds(r0,r1,L.R,L.d);g.beta=Math.max(g.beta,beta);g.ls.push(L);
  for(let c=0;c<3;c++){const w=L.c[c]/PI;g.M[c]=add(g.M[c],mul(F,w));g.e0[c]+=w*B.D*rho;g.e1[c]+=w*B.H*rho*rho/2;for(let i=0;i<3;i++)g.J[c][i]=add(g.J[c][i],mul(J[i],w));}
 }
 return {groups:group.filter(g=>g.ls.length),remain,drop,binned};
}
const sum=(Ls,p,n)=>Ls.reduce((s,l)=>add(s,exact(l,p,n)),zeros());
function evalGroups(B,p,n,eps,mode){
 let value=sum(B.remain,p,n),err=zeros(),evals=B.remain.length,back=0,ag0=0,ag1=0,cone=0;
 const front=[];
 for(const g of B.groups){const v=dot(g.axis,n),s=Math.sin(g.beta);cone++;
  if(v< -s-1e-12){back+=g.ls.length;continue;}
  if(v>s+1e-12)front.push(g);
  else {value=add(value,sum(g.ls,p,n));evals+=g.ls.length;}
 }
 // Prefer cheap zeroth moment where it fits, then first moment if selected. Per-group threshold proxy.
 front.sort((a,b)=>maxabs(mode==='zero'?a.e0:a.e1)/a.ls.length-maxabs(mode==='zero'?b.e0:b.e1)/b.ls.length);
 for(const g of front){let order=-1;
  if(mode==='affineOnly'&&g.ls.length>=8&&maxabs(add(err,g.e1))<=eps)order=1;
  else if(mode!=='cone'&&g.ls.length>=4&&maxabs(add(err,g.e0))<=eps)order=0;
  else if(mode!=='zero'&&mode!=='cone'&&g.ls.length>=8&&maxabs(add(err,g.e1))<=eps)order=1;
  if(order<0){value=add(value,sum(g.ls,p,n));evals+=g.ls.length;continue;}
  let v=g.M.map((a,c)=>dot(n,order?add(a,g.J[c].map(r=>dot(r,p))):a));
  // clamp tiny/approx negative: true front radiance >=0, clamping cannot increase abs error.
  value=add(value,v.map(x=>Math.max(x,0)));
  err=add(err,order?g.e1:g.e0);if(order)ag1++;else ag0++;
 }
 return {value,err,evals,back,ag0,ag1,cone};
}
function evalDrop(B,p,n,eps,cone=false){
 const omitted=new Set();let err=zeros(),value=zeros(),evals=0;
 // Strong static individual contribution upper bounds, no per-light fragment geometry cost for pruning.
 let d=B.drop.slice().sort((a,b)=>maxabs(a.ub)-maxabs(b.ub));
 for(const a of d)if(maxabs(add(err,a.ub))<=eps){err=add(err,a.ub);omitted.add(a.L);}
 let back=0,excluded=new Set();if(cone)for(const g of B.groups){if(dot(g.axis,n)<-Math.sin(g.beta)-1e-12)for(const L of g.ls){if(!omitted.has(L))back++;excluded.add(L);}}
 for(const L of B.binned)if(!omitted.has(L)&&!excluded.has(L)){value=add(value,exact(L,p,n));evals++;}
 return {value,err,evals,back,ag0:0,ag1:0,cone:cone?B.groups.length:0};
}
function scene(seed,kind,rho,N=256){
 let s=seed;const rnd=()=>((s=(Math.imul(s,1664525)+1013904223)>>>0)/4294967296),sphere=()=>unit([rnd()-.5,rnd()-.5,rnd()-.5]);
 let lights=[];
 for(let j=0;j<N;j++){
  let dir=kind==='random'?sphere():unit(add(axes[j%6],mul(sphere(),kind==='grazing'?.08:.25))),r=8+12*rnd(),R=r*(1.5+rnd()),d=kind==='colored'?3*rnd():1+1.5*rnd();
  if(kind==='near'){r=.15+3*rnd();R=r*(.9+1.5*rnd());}
  if(kind==='edge'){r=3+6*rnd();R=r+rho*(rnd()-.5);}
  if(kind==='mixed'&&j%3===0){r=.1+2*rnd();R=r*2;}
  if(kind==='tiny'){r=1+3*rnd();R=r*.5;}
  const a=att(r,R,d),w=(.004+.008*rnd())/Math.max(.001,a),c=Array.from({length:3},()=>w*(.1+.9*rnd()));
  const special=kind==='mixed'&&j%7===0;
  if(kind==='mixed'&&j%11===0)c[0]=-c[0];
  lights.push({p:mul(dir,r),R,d,c,special});
 }
 return {lights,rnd,sphere};
}
function run(seed,kind,rho,eps,N=256,Q=192){
 const S=scene(seed,kind,rho,N),B=build(S.lights,rho),R={seed,kind,rho,eps,N,Q,binned:B.binned.length,remaining:B.remain.length,groups:B.groups.map(g=>({N:g.ls.length,beta:g.beta,e0:g.e0,e1:g.e1})),models:{},baseBinError:0,referenceMax:0};
 for(const k of ['drop','coneDrop','cone','zero','affine','affineOnly'])R.models[k]={evals:0,back:0,ag0:0,ag1:0,cone:0,errMax:0,errSq:0,certMax:0,viol:0,admit:0};
 for(let k=0;k<Q;k++){
  let p=mul(S.sphere(),rho*Math.cbrt(S.rnd())),n=kind==='grazing'?unit([1e-4*(S.rnd()-.5),S.rnd()-.5,S.rnd()-.5]):S.sphere();
  const full=sum(S.lights,p,n),bin=sum(B.binned,p,n);R.baseBinError=Math.max(R.baseBinError,maxabs(sub(full,bin)));R.referenceMax=Math.max(R.referenceMax,maxabs(full));
  for(const [name,f] of [['drop',()=>evalDrop(B,p,n,eps)],['coneDrop',()=>evalDrop(B,p,n,eps,true)],['cone',()=>evalGroups(B,p,n,eps,'cone')],['zero',()=>evalGroups(B,p,n,eps,'zero')],['affine',()=>evalGroups(B,p,n,eps,'affine')],['affineOnly',()=>evalGroups(B,p,n,eps,'affineOnly')]]){let a=f(),r=R.models[name],e=absError(a.value,full);for(const prop of ['evals','back','ag0','ag1','cone'])r[prop]+=a[prop];r.errMax=Math.max(r.errMax,maxabs(e));r.errSq+=dot(e,e);r.certMax=Math.max(r.certMax,maxabs(a.err));if(e.some((x,i)=>x>a.err[i]+1e-10))r.viol++;if(a.ag0+a.ag1)r.admit++;}
 }
 for(const a of Object.values(R.models)){a.rmse=Math.sqrt(a.errSq/(3*Q));delete a.errSq;}
 return R;
}
const absError=(a,b)=>a.map((x,i)=>Math.abs(x-b[i]));
if(typeof module!=='undefined')module.exports={run,build,scene,exact,sum,evalGroups,evalDrop,att,bounds,matrix};
