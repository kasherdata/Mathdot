// Pure numeric helper derived from Mathdot's pinned prior L2 SH witness; neutral projection and controls independently authored.
const output=(()=>{

const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.hypot(...a),mv=(A,v)=>A.map(r=>dot(r,v)),zero=()=>[0,0,0],mat=()=>Array.from({length:3},zero),id=()=>[[1,0,0],[0,1,0],[0,0,1]],tr=A=>A[0].map((_,i)=>A.map(r=>r[i])),mm=(A,B)=>{let T=tr(B);return A.map(r=>T.map(c=>dot(r,c)))},F=Math.fround,C=[.886227,1.023327,.858086,.247708,.429043].map(Math.fround);
function jacobi(A){let D=A.map(r=>r.slice()),V=id();for(let it=0;it<24;it++){let p=0,q=1;for(let i=0;i<3;i++)for(let j=i+1;j<3;j++)if(Math.abs(D[i][j])>Math.abs(D[p][q])){p=i;q=j}if(Math.abs(D[p][q])<1e-15*Math.max(1e-30,...D.flat().map(Math.abs)))break;let theta=.5*Math.atan2(2*D[p][q],D[q][q]-D[p][p]),c=Math.cos(theta),s=Math.sin(theta),J=id();J[p][p]=J[q][q]=c;J[p][q]=s;J[q][p]=-s;D=mm(tr(J),mm(D,J));V=mm(V,J)}let order=[0,1,2].sort((a,b)=>D[a][a]-D[b][b]),W=V.map(r=>order.map(i=>r[i])),E=mm(tr(W),mm(A,W));let d=[E[0][0],E[1][1],E[2][2]],low=Math.min(...E.map((r,i)=>r[i]-r.reduce((v,x,j)=>v+(i===j?0:Math.abs(x)),0)));return {V:W,d,low}}
function make(sh){let c=C[0]*sh[0],b=[C[1]*sh[3],C[1]*sh[1],C[1]*sh[2]],A=[[-C[3]*sh[6]+C[4]*sh[8],C[2]*sh[4]/2,C[2]*sh[7]/2],[C[2]*sh[4]/2,-C[3]*sh[6]-C[4]*sh[8],C[2]*sh[5]/2],[C[2]*sh[7]/2,C[2]*sh[5]/2,2*C[3]*sh[6]]],eig=jacobi(A);return {sh,c,b,A,eig,beta:mv(tr(eig.V),b).map(x=>x*.5)}}
let calls=0,hard=0,maxGap=0;
function minimum(p,l,q){calls++;let {c,b,A,eig,beta}=p,d=eig.d.map(x=>q*x),g=beta.map(x=>l*x),scale=Math.max(1e-30,Math.abs(c),...d.map(Math.abs),...g.map(Math.abs)),tol=1e-13*scale,lam,v;
if(q===0){let ng=norm(g);v=ng?g.map(x=>-x/ng):[1,0,0];lam=-ng;}else if(l===0||norm(g)<tol){v=[1,0,0];lam=d[0];hard++;}else{let hi=d[0]-tol,lo=d[0]-2*norm(g)-tol;let len=x=>norm(d.map((z,i)=>g[i]/(z-x)));if(len(hi)<=1){hard++;v=d.map((z,i)=>z-d[0]>tol?-g[i]/(z-d[0]):0);let rem=Math.sqrt(Math.max(0,1-dot(v,v)));let k=0;for(let i=1;i<3;i++)if(d[i]-d[0]<=tol&&Math.abs(g[i])>Math.abs(g[k]))k=i;v[k]=(g[k]>0?-1:1)*rem;lam=d[0];}else{for(let i=0;i<64;i++){let mid=(lo+hi)/2;if(len(mid)>1)hi=mid;else lo=mid}lam=lo;v=d.map((z,i)=>-g[i]/(z-lam));}}
let n=mv(eig.V,v),nl=norm(n);n=n.map(x=>x/nl);let An=mv(A,n),lin=dot(b,n),quad=dot(n,An),val=c+l*lin+q*quad,L=Math.min(lam,q*eig.low)-1e-12*scale,r=An.map((x,i)=>2*(q*x-L*n[i])+l*b[i]),lb=val-2*norm(r)-1e-12*scale;maxGap=Math.max(maxGap,(val-lb)/scale);return {n,lin,quad,val,lb,lambda:L}}
let seed=39289771;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}function dir(){let z=rnd()*2-1,t=rnd()*2*Math.PI,r=Math.sqrt(1-z*z);return [r*Math.cos(t),r*Math.sin(t),z]}
function basis(n){let [x,y,z]=n;return [.282095,.488603*y,.488603*z,.488603*x,1.092548*x*y,1.092548*y*z,.315392*(3*z*z-1),1.092548*x*z,.546274*(x*x-y*y)]}
function environment(f){let lights=[],ambient=[0,0,0];let add=(d,col)=>lights.push({d,col});if(f==="delta"){add(dir(),[1,.3,.15])}else if(f==="opposed"){let d=dir();add(d,[1,.7,.15]);add(d.map(x=>-x),[.1,.8,1])}else if(f==="two"){add(dir(),[1,.2,.5]);add(dir(),[.3,1,.7])}else if(f==="many"){for(let i=0;i<24;i++)add(dir(),[rnd(),rnd(),rnd()])}else if(f==="ambient"){add(dir(),[1,.4,.2]);ambient=[.1+rnd()*.4,.1+rnd()*.4,.1+rnd()*.4]}else if(f==="HDR"){for(let i=0;i<6;i++)add(dir(),[10**(rnd()*4-2),10**(rnd()*4-2),10**(rnd()*4-2)])}else if(f==="zonal"){add([0,0,1],[1,1,1]);add([0,0,-1],[1,1,1])}let sh=Array.from({length:3},(_,k)=>{let s=Array(9).fill(0);s[0]=ambient[k]/C[0];for(let l of lights){let z=basis(l.d);for(let j=0;j<9;j++)s[j]+=l.col[k]*z[j]}return s});return {lights,ambient,p:sh.map(make)}}
function check(P,l,q){let m=P.map(p=>{let r=minimum(p,l,q),delta=1.000001e-6,dl=delta*p.b.reduce((s,v)=>s+Math.abs(v),0),dq=(2*delta+delta*delta)*(p.A.flat().reduce((s,v)=>s+Math.abs(v),0)+Math.abs(C[3]*p.sh[6]));r.lb-=l*dl+q*dq;r.lin-=dl;r.quad-=dq;return r}),index=0;for(let i=1;i<3;i++)if(m[i].lb/Math.max(P[i].c,1e-30)<m[index].lb/Math.max(P[index].c,1e-30))index=i;return {ok:m.every((x,i)=>x.lb>=P[i].c*1e-6),m,index}}
function uniform(P){let r=check(P,1,1),s=1;for(let i=0;i<3;i++)if(r.m[i].lb<P[i].c*1e-6)s=Math.min(s,P[i].c*(1-1e-6)/(P[i].c-r.m[i].lb));return [s,s]}
let rawTable=[[1,1],[.9941,.9766],[.9872,.9493],[.9634,.9355],[.9602,.9207],[.9184,.8710],[.8915,.8030]],poweredTable=rawTable.map(x=>x.map(v=>v**4));
function sloanPath(P,table){if(check(P,1,1).ok)return [1,1];for(let i=1;i<table.length;i++){let b=table[i];if(!check(P,b[0],b[1]).ok)continue;let a=table[i-1],lo=0,hi=1;for(let k=0;k<28;k++){let t=(lo+hi)/2,x=[a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])];if(check(P,...x).ok)hi=t;else lo=t}return [a[0]+hi*(b[0]-a[0]),a[1]+hi*(b[1]-a[1])]}return null}
function sloan(P){let a=sloanPath(P,poweredTable),b=sloanPath(P,rawTable);if(!a&&!b)return uniform(P);if(!a)return b;if(!b)return a;let W=weights(P),loss=x=>W[0]*(1-x[0])**2+W[1]*(1-x[1])**2;return loss(a)<loss(b)?a:b}
function weights(P){return [P.reduce((s,p)=>s+dot(p.b,p.b)/3,0),P.reduce((s,p)=>s+2*p.A.flat().reduce((v,x)=>v+x*x,0)/15,0)].map(x=>Math.max(1e-30,x))}
function clip(poly,a,b,c){let out=[];for(let i=0;i<poly.length;i++){let x=poly[i],y=poly[(i+1)%poly.length],f=c+a*x[0]+b*x[1],g=c+a*y[0]+b*y[1];if(f>=0)out.push(x);if((f>=0)!==(g>=0)){let t=f/(f-g);out.push([x[0]+t*(y[0]-x[0]),x[1]+t*(y[1]-x[1])])}}return out}
function best(poly,W){let v=null,best=Infinity;for(let i=0;i<poly.length;i++){let a=poly[i],b=poly[(i+1)%poly.length],d=[b[0]-a[0],b[1]-a[1]],den=W[0]*d[0]*d[0]+W[1]*d[1]*d[1],t=den?Math.max(0,Math.min(1,(W[0]*(1-a[0])*d[0]+W[1]*(1-a[1])*d[1])/den)):0,x=[a[0]+t*d[0],a[1]+t*d[1]],e=W[0]*(1-x[0])**2+W[1]*(1-x[1])**2;if(e<best){best=e;v=x}}return v}
function opt(P,W,monotone){let poly=monotone?[[0,0],[1,0],[1,1]]:[[0,0],[1,0],[1,1],[0,1]],x=[1,1],cuts=0;for(let iter=0;iter<40;iter++){let r=check(P,...x);if(r.ok)return {x,cuts,fallback:false};for(let i=0;i<3;i++){let m=r.m[i],p=P[i];if(m.lb>=p.c*1e-6)continue;poly=clip(poly,m.lin,m.quad,p.c*(1-1.01e-6));cuts++;if(poly.length===0)return {x:uniform(P),cuts,fallback:true}}x=best(poly,W);if(!x)return {x:uniform(P),cuts,fallback:true};}let r=check(P,...x),s=1;for(let i=0;i<3;i++)if(r.m[i].lb<P[i].c*1e-6)s=Math.min(s,P[i].c*(1-1e-6)/(P[i].c-r.m[i].lb));return {x:x.map(v=>v*s),cuts,fallback:true}}
const dv=new DataView(new ArrayBuffer(8));function dy(x){if(!Number.isFinite(x))throw Error("nonfinite");if(x===0)return [0n,0];dv.setFloat64(0,x);let bits=dv.getBigUint64(0),sg=(bits>>63n)?-1n:1n,e=Number((bits>>52n)&2047n),mant=bits&((1n<<52n)-1n);return e===0?[sg*mant,-1074]:[sg*((1n<<52n)+mant),e-1023-52]}
function addD(a,b){let e=Math.min(a[1],b[1]);return [(a[0]<<BigInt(a[1]-e))+(b[0]<<BigInt(b[1]-e)),e]}
const negD=a=>[-a[0],a[1]],mulD=(a,b)=>[a[0]*b[0],a[1]+b[1]],halfD=a=>[a[0],a[1]-1],subD=(a,b)=>addD(a,negD(b));
function det(M){if(M.length===1)return M[0][0];let v=0n;for(let i=0;i<M.length;i++){let m=M.slice(1).map(r=>r.filter((_,j)=>j!==i));v+=(i%2?-1n:1n)*M[0][i]*det(m)}return v}
function exactPSD(sh,lambda,robust=false){let k=C.map(x=>dy(F(x))),s=sh.map(x=>dy(F(x))),p=(i,j)=>mulD(k[i],s[j]),d=p(3,6),e=p(4,8),L=dy(lambda),B=[[subD(subD(e,d),L),halfD(p(2,4)),halfD(p(2,7)),halfD(p(1,3))],[halfD(p(2,4)),subD(addD(negD(d),negD(e)),L),halfD(p(2,5)),halfD(p(1,1))],[halfD(p(2,7)),halfD(p(2,5)),subD(addD(d,d),L),halfD(p(1,2))],[halfD(p(1,3)),halfD(p(1,1)),halfD(p(1,2)),addD(p(0,0),L)]];if(robust){const absD=a=>[a[0]<0n?-a[0]:a[0],a[1]],sumD=a=>a.reduce(addD,[0n,0]),delta=dy(1.000001e-6),aa=[[subD(e,d),halfD(p(2,4)),halfD(p(2,7))],[halfD(p(2,4)),addD(negD(d),negD(e)),halfD(p(2,5))],[halfD(p(2,7)),halfD(p(2,5)),addD(d,d)]],b=[p(1,3),p(1,1),p(1,2)],ab=sumD(b.map(absD)),aq=addD(sumD(aa.flat().map(absD)),absD(d)),dq=addD(addD(delta,delta),mulD(delta,delta)),margin=addD(mulD(delta,ab),mulD(dq,aq));B[3][3]=subD(B[3][3],margin)}let exp=Math.min(...B.flat().filter(x=>x[0]!==0n).map(x=>x[1]),0),I=B.map(r=>r.map(([v,e])=>v===0n?0n:v<<BigInt(e-exp)));for(let mask=1;mask<16;mask++){let ix=[0,1,2,3].filter(i=>mask&(1<<i)),M=ix.map(i=>ix.map(j=>I[i][j]));if(det(M)<0n)return false}return true}

