// 2D Gaussian slope quadrature for explicit mean/covariance only.
const PI=Math.PI;
function rng(seed){let x=seed|0;return()=>{x^=x<<13;x^=x>>>17;x^=x<<5;return(x>>>0)/4294967296}}
function gh(n){
 // Golub-Welsch for standard normal: diagonal zero, off-diagonal sqrt(i).
 let A=Array.from({length:n},()=>Array(n).fill(0)),V=Array.from({length:n},(_,i)=>Array.from({length:n},(_,j)=>+(i===j)));
 for(let i=1;i<n;i++)A[i-1][i]=A[i][i-1]=Math.sqrt(i);
 for(let sw=0;sw<100;sw++){
  let max=0;
  for(let p=0;p<n;p++)for(let q=p+1;q<n;q++){
   let a=A[p][q];max=Math.max(max,Math.abs(a));if(Math.abs(a)<1e-14)continue;
   let t=(A[q][q]-A[p][p])/(2*a),u=Math.sign(t||1)/(Math.abs(t)+Math.sqrt(1+t*t)),co=1/Math.sqrt(1+u*u),si=u*co;
   let app=A[p][p],aqq=A[q][q];
   A[p][p]=co*co*app-2*si*co*a+si*si*aqq;A[q][q]=si*si*app+2*si*co*a+co*co*aqq;A[p][q]=A[q][p]=0;
   for(let k=0;k<n;k++){if(k!==p&&k!==q){let ap=A[k][p],aq=A[k][q];A[k][p]=A[p][k]=co*ap-si*aq;A[k][q]=A[q][k]=si*ap+co*aq}
    let vp=V[k][p],vq=V[k][q];V[k][p]=co*vp-si*vq;V[k][q]=si*vp+co*vq}
  }
  if(max<1e-12)break;
 }
 let rule=A.map((row,i)=>[row[i],V[0][i]**2]).sort((a,b)=>a[0]-b[0]);
 for(let p=0;p<=6;p++){let exp=p%2?0:p===0?1:p===2?1:p===4?3:15,act=rule.reduce((s,[x,w])=>s+w*x**p,0);if(n>=4&&Math.abs(act-exp)>1e-8)throw Error("GH moment")}
 return rule
}
function tensor(rule){return rule.flatMap(([x,w])=>rule.map(([y,v])=>[x,y,w*v]))}
function ring(n,r,w,angle=0){return Array.from({length:n},(_,i)=>[r*Math.cos(angle+i*2*PI/n),r*Math.sin(angle+i*2*PI/n),w/n])}
const R7=[[0,0,.5],...ring(6,2,.5)],R3=ring(3,Math.sqrt(2),1),P3=ring(3,3*Math.sqrt(3)/(2*Math.sqrt(2*PI)),1),R5=[[0,0,1/3],...ring(4,Math.sqrt(3),2/3)],R9=tensor(gh(3)),REF40=tensor(gh(40)),REF64=tensor(gh(64));
for(let i=0;i<=5;i++)for(let j=0;i+j<=5;j++){
 let mom=p=>p%2?0:p===0?1:p===2?1:p===4?3:15;
 let e=mom(i)*mom(j),a=R7.reduce((s,[x,y,w])=>s+w*x**i*y**j,0);
 if(Math.abs(e-a)>1e-12)throw Error("7 moment")
}
function dir(z,az){let r=Math.sqrt(Math.max(0,1-z*z));return [r*Math.cos(az),r*Math.sin(az),z]}
function normalize(a){let n=Math.hypot(...a);return a.map(x=>x/n)}
function dot(a,b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]}
function evalRule(P,q){
 let sum=0,diff=0;
 for(let [x,y,w] of P){
  let u=q.sx*x,v=q.sy*y,n=normalize([q.mx+q.c*u-q.s*v,q.my+q.s*u+q.c*v,1]);
  let nl=dot(n,q.L),nv=dot(n,q.V),nh=dot(n,q.H);
  if(nl<=0||nv<=0||nh<=0)continue;
  let a2=q.alpha*q.alpha,D=a2/(PI*(1+(a2-1)*nh*nh)**2);
  let G1l=2*nl/(nl+Math.sqrt(a2+(1-a2)*nl*nl)),G1vDiv=2/(nv+Math.sqrt(a2+(1-a2)*nv*nv));
  sum+=w*D*G1l*G1vDiv*q.F/4;diff+=w*nl/PI;
 }
 return [sum,diff]
}
function make(seed,fam){
 let r=rng(seed),alpha=fam==="smooth"?.25+.65*r():fam==="glossy"?.06+.1*r():.15+.55*r();
 let sx=fam==="smooth"?alpha*(.03+.15*r()):fam==="glossy"?.04+.20*r():.08+.30*r(),sy=sx*(fam==="anisotropic"?.05+.2*r():.55+.45*r());
 let angle=2*PI*r(),mx=(r()-.5)*.06,my=(r()-.5)*.06,zL=fam==="grazing"?.03+.25*r():.4+.59*r(),zV=fam==="grazing"?.03+.25*r():.4+.59*r();
 let L=dir(zL,2*PI*r()),V=dir(zV,2*PI*r()),H=normalize(L.map((x,i)=>x+V[i])),F=.04+.96*(1-dot(V,H))**5;
 return {alpha,sx,sy,mx,my,c:Math.cos(angle),s:Math.sin(angle),L,V,H,F}
}
function test(){
 let out=[];
 for(let fam of ["smooth","glossy","anisotropic","grazing","broad"]){
  let stat={fam,queries:200,refusedRef:0,eligible:0,eligibleRef:0,eligibleRegress7:0,eligibleTolFail7:0,eligibleTolFail9:0,all:{},eligibleStats:{}};
  for(let k of ["p3","r3","r5","r7","r9"])for(let target of [stat.all,stat.eligibleStats])target[k]={sumSq:0,max:0,diffMax:0};
  for(let seed=1;seed<=200;seed++){
   let q=make(seed*919,fam),r=evalRule(REF64,q),r40=evalRule(REF40,q),re=Math.abs(r[0]-r40[0])/(.02+r[0]),gate=q.sx/q.alpha<=.2&&q.sy/q.sx>=.5&&Math.min(q.L[2],q.V[2])>=.35&&Math.hypot(q.mx,q.my)<=.1;
   stat.eligible+=gate;
   if(re>1e-4){stat.refusedRef++;continue}
   if(gate)stat.eligibleRef++;
   let errs={};
   for(let [name,P] of Object.entries({p3:P3,r3:R3,r5:R5,r7:R7,r9:R9})){
    let a=evalRule(P,q),e=Math.abs(a[0]-r[0])/(.02+r[0]),de=Math.abs(a[1]-r[1]);errs[name]=e;
    for(let t of gate?[stat.all,stat.eligibleStats]:[stat.all]){let z=t[name];z.sumSq+=e*e;z.max=Math.max(z.max,e);z.diffMax=Math.max(z.diffMax,de)}
   }
   if(gate){stat.eligibleRegress7+=errs.r7>errs.r9;stat.eligibleTolFail7+=errs.r7>1e-3;stat.eligibleTolFail9+=errs.r9>1e-3}
  }
  out.push(stat)
 }
 return out
}
function rotRule(q){
 const gx=q.sx*(q.c*q.H[0]+q.s*q.H[1]),gy=q.sy*(-q.s*q.H[0]+q.c*q.H[1]);
 return [[0,0,.5],...ring(6,2,.5,Math.atan2(gy,gx)+PI/12)]
}
function heldout(){
 let s={queries:600,eligible:0,uncertain:0,reg7:0,regRot:0,fail7:0,failRot:0,max7:0,maxRot:0,max9:0,sq7:0,sqRot:0,sq9:0,maxDiffuse:0,rotBetter:0,max5:0,fail5:0,sq5:0};
 for(let seed=1001;seed<1601;seed++){
  let q=make(seed*1277,seed%2?"smooth":"broad");
  // extra continuous variants rotate lighting and covariance; no fitting.
  if(seed%5===0){q.alpha*=.8}
  let gate=q.sx/q.alpha<=.2&&q.sy/q.sx>=.5&&Math.min(q.L[2],q.V[2])>=.35&&Math.hypot(q.mx,q.my)<=.1;
  if(!gate)continue;s.eligible++;
  let r=evalRule(REF64,q),r40=evalRule(REF40,q);
  if(Math.abs(r[0]-r40[0])/(.02+r[0])>1e-4){s.uncertain++;continue}
  let a=evalRule(R7,q),b=evalRule(rotRule(q),q),c=evalRule(R9,q),d=evalRule(R5,q);
  let e=v=>Math.abs(v[0]-r[0])/(.02+r[0]),ea=e(a),eb=e(b),ec=e(c);
  let ed=e(d);s.max5=Math.max(s.max5,ed);s.fail5+=ed>1e-3;s.sq5+=ed*ed;s.reg7+=ea>ec;s.regRot+=eb>ec;s.rotBetter+=eb<ea;s.fail7+=ea>1e-3;s.failRot+=eb>1e-3;
  s.max7=Math.max(s.max7,ea);s.maxRot=Math.max(s.maxRot,eb);s.max9=Math.max(s.max9,ec);s.sq7+=ea*ea;s.sqRot+=eb*eb;s.sq9+=ec*ec;s.maxDiffuse=Math.max(s.maxDiffuse,Math.abs(b[1]-r[1]));
 }
 return s
}
console.log(JSON.stringify(heldout(),null,2));
