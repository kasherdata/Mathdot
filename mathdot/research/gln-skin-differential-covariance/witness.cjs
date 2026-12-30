// Independent synthetic linear blend skinning normal witness; no native renderer.
// Vectors in engine-agnostic column convention equivalent to source row-transposed storage.
const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,s)=>a.map(x=>x*s),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>Math.hypot(...a),unit=a=>{let d=norm(a);return d>1e-20?mul(a,1/d):[NaN,NaN,NaN]},mv=(M,p)=>M.map(r=>dot(r,p)),angle=(a,b)=>Math.acos(Math.max(-1,Math.min(1,dot(a,b))))*180/Math.PI,det=M=>dot(M[0],cross(M[1],M[2]));
const I=[[1,0,0],[0,1,0],[0,0,1]],Z=[0,0,0],F=Math.fround;
function rz(d){let a=d*Math.PI/180,c=Math.cos(a),s=Math.sin(a);return[[c,-s,0],[s,c,0],[0,0,1]];}
function rx(d){let a=d*Math.PI/180,c=Math.cos(a),s=Math.sin(a);return[[1,0,0],[0,c,-s],[0,s,c]];}
function transform(A,t=Z){return{A,t};}
const poses=[
 ["identity",[transform(I),transform(I)]],["rigid",[transform(rz(43),[.3,.2,-.1]),transform(rz(43),[.3,.2,-.1])]],
 ["translation",[transform(I),transform(I,[0,.45,.1])]],["bend45",[transform(I),transform(rz(45))]],
 ["bend90",[transform(I),transform(rz(90))]],["bend140",[transform(I),transform(rz(140))]],
 ["twist90",[transform(I),transform(rx(90))]],["scale",[transform(I),transform([[1.18,.25,0],[0,.65,.15],[0,0,1.4]],[.1,.15,-.08])]],
 ["mirror",[transform(I),transform([[-1,0,0],[0,1,0],[0,0,1]])]]
];
function wfn(x,t,mode){if(mode==="smooth"){let u=Math.max(0,Math.min(1,(x+.55)/1.1)),w=u*u*(3-2*u),dx=u>0&&u<1?6*u*(1-u)/1.1:0;return[w,dx,0];}if(mode==="wrap"){let q=t+.8*x;return[.5+.35*Math.sin(q),.28*Math.cos(q),.35*Math.cos(q)];}if(mode==="hard")return[x<0?0:1,0,0];return[.5,0,0];}
function make(nx,nt,mode){let V=[],T=[],R=.22;for(let i=0;i<=nx;i++)for(let j=0;j<nt;j++){let x=-1+2*i/nx,t=2*Math.PI*j/nt,n=[0,Math.cos(t),Math.sin(t)],p=[x,R*n[1],R*n[2]],a=[1,0,0],b=[0,n[2],-n[1]],W=wfn(x,t,mode),q=[1-W[0],W[0]].map(w=>Math.trunc(F(F(w)*65535))/65535);V.push({p,n,a,b,w:q,W,t,x,i,j});}for(let i=0;i<nx;i++)for(let j=0;j<nt;j++){let a=i*nt+j,b=(i+1)*nt+j,c=i*nt+(j+1)%nt,d=(i+1)*nt+(j+1)%nt;if((i+j)%2)T.push([a,c,b],[c,d,b]);else T.push([a,c,d],[a,d,b]);}let neigh=V.map(()=>new Set()),faces=V.map(()=>[]);for(let [k,t]of T.entries())for(let i=0;i<3;i++){neigh[t[i]].add(t[(i+1)%3]);neigh[t[i]].add(t[(i+2)%3]);faces[t[i]].push(k);}return{V,T,neigh:neigh.map(s=>[...s]),faces,R,nx,nt};}
function fit(v,V,ids){let terms=ids.map(i=>{let e=sub(V[i].p,v.p);return {i,a:dot(e,v.a),b:dot(e,v.b)};}),aa=0,ab=0,bb=0;for(let p of terms){aa+=p.a*p.a;ab+=p.a*p.b;bb+=p.b*p.b;}let D=aa*bb-ab*ab,s=aa+bb,ls=(s+Math.sqrt(Math.max(0,s*s-4*D)))/2,lm=D/ls;if(!(lm>0)||ls/lm>1e4)return null;let A=terms.map(p=>(bb*p.a-ab*p.b)/D),B=terms.map(p=>(aa*p.b-ab*p.a)/D);return{ids,A,B,condition:ls/lm};}
function sum(v){return v.reduce((a,b)=>add(a,b),[0,0,0]);}
function position(v,bs){return sum(bs.map((b,k)=>mul(add(mv(b.A,v.p),b.t),v.w[k])));}
function blended(v,bs){return I.map((r,i)=>r.map((x,j)=>bs.reduce((s,b,k)=>s+v.w[k]*b.A[i][j],0)));}
function baseNormal(v,M){let a=mv(M,v.a),b=mv(M,v.b);return unit(mul(cross(a,b),det(M)<0?-1:1));}
function fitTang(v,fit,points){let t=sum(fit.ids.map((i,k)=>mul(sub(points[i],v),fit.A[k]))),b=sum(fit.ids.map((i,k)=>mul(sub(points[i],v),fit.B[k])));return{t,b,n:unit(cross(t,b))};}
function grad(v,V,fit,bs,M){let g=bs.map(()=>[0,0]);for(let [j,i]of fit.ids.entries())for(let k=0;k<bs.length;k++){let d=V[i].w[k]-v.w[k];g[k][0]+=fit.A[j]*d;g[k][1]+=fit.B[j]*d;}let q=bs.map(m=>add(mv(m.A,v.p),m.t)),t=add(mv(M,v.a),sum(q.map((p,k)=>mul(p,g[k][0])))),b=add(mv(M,v.b),sum(q.map((p,k)=>mul(p,g[k][1]))));return{g,t,b,n:unit(cross(t,b))};}
function moments(v,V,f){let out=[];for(let k=0;k<v.w.length;k++){let rec=[];for(let A of [f.A,f.B]){let S=[0,0,0],C=0;for(let [j,i]of f.ids.entries()){let w=V[i].w[k],c=A[j];S=add(S,mul(sub(mul(V[i].p,w),mul(v.p,v.w[k])),c));C+=c*(w-v.w[k]);}rec.push([S,C]);}out.push(rec);}return out;}
function momentTang(rec,bs,packed){let evalAxis=a=>sum(rec.map((r,k)=>{let [S,C]=r[a];if(packed){S=S.map(F);C=F(C);}let v=add(mv(bs[k].A,S),mul(bs[k].t,C));return packed?v.map(F):v;}));let t=evalAxis(0),b=evalAxis(1);return{t,b,n:unit(cross(t,b))};}
function cov(v,V,f){return v.w.map((_,k)=>[f.A,f.B].map(A=>sum(f.ids.map((j,i)=>mul(sub(V[j].p,v.p),A[i]*(V[j].w[k]-v.w[k]))))));}
function frob(A){return Math.hypot(...A.flat());}
function covBound(K,bs,g,global=false){let support=K.map((k,i)=>k.some(x=>norm(x)>0)?i:-1).filter(i=>i>=0),ref=global?bs[0].A:support.length?bs[support[0]].A:bs[0].A,d=Math.max(0,...(global?bs.map((m,i)=>i):support).map(k=>frob(bs[k].A.map((r,i)=>r.map((x,j)=>x-ref[i][j]))))),mr=frob(ref),b=[0,1].map(a=>d*K.reduce((s,k)=>s+norm(k[a]),0)+mr*norm(sum(K.map(k=>k[a])))),base=norm(cross(g.t,g.b)),delta=norm(g.t)*b[1]+norm(g.b)*b[0]+b[0]*b[1];return{b,angle:base>delta?Math.asin(Math.min(1,delta/base))*180/Math.PI:180};}


