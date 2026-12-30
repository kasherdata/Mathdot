// Independent periodic normalized Gaussian lattice hybrid; source-inspired, CPU F64 only.
const PI=Math.PI, E=Math.exp, C=Math.cos, frac=x=>x-Math.round(x);
function tail(a,N,shift){let z=N+1-(shift?.5:0),r=E(-PI*a*(2*z+1));return 2*E(-PI*a*z*z)/(-Math.expm1(-PI*a*(2*z+1)))}
function total(a,shift){return Math.min(1+tail(a,0,shift),1/Math.sqrt(a)+(shift?3:1))}
function inv(A){let {a,b,c}=A,d=a*c-b*b;if(!(a>0&&c>0&&d>0))throw Error('not SPD');return {a:c/d,b:-b/d,c:a/d}}
const sw=A=>({a:A.c,b:A.b,c:A.a});
function reduce(A){
 let {a,b,c}=A,T=[1,0,0,1],d0=a*c-b*b;
 for(let i=0;i<24;i++){
  if(a>c){[a,c]=[c,a];[T[0],T[1]]=[T[1],T[0]];[T[2],T[3]]=[T[3],T[2]];}
  let mu=Math.round(b/a);if(mu===0)break;
  c=c-2*mu*b+mu*mu*a;b=b-mu*a;T[1]-=mu*T[0];T[3]-=mu*T[2];
  if(Math.max(...T.map(Math.abs))>256||!(c>0))return null;
 }
 let d=a*c-b*b;if(!(a>0&&c>0&&d>0&&Math.abs(d-d0)<=1e-7*d0&&Math.abs(T[0]*T[3]-T[1]*T[2])===1))return null;
 return {A:{a,b,c},T};
}
function transformUV(T,x,y){if(!T)return [x,y];let d=T[0]*T[3]-T[1]*T[2];return [frac((T[3]*x-T[1]*y)/d),frac((-T[2]*x+T[0]*y)/d)]}
function minN(a,shift,target){for(let n=0;n<=300;n++)if(tail(a,n,shift)<=target)return n;return null}
function plan(A,mode,tol,swap=false,T=null){
 // a,c are conditional precision factors, outer residual d=c-b²/a.
 let B=swap?sw(A):A,base=B,det=B.a*B.c-B.b*B.b;if(mode==='FF')B=inv(B);
 let a=B.a,d=(B.a*B.c-B.b*B.b)/B.a,b=B.b/a;
 if(!(a>0&&d>0))return null;
 let ii=mode==='FD'?1/a:a,oo=d,si=mode!=='FD',so=mode!=='FF',pref=mode==='DD'?Math.sqrt(det):mode==='FD'?Math.sqrt(d):1;
 let sumI=total(ii,si),sumO=total(oo,so),NI=minN(ii,si,tol/(2*pref*sumO)),NO=minN(oo,so,tol/(2*pref*sumI));if(NI===null||NO===null)return null;
 let bound=pref*(tail(ii,NI,si)*sumO+tail(oo,NO,so)*sumI),exp=0,cos=0;
 if(mode==='DD'){exp=(2*NO+1)*(2*NI+1)}
 if(mode==='FD'){exp=2*NO+1+NI;cos=(2*NO+1)*NI}
 if(mode==='FF'){exp=NO*(2*NI+1)+NI;cos=NO*(2*NI+1)+NI}
 return {mode,swap,T,base,det,a,b,d,NI,NO,bound,exp,cos,cost:exp+cos,pref}
}
function sepPlan(A,T,tol){
 if(A.b!==0)return null;
 const bounds=[A.a,A.c].map(a=>Math.min(Math.sqrt(a)*total(a,true),total(1/a,false)));
 let axes=[];
 for(let i=0;i<2;i++){let a=i===0?A.a:A.c,e=tol/(3*Math.max(1,bounds[1-i])),Nd=minN(a,true,e/Math.sqrt(a)),Nf=minN(1/a,false,e);
  let p=Nd===null?null:{mode:'D',a,N:Nd,bound:Math.sqrt(a)*tail(a,Nd,true),exp:2*Nd+1,cos:0};
  let q=Nf===null?null:{mode:'F',a,N:Nf,bound:tail(1/a,Nf,false),exp:Nf,cos:Nf};
  let b=[p,q].filter(Boolean).sort((a,b)=>a.exp+a.cos-b.exp-b.cos)[0];if(!b)return null;axes.push(b)
 }
 let [p,q]=axes,bound=p.bound*bounds[1]+q.bound*bounds[0]+p.bound*q.bound;
 return {mode:'SEP',T,swap:false,axes,bound,exp:p.exp+q.exp,cos:p.cos+q.cos,cost:p.exp+p.cos+q.exp+q.cos};
}
function evalAxis(p,x){x=frac(x);let sum=0;if(p.mode==='D'){for(let j=-p.N;j<=p.N;j++)sum+=E(-PI*p.a*(x+j)**2);return Math.sqrt(p.a)*sum}
 sum=1;for(let j=1;j<=p.N;j++)sum+=2*E(-PI*j*j/p.a)*C(2*PI*j*x);return sum
}
function evalPlan(p,x,y){
 if(p.mode==='SEP'){[x,y]=transformUV(p.T,x,y);return evalAxis(p.axes[0],x)*evalAxis(p.axes[1],y)}

 [x,y]=transformUV(p.T,x,y);if(p.swap)[x,y]=[y,x];x=frac(x);y=frac(y);
 let {mode,a,b,d,NI,NO,pref}=p,sum=0;
 if(mode==='DD'){for(let n=-NO;n<=NO;n++){let v=y+n,shift=frac(x+b*v),s=0;for(let m=-NI;m<=NI;m++)s+=E(-PI*a*(shift+m)**2);sum+=E(-PI*d*v*v)*s}return pref*sum}
 if(mode==='FD'){let coeff=Array.from({length:NI},(_,i)=>2*E(-PI*(i+1)**2/a));for(let n=-NO;n<=NO;n++){let v=y+n,z=frac(x+b*v),s=1;for(let k=1;k<=NI;k++)s+=coeff[k-1]*C(2*PI*k*z);sum+=E(-PI*d*v*v)*s}return pref*sum}
 // reciprocal lattice l>=0 using exact even symmetry (k,l)->(-k,-l)
 for(let j=1;j<=NI;j++)sum+=2*E(-PI*a*j*j)*C(2*PI*j*x);sum+=1;
 for(let l=1;l<=NO;l++){let shift=b*l,mid=Math.round(shift),r=shift-mid,s=0;
  for(let j=-NI;j<=NI;j++){let k=j-mid;s+=E(-PI*a*(j+r)**2)*C(2*PI*frac(k*x+l*y))}
  sum+=2*E(-PI*d*l*l)*s
 }
 return sum;
}
function candidates(A,tol,allowMixed,allowReduce){
 let aa=[{A,T:null}];if(allowReduce){let r=reduce(A);if(r)aa.push(r)}
 let out=[];for(let {A:B,T} of aa){let sp=sepPlan(B,T,tol);if(sp)out.push(sp)}for(let {A:B,T} of aa)for(let swap of [false,true])for(let m of allowMixed?['DD','FF','FD']:['DD','FF']){let p=plan(B,m,tol,swap,T);if(p)out.push(p)}
 return out.sort((a,b)=>a.cost-b.cost)
}
function mat(l,h,ang){let c=Math.cos(ang),s=Math.sin(ang);return {a:l*c*c+h*s*s,b:(l-h)*c*s,c:l*s*s+h*c*c}}
function brute(A,x,y,tol){let det=A.a*A.c-A.b*A.b,rad=Math.hypot(A.a-A.c,2*A.b),lm=2*det/(A.a+A.c+rad),pref=Math.sqrt(det),T=total(lm,true),N=minN(lm,true,tol/(2*pref*T));if(N===null)return null;let sum=0;for(let j=-N;j<=N;j++)for(let i=-N;i<=N;i++){let u=x+i,v=y+j;sum+=E(-PI*(A.a*u*u+2*A.b*u*v+A.c*v*v))}return {v:pref*sum,N}}

