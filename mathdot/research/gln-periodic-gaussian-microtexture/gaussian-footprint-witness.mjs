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

function footprint(small,large,deg){return mat(2*PI*small*small,2*PI*large*large,deg*PI/180)}
function plusMat(A,B){return {a:A.a+B.a,b:A.b+B.b,c:A.c+B.c}}
function bake(A,S,peak){let p=candidates(A,1e-10,true,true)[0],v=new Float32Array(S*S);for(let y=0;y<S;y++)for(let x=0;x<S;x++)v[y*S+x]=evalPlan(p,(x+.5)/S,(y+.5)/S)/peak;let mip=[{S,v}];while(S>1){let N=S>>1,q=new Float32Array(N*N);for(let y=0;y<N;y++)for(let x=0;x<N;x++)q[y*N+x]=(v[2*y*S+2*x]+v[2*y*S+2*x+1]+v[(2*y+1)*S+2*x]+v[(2*y+1)*S+2*x+1])*.25;S=N;v=q;mip.push({S,v})}return mip}
function bil(m,x,y){let {S,v}=m,u=(x-Math.floor(x))*S-.5,w=(y-Math.floor(y))*S-.5,i=Math.floor(u),j=Math.floor(w),t=u-i,s=w-j,id=(a,b)=>((b%S+S)%S)*S+(a%S+S)%S;return v[id(i,j)]*(1-t)*(1-s)+v[id(i+1,j)]*t*(1-s)+v[id(i,j+1)]*(1-t)*s+v[id(i+1,j+1)]*t*s}
function tri(m,x,y,l){l=Math.max(0,Math.min(m.length-1,l));let k=Math.floor(l),t=l-k;return bil(m[k],x,y)*(1-t)+bil(m[Math.min(k+1,m.length-1)],x,y)*t}
function aniso(m,x,y,sm,lg,deg,T){let rad=deg*PI/180; // mat() eigenvalue large direction [-sin,cos]
 let dx=-Math.sin(rad),dy=Math.cos(rad),sd=Math.sqrt(Math.max(0,lg*lg-sm*sm)),lod=Math.log2(Math.max(1,Math.sqrt(12)*sm*m[0].S)),sum=0,w=0;
 if(sd===0)return tri(m,x,y,lod);
 // 16-tap Gaussian-line approximation, separate minor isotropic box mip.
 for(let i=0;i<T;i++){let u=6*((i+.5)/T-.5),g=E(-u*u/2);sum+=g*tri(m,x+u*sd*dx,y+u*sd*dy,lod);w+=g}return sum/w
}
function denseGauss(m,x,y,sm,lg,deg,T=12){let rad=deg*PI/180,co=Math.cos(rad),si=Math.sin(rad),s=0,w=0;for(let i=0;i<T;i++)for(let j=0;j<T;j++){let a=6*((i+.5)/T-.5),b=6*((j+.5)/T-.5),g=E(-(a*a+b*b)/2);s+=g*bil(m[0],x+a*sm*co-b*lg*si,y+a*sm*si+b*lg*co);w+=g}return s/w}
let seed=345789;const rnd=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32};
let result=[];
for(let [lo,hi,deg] of [[40,40,0],[400,400,0],[.02,120,7],[.03,400,45],[2,70,30],[.005,800,17]]){
 let A=mat(lo,hi,deg*PI/180),p0=candidates(A,1e-12,false,true)[0],peak=evalPlan(p0,0,0),mips=[bake(A,64,peak),bake(A,256,peak)];
 for(let [small,large,phi] of [[.001,.001,0],[.006,.006,0],[.002,.03,31],[.001,.08,67],[.02,.08,15],[.08,.08,0]]){
  let F=footprint(small,large,phi),eff=inv(plusMat(inv(A),F)),ref=candidates(eff,1e-12,false,false)[0],cand=candidates(eff,1e-6*peak,true,true)[0];
  if(!ref||!cand){result.push({lo,hi,deg,small,large,phi,refused:true});continue}
  let methods=['proc64','proc32','tri64','tri256','aniso64','aniso256','dense64','dense256'],stats=Object.fromEntries(methods.map(k=>[k,{sum:0,max:0,above:0}]));
  for(let i=0;i<128;i++){
   let x=f(i<16?(i-8)/1024:frac(rnd())),y=f(i<16?(i-8)/1300:frac(rnd())),truth=evalPlan(ref,x,y)/peak;
   let o={proc64:evalPlan(cand,x,y)/peak,proc32:f(eval32(cand,x,y)*f(1/peak))};
   for(let [idx,M] of mips.entries()){let tag=idx===0?'64':'256',lod=Math.log2(Math.max(1,Math.sqrt(12)*large*M[0].S));o['tri'+tag]=tri(M,x,y,lod);o['aniso'+tag]=aniso(M,x,y,small,large,phi,16);o['dense'+tag]=denseGauss(M,x,y,small,large,phi)}
   for(let k of methods){let e=Math.abs(o[k]-truth),s=stats[k];s.sum+=e;s.max=Math.max(s.max,e);s.above+=e>1e-5?1:0}
  }
  for(let k of methods){stats[k].mean=stats[k].sum/128;delete stats[k].sum}
  result.push({lo,hi,deg,small,large,phi,peak,candidate:cand,stats});
 }
}
console.log(JSON.stringify(result,null,2));