function tangentMap(n,t,v){let a=unit(sub(t,mul(n,dot(n,t)))),b=cross(n,a);return unit(add(add(mul(a,v[0]),mul(b,v[1])),mul(n,v[2])));}
function analytic(v,bs,R){let [w,dx,dy]=v.W,q=sub(add(mv(bs[1].A,v.p),bs[1].t),add(mv(bs[0].A,v.p),bs[0].t)),M=I.map((r,i)=>r.map((x,j)=>(1-w)*bs[0].A[i][j]+w*bs[1].A[i][j])),t=add(mv(M,v.a),mul(q,dx)),b=add(mv(M,v.b),mul(q,-dy/R));return{t,b,n:unit(cross(t,b))};}
function triNormal(T,P){return T.map(t=>{let a=P[t[0]],b=P[t[1]],c=P[t[2]],n=cross(sub(b,a),sub(c,a));return {n:unit(n),area:norm(n),raw:n};});}
function recNormal(i,mesh,P,fn,kind){let a=mesh.faces[i].map(fi=>{let t=mesh.T[fi],n=fn[fi],p=t.filter(j=>j!==i).map(j=>sub(P[j],P[i])),w=kind==="area"?n.area:Math.acos(Math.max(-1,Math.min(1,dot(unit(p[0]),unit(p[1])))));return mul(n.n,w);});return unit(sum(a));}
function E(a,b,bs){return sum(bs.map((m,k)=>mul(mv(m.A,sub(a.p,b.p)),a.w[k]-b.w[k])));}
let rows=[],maxMoment=0,maxPacked=0,maxIdentity=0,covViolations=0,covChecked=0,covTangentResidual=0,covFine=0,covRelax=0,triChecks=0,triViolations=0,formulaErr=0,triMaxRatio=0;
for(let [nx,nt]of [[8,16],[16,24],[32,48]])for(let mode of ["smooth","wrap","hard","constant"]){let mesh=make(nx,nt,mode),{V,T,neigh,faces,R}=mesh,rest=V.map(v=>v.p),fitList=V.map((v,i)=>fit(v,V,neigh[i])),mr=V.map((v,i)=>moments(v,V,fitList[i])),covRec=V.map((v,i)=>cov(v,V,fitList[i])),restFit=V.map((v,i)=>fitTang(v.p,fitList[i],rest));for(let [label,bs]of poses){
 let P=V.map(v=>position(v,bs)),fn=triNormal(T,P),fn0=triNormal(T,rest),triE=T.map(t=>{let a=V[t[0]],b=V[t[1]],c=V[t[2]],e=[E(a,b,bs),E(a,c,bs),E(b,c,bs)],edge=Math.max(norm(sub(a.p,b.p)),norm(sub(a.p,c.p)),norm(sub(b.p,c.p))),bound=Math.max(...e.map(norm))/3;let lam=[.2,.3,.5],p=sum(t.map((i,j)=>mul(V[i].p,lam[j]))),w=[0,1].map(k=>t.reduce((s,i,j)=>s+lam[j]*V[i].w[k],0)),continuous=position({p,w},bs),linear=sum(t.map((i,j)=>mul(P[i],lam[j]))),pred=mul(sum([mul(e[0],lam[0]*lam[1]),mul(e[1],lam[0]*lam[2]),mul(e[2],lam[1]*lam[2])]),-1),d=sub(continuous,linear);triChecks++;formulaErr=Math.max(formulaErr,norm(sub(d,pred)));if(norm(d)>bound+1e-10)triViolations++;triMaxRatio=Math.max(triMaxRatio,bound/edge);return{ratio:bound/edge,bound};});
 let metrics={},eligible=0,reasons={},sample=0,folds=0,faceRefCount=0,maxVertexE=0;
 function M(name,ref,e){if(!Number.isFinite(e))return;let k=name+"_"+ref;if(!metrics[k])metrics[k]={sum:0,max:0,n:0};metrics[k].sum+=e;metrics[k].max=Math.max(metrics[k].max,e);metrics[k].n++;}
 for(let [i,v]of V.entries()){
  if(v.i===0||v.i===nx)continue; // end caps absent; use interior smooth ring only
  let B=blended(v,bs),g=grad(v,V,fitList[i],bs,B),m=momentTang(mr[i],bs,false),mp=momentTang(mr[i],bs,true),fitP=fitTang(P[i],fitList[i],P),ana=analytic(v,bs,R),b=baseNormal(v,B),area=recNormal(i,mesh,P,fn,"area"),ang=recNormal(i,mesh,P,fn,"angle");
  maxMoment=Math.max(maxMoment,norm(sub(m.t,fitP.t)),norm(sub(m.b,fitP.b)));maxPacked=Math.max(maxPacked,norm(sub(mp.t,fitP.t)),norm(sub(mp.b,fitP.b)));
  let restErr=angle(restFit[i].n,v.n),ratio=Math.max(...faces[i].map(j=>triE[j].ratio));maxVertexE=Math.max(maxVertexE,ratio);
  let rawG=norm(cross(g.t,g.b)),rawM=norm(cross(m.t,m.b)),rawA=norm(cross(ana.t,ana.b)),faceCollapsed=faces[i].some(j=>fn[j].area<.03*fn0[j].area||!Number.isFinite(fn[j].area)),inconsistent=faces[i].some(j=>dot(fn[j].n,m.n)<.2),reason=mode==="hard"?"authored discontinuity":bs.some(m=>det(m.A)<=0)?"reflected joint":det(B)<.15?"blend determinant":restErr>4?"rest smoothing drift":fitList[i].condition>100?"fit cond":faceCollapsed||inconsistent||rawG<.1||rawM<.1?"pose fold/collapse":ratio>.04?"continuous-vs-facet discrepancy":angle(g.n,m.n)>15?"method disagreement":null;
  if(faceCollapsed||inconsistent)folds++;
  if(reason){reasons[reason]=(reasons[reason]||0)+1;}else eligible++;
  let r0t=add(m.t,mv(B,sub(v.a,restFit[i].t))),r0b=add(m.b,mv(B,sub(v.b,restFit[i].b))),rn0=unit(cross(r0t,r0b)),rt=add(mp.t,mv(B,sub(v.a,restFit[i].t))),rb=add(mp.b,mv(B,sub(v.b,restFit[i].b))),rn=unit(cross(rt,rb)),cert=covBound(covRec[i],bs,g),obs=angle(g.n,rn0);if(!reason){covChecked++;if(obs>cert.angle+1e-5)covViolations++;if(cert.angle<=.5)covFine++;if(cert.angle<=1)covRelax++;covTangentResidual=Math.max(covTangentResidual,norm(sub(sub(r0t,g.t),sum(covRec[i].map((k,j)=>mv(bs[j].A,k[0]))))),norm(sub(sub(r0b,g.b),sum(covRec[i].map((k,j)=>mv(bs[j].A,k[1]))))));}let selected=reason?b:g.n,selM=reason?b:rn,all={base:b,gradient:g.n,moment:mp.n,relative:rn,fit:fitP.n,area,angle:ang,guardGrad:selected,guardMoment:selM}; if(mode!=="hard"&&rawA>.1&&!bs.some(m=>det(m.A)<=0)){for(let d of [[0,0,1],[.5,0,Math.sqrt(.75)],[0,.5,Math.sqrt(.75)],[.5,.5,Math.sqrt(.5)]]){let q=tangentMap(ana.n,ana.t,d);M("base","normalMap",angle(tangentMap(b,mv(B,v.a),d),q));M("gradient","normalMap",angle(tangentMap(g.n,g.t,d),q));M("relative","normalMap",angle(tangentMap(rn,rt,d),q));M("guardGrad","normalMap",angle(tangentMap(selected,reason?mv(B,v.a):g.t,d),q));}}
  if(label==="identity"||label==="rigid")maxIdentity=Math.max(maxIdentity,angle(b,v.n)); // rigid angle vs rest not parity; separately report rest identity below
  for(let [k,n]of Object.entries(all)){
    if(mode!=="hard"&&rawA>.1)M(k,"analytic",angle(n,ana.n));
    M(k,"sampledSmooth",angle(n,ang));
    for(let j of faces[i]){if(fn[j].area>1e-10){M(k,"facets",angle(n,fn[j].n));faceRefCount++;}}
    if(!reason&&mode!=="hard"&&rawA>.1)M(k,"analyticEligible",angle(n,ana.n));
    if(!reason)M(k,"sampledEligible",angle(n,ang));
  }
  sample++;
 }
 for(let v of Object.values(metrics)){v.mean=v.sum/v.n;delete v.sum;}
 rows.push({nx,nt,mode,label,sample,eligible,folds,reasons,maxVertexE,metrics});
}}
let summary={rows:rows.length,vertexPoses:rows.reduce((s,r)=>s+r.sample,0),triChecks,triViolations,formulaErr,triMaxRatio,maxMoment,maxPacked,covChecked,covFine,covRelax,covViolations,covTangentResidual,groups:{},rowsData:rows};for(let mode of ["smooth","wrap","hard","constant"])for(let label of poses.map(p=>p[0])){let a=rows.filter(r=>r.mode===mode&&r.label===label),ks=new Set(a.flatMap(r=>Object.keys(r.metrics))),out={sample:a.reduce((s,r)=>s+r.sample,0),eligible:a.reduce((s,r)=>s+r.eligible,0),folds:a.reduce((s,r)=>s+r.folds,0),maxVertexE:Math.max(...a.map(r=>r.maxVertexE)),metrics:{}};for(let k of ks){let v=a.map(r=>r.metrics[k]).filter(Boolean);out.metrics[k]={mean:v.reduce((s,r)=>s+r.mean*r.n,0)/v.reduce((s,r)=>s+r.n,0),max:Math.max(...v.map(r=>r.max))};}summary.groups[mode+" "+label]=out;}
if(typeof module!=="undefined"){console.log(JSON.stringify(summary,null,2));}else{store("skinDiffResults",summary);text({rows:summary.rows,vertexPoses:summary.vertexPoses,triChecks,triViolations,formulaErr,triMaxRatio,maxMoment,maxPacked,groups:Object.fromEntries(Object.entries(summary.groups).map(([k,v])=>[k,[v.eligible,v.sample,v.metrics.base_analytic?.mean,v.metrics.gradient_analytic?.mean,v.metrics.moment_analytic?.mean,v.metrics.angle_analytic?.mean,v.metrics.base_sampledSmooth.mean,v.metrics.gradient_sampledSmooth.mean,v.metrics.moment_sampledSmooth.mean,v.metrics.guardGrad_analytic?.mean,v.metrics.guardMoment_analytic?.mean]]))});}