const w=[C[1]**2/3,C[1]**2/3,C[1]**2/3,C[2]**2/15,C[2]**2/15,C[3]**2*4/5,C[2]**2/15,C[4]**2*4/15],sqw=w.map(Math.sqrt);
function ph(n){let [x,y,z]=n;return [C[1]*y,C[1]*z,C[1]*x,C[2]*x*y,C[2]*y*z,C[3]*(3*z*z-1),C[2]*x*z,C[4]*(x*x-y*y)];}
const arow=n=>ph(n).map((v,i)=>v/sqw[i]); 
const evaluate=(sh,n)=>C[0]*sh[0]+dot(sh.slice(1),ph(n));
function pack(sh){return sh.map(F)}
function apply(P,x,packed=false){let d=x.map((v,i)=>v/sqw[i]);return P.map(p=>make(p.sh.map((v,i)=>i===0?v:(packed?F(v+d[i-1]):v+d[i-1]))))}
function proofQ(Q){let ok=true,m=[];for(let p of Q){let z=minimum(p,1,1);let pass=exactPSD(p.sh,z.lambda,true);m.push({z,pass});ok&&=pass;}return{ok,m};}
function margin(p){let delta=1.000001e-6;return Math.max(1e-12,p.c*2e-6)+delta*p.b.reduce((s,v)=>s+Math.abs(v),0)+(2*delta+delta*delta)*(p.A.flat().reduce((s,v)=>s+Math.abs(v),0)+Math.abs(C[3]*p.sh[6]));}
function axesNegative(P){let dirs=[[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]],sum=[0n,0];for(let n of dirs){let idx=P.map(p=>evaluate(p.sh,n)).reduce((best,v,i,a)=>v<a[best]?i:best,0),s=P[idx].sh.map(dy),p=(i,j)=>mulD(dy(C[i]),s[j]);let v=p(0,0);for(let k=0;k<3;k++){let coef=[3,1,2][k];if(n[k])v=addD(v,n[k]>0?p(1,coef):negD(p(1,coef)));}let f6=3*n[2]**2-1,f8=n[0]**2-n[1]**2;v=addD(v,mulD(p(3,6),dy(f6)));v=addD(v,mulD(p(4,8),dy(f8)));sum=addD(sum,v);}return sum[0]<0n;}