const f=Math.fround,m=(a,b)=>f(f(a)*f(b)),a=(x,y)=>f(f(x)+f(y)),ex=x=>f(Math.exp(f(x))),cos=x=>f(Math.cos(f(x))),fr=x=>f(f(x)-Math.round(f(x)));
function uv(T,x,y){x=f(x);y=f(y);if(!T)return [x,y];let d=T[0]*T[3]-T[1]*T[2];return [fr(m(d,a(m(T[3],x),-m(T[1],y)))),fr(m(d,a(-m(T[2],x),m(T[0],y))))]}
function ax32(p,x){x=fr(x);let sum=0;if(p.mode==='D'){for(let j=-p.N;j<=p.N;j++){let z=a(x,j);sum=a(sum,ex(-m(PI,m(p.a,m(z,z)))))}return m(f(Math.sqrt(p.a)),sum)}
 sum=1;for(let j=1;j<=p.N;j++)sum=a(sum,m(m(2,ex(-f(PI*j*j/p.a))),cos(m(2*PI,m(j,x)))));return sum
}
function eval32(p,x,y){
 [x,y]=uv(p.T,x,y);if(p.mode==='SEP')return m(ax32(p.axes[0],x),ax32(p.axes[1],y));
 if(p.swap)[x,y]=[y,x];x=fr(x);y=fr(y);let {mode:aMode,a:aa,b,d,NI,NO,pref}=p,sum=0;
 if(aMode==='DD'){for(let n=-NO;n<=NO;n++){let v=a(y,n),z=fr(a(x,m(b,v))),s=0;for(let j=-NI;j<=NI;j++){let t=a(z,j);s=a(s,ex(-m(PI,m(aa,m(t,t)))))}sum=a(sum,m(ex(-m(PI,m(d,m(v,v)))),s))}return m(pref,sum)}
 if(aMode==='FD'){let coeff=Array.from({length:NI},(_,i)=>m(2,ex(-f(PI*(i+1)**2/aa))));for(let n=-NO;n<=NO;n++){let v=a(y,n),z=fr(a(x,m(b,v))),s=1;for(let k=1;k<=NI;k++)s=a(s,m(coeff[k-1],cos(m(2*PI,m(k,z)))));sum=a(sum,m(ex(-m(PI,m(d,m(v,v)))),s))}return m(pref,sum)}
 sum=1;for(let j=1;j<=NI;j++)sum=a(sum,m(m(2,ex(-m(PI,m(aa,j*j)))),cos(m(2*PI,m(j,x)))));
 for(let l=1;l<=NO;l++){let shift=m(b,l),mid=Math.round(shift),r=fr(shift),s=0;
  for(let j=-NI;j<=NI;j++){let k=j-mid,z=a(j,r),ph=fr(a(m(k,x),m(l,y)));s=a(s,m(ex(-m(PI,m(aa,m(z,z)))),cos(m(2*PI,ph))))}
  sum=a(sum,m(m(2,ex(-m(PI,m(d,l*l)))),s))
 }
 return sum
}
let seed=674839;const rnd=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32};
let families=[];for(let i=0;i<64;i++){let l=10**(-3+5*rnd()),h=10**(-1+4*rnd()),ang=PI*rnd();let lo=Math.min(l,h),hi=Math.max(l,h);families.push({name:'hold-'+i,A:mat(lo,hi,ang),lo,hi,ang})}
let results=[];
for(let info of families){let A=info.A,baseline=candidates(A,1e-5,false,true)[0],mix=candidates(A,1e-5,true,true)[0],ref=candidates(A,1e-12,false,false)[0];if(!baseline||!mix||!ref){results.push({...info,skipped:true});continue}
 let max64=0,max32=0,base32=0,count32=0,countBase32=0,count=0,bruteErr=0,maxRef=0;
 for(let i=0;i<512;i++){
  let x=f(i<32?(i-16)/2**18:frac(rnd())),y=f(i<32?(i-16)/2**19:frac(rnd())),truth=evalPlan(ref,x,y),v64=evalPlan(mix,x,y),v32=eval32(mix,x,y),b32=eval32(baseline,x,y);
  max64=Math.max(max64,Math.abs(v64-truth));max32=Math.max(max32,Math.abs(v32-truth));base32=Math.max(base32,Math.abs(b32-truth));count32+=Math.abs(v32-truth)>1e-5?1:0;countBase32+=Math.abs(b32-truth)>1e-5?1:0;count++;maxRef=Math.max(maxRef,truth);
  if(i<2){let b=brute(A,x,y,1e-11);if(b)bruteErr=Math.max(bruteErr,Math.abs(truth-b.v))}
 }
 if(max64>mix.bound+ref.bound+1e-8||bruteErr>5e-7)throw Error(JSON.stringify({info,max64,mix,bruteErr}));
 results.push({...info,baseline,mix,ref,max64,max32,base32,count32,countBase32,count,bruteErr,maxRef})
}
console.log(JSON.stringify(results,null,2));