function rationalNegative(p,n){
 let den0=1+n[2];if(den0<1e-6){n=[0,0,-1];let s=p.sh.map(dy),k=C.map(dy),h=addD(subD(mulD(k[0],s[0]),mulD(k[1],s[2])),mulD(mulD(k[3],s[6]),[2n,0]));return h[0]<0n;}
 const Q=1024n,U=BigInt(Math.round(Number(Q)*n[0]/den0)),V=BigInt(Math.round(Number(Q)*n[1]/den0)),D=Q*Q+U*U+V*V,N=[2n*U*Q,2n*V*Q,Q*Q-U*U-V*V],s=p.sh.map(dy),c=C.map(dy),a=(i,j,z)=>mulD(mulD(c[i],s[j]),[z,0]);let out=a(0,0,D*D);for(let i=0;i<3;i++)out=addD(out,a(1,[3,1,2][i],N[i]*D));out=addD(out,a(2,4,N[0]*N[1]));out=addD(out,a(2,5,N[1]*N[2]));out=addD(out,a(2,7,N[0]*N[2]));out=addD(out,a(3,6,3n*N[2]*N[2]-D*D));out=addD(out,a(4,8,N[0]*N[0]-N[1]*N[1]));return out[0]<0n;
}
function neutral(P){
 let pr=proofQ(P);if(pr.ok)return{status:"raw-positive",x:Array(8).fill(0),Q:P,cuts:0,dual:0};
 if(P.some(p=>p.sh.every(v=>v===0))&&pr.m.some((m,i)=>m.z.val<0&&rationalNegative(P[i],m.z.n)))return{status:"infeasible-exact-zero"};
 if(axesNegative(P))return{status:"infeasible-six-axes"};
 let cuts=[],x=Array(8).fill(0),last=Infinity,dual=0;
 for(let it=0;it<50;it++){
   let Q=apply(P,x,true),v=proofQ(Q);if(v.ok){
      dual=cuts.reduce((s,c)=>s+c.lambda*c.b,0)-.5*dot(x,x);return{status:"accepted",x,Q,cuts:cuts.length,dual};
   }
   for(let k=0;k<3;k++){
      if(v.m[k].pass)continue;
      let p=Q[k],n=v.m[k].z.n,a=arow(n),b=margin(p)-evaluate(P[k].sh,n);
      if(!Number.isFinite(b))return{status:"refused-nonfinite"};
      if(dot(a,x)>=b-1e-10)b=dot(a,x)+Math.max(1e-8,margin(p));
      cuts.push({a,b,lambda:0,n2:dot(a,a)});
   }
   for(let sw=0;sw<600;sw++){let err=0,maxDelta=0;for(let c of cuts){
     let v=(c.b-dot(c.a,x))/c.n2, next=Math.max(0,c.lambda+v),d=next-c.lambda;
     c.lambda=next;
     if(d!==0)for(let i=0;i<8;i++)x[i]+=d*c.a[i];
     err=Math.max(err,v);maxDelta=Math.max(maxDelta,Math.abs(d));
   }if(maxDelta<1e-12&&err<1e-10)break;}
   if(norm(x)>1e3||cuts.some(c=>c.lambda>1e6))return{status:"refused-dual-cap"};
 }
 return{status:"refused-iteration-limit"};
}
const dirs=Array.from({length:2048},(_,i)=>{let z=1-2*(i+.5)/2048,t=i*2.399963229728653,r=Math.sqrt(1-z*z);return [r*Math.cos(t),r*Math.sin(t),z]});
const stats={},summ={total:0,status:{},maxPackedOpponent:0,maxIdealOpponent:0,metrics:[],maxDualGap:0,maxPackedDC:0};
for(let f of ["delta","opposed","two","many","ambient","HDR","zonal","disjoint","red-blue-ambient"])for(let k=0;k<12;k++){
 let E=environment(f);
 if(f==="disjoint"||f==="red-blue-ambient"){
  let d=dir();E.lights=[{d,col:[1,0,0]},{d:d.map(x=>-x),col:[0,0,1]}];E.ambient=f==="disjoint"?[0,0,0]:[.01,.01,.01];
  E.p=Array.from({length:3},(_,k)=>{let s=Array(9).fill(0);s[0]=E.ambient[k]/C[0];for(let l of E.lights){let z=basis(l.d);for(let j=0;j<9;j++)s[j]+=l.col[k]*z[j]}return make(s);});
 }
 let scale=Math.max(1e-20,...E.p.map(p=>p.c)),P=E.p.map(p=>make(pack(p.sh.map(x=>x/scale))));let res=neutral(P);
 summ.total++;summ.status[res.status]=(summ.status[res.status]||0)+1;let z=stats[f]??(stats[f]={total:0,status:{},metric:{},maxCuts:0});z.total++;z.status[res.status]=(z.status[res.status]||0)+1;
 if(res.status!=="accepted"&&res.status!=="raw-positive")continue;
 let a=uniform(P),fit=opt(P,weights(P),false),s=[a,fit.x].map(p=>P.map(q=>q.sh.map((v,i)=>F(v*(i===0?1:i<4?p[0]:p[1])))));
 let neutralIdeal=apply(P,res.x,false),Q=res.Q,raw=P.map(x=>x.sh);
 let maxOpp=0,maxIdeal=0,maxDC=0,err=[0,0,0,0,0],normTruth=0,oppsum=[0,0,0];
 for(let n of dirs){let rawRGB=raw.map(p=>evaluate(p,n)),qRGB=Q.map(p=>evaluate(p.sh,n)),idealRGB=neutralIdeal.map(p=>evaluate(p.sh,n)),unRGB=s[0].map(p=>evaluate(p,n)),fitRGB=s[1].map(p=>evaluate(p,n)),trueRGB=[0,1,2].map(k=>E.ambient[k]/scale+E.lights.reduce((a,l)=>a+l.col[k]/scale*Math.max(0,dot(l.d,n)),0));
 for(let a=0;a<3;a++){normTruth+=trueRGB[a]**2;let v=[rawRGB[a],Math.max(0,rawRGB[a]),unRGB[a],fitRGB[a],qRGB[a]];for(let i=0;i<5;i++)err[i]+=(v[i]-trueRGB[a])**2;maxDC=Math.max(maxDC,Math.abs(Q[a].sh[0]-P[a].sh[0]));for(let b=a+1;b<3;b++){let q=rawRGB[a]-rawRGB[b];maxOpp=Math.max(maxOpp,Math.abs(qRGB[a]-qRGB[b]-q));maxIdeal=Math.max(maxIdeal,Math.abs(idealRGB[a]-idealRGB[b]-q));oppsum[0]+=(unRGB[a]-unRGB[b]-q)**2;oppsum[1]+=(fitRGB[a]-fitRGB[b]-q)**2;oppsum[2]+=(qRGB[a]-qRGB[b]-q)**2;}}}
 summ.maxPackedOpponent=Math.max(summ.maxPackedOpponent,maxOpp);summ.maxIdealOpponent=Math.max(summ.maxIdealOpponent,maxIdeal);summ.maxPackedDC=Math.max(summ.maxPackedDC,maxDC);summ.maxDualGap=Math.max(summ.maxDualGap,.5*dot(res.x,res.x)-res.dual);
 z.maxCuts=Math.max(z.maxCuts,res.cuts);
 let record={f,status:res.status,rmse:err.map(x=>Math.sqrt(x/(normTruth||1))),opp:oppsum.map(x=>Math.sqrt(x/(dirs.length*3))),cost:3*dot(res.x,res.x),maxOpp,maxIdeal,maxDC,cuts:res.cuts,dualGap:.5*dot(res.x,res.x)-res.dual};
 summ.metrics.push(record);
}
return{stats,summ};

})();
console.log(JSON.stringify(output,null,2));
