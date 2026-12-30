
function run(){
const arr=(n,f)=>Array.from({length:n},(_,i)=>f(i)),dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0),norm=a=>Math.hypot(...a),mul=(a,k)=>a.map(v=>v*k),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],normalize=a=>mul(a,1/norm(a)),tr=A=>arr(3,j=>A.map(r=>r[j])),mm=(A,B)=>{let T=tr(B);return A.map(a=>T.map(b=>dot(a,b)))},mv=(A,x)=>A.map(r=>dot(r,x)),diag=v=>arr(3,i=>arr(3,j=>i===j?v[i]:0)),angle=(a,b)=>Math.atan2(norm(cross(a,b)),dot(a,b))*180/Math.PI;
let seed=291742;const rnd=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
function rot(){let x=rnd()*Math.PI*2,y=rnd()*Math.PI*2,z=rnd()*Math.PI*2,c=Math.cos,s=Math.sin;return mm(mm([[c(x),-s(x),0],[s(x),c(x),0],[0,0,1]],[[c(y),0,s(y)],[0,1,0],[-s(y),0,c(y)]]),[[1,0,0],[0,c(z),-s(z)],[0,s(z),c(z)]])}
function randScale(){return 2**(4*rnd()-2)}
function transform(kind){if(kind==="rigid")return rot();if(kind==="uniform"){let k=randScale()*(rnd()<.2?-1:1);return rot().map(r=>mul(r,k));}if(kind==="row_scaled")return rot().map(r=>mul(r,randScale()));if(kind==="orthogonal")return mm(rot(),diag(arr(3,()=>randScale()*(rnd()<.2?-1:1))));
 if(kind==="near_uniform")return mm(rot(),diag(arr(3,()=>1+.002*(2*rnd()-1))));
 if(kind==="hierarchy")return mm(mm(mm(rot(),diag(arr(3,()=>randScale()))),rot()),diag(arr(3,()=>randScale())));
 if(kind==="hierarchy_near")return mm(mm(rot(),diag(arr(3,()=>1+.001*(2*rnd()-1)))),rot());
 if(kind==="equal_shear"){let c=.5+.48*rnd();return mm(rot(),[[1,c,0],[0,Math.sqrt(1-c*c),0],[0,0,1]])}
 if(kind==="small_shear"){let c=.3+.5*rnd(),k=10**(-3+2*rnd());return mm(rot(),[[1,c,0],[0,Math.sqrt(1-c*c),0],[0,0,1]]).map(r=>mul(r,k));}
 if(kind==="equal_tiny"){let c=.0001+ .002*rnd();return mm(rot(),[[1,c,0],[0,Math.sqrt(1-c*c),0],[0,0,1]])}
 if(kind==="singular"){let c=.99999+.000009*rnd();return mm(rot(),[[1,c,.18],[0,Math.sqrt(1-c*c),.21],[0,0,1e-5]])}
 if(kind==="scale_extreme"){let scale=2**(-120+240*rnd());return mm(mm(rot(),diag(arr(3,()=>randScale()))),rot()).map(r=>mul(r,scale))}
 return [[1,0,0],[0,1,0],[0,0,1]];
}
function eig(A){let B=A.map(r=>r.slice()),Q=diag([1,1,1]);for(let s=0;s<32;s++){let peak=0;for(let p=0;p<3;p++)for(let q=p+1;q<3;q++){let v=B[p][q];peak=Math.max(peak,Math.abs(v));if(Math.abs(v)<1e-15)continue;let z=.5*Math.atan2(2*v,B[q][q]-B[p][p]),c=Math.cos(z),t=Math.sin(z),a=B[p][p],d=B[q][q];for(let i=0;i<3;i++)if(i!==p&&i!==q){let x=B[i][p],y=B[i][q];B[i][p]=B[p][i]=c*x-t*y;B[i][q]=B[q][i]=t*x+c*y}B[p][p]=c*c*a+t*t*d-2*c*t*v;B[q][q]=t*t*a+c*c*d+2*c*t*v;B[p][q]=B[q][p]=0;for(let i=0;i<3;i++){let x=Q[i][p],y=Q[i][q];Q[i][p]=c*x-t*y;Q[i][q]=t*x+c*y;}}if(peak<1e-14)break;}
 let order=[0,1,2].sort((i,j)=>B[i][i]-B[j][j]);return {values:order.map(i=>Math.max(0,B[i][i])),vecs:order.map(i=>Q.map(r=>r[i]))};
}
let buf=new ArrayBuffer(8),f64=new Float64Array(buf),bits=new BigUint64Array(buf);function up(x){if(!Number.isFinite(x)||x===Infinity)return x;if(x===0)return Number.MIN_VALUE;f64[0]=x;bits[0]+=x>0?1n:-1n;return f64[0]}function down(x){return -up(-x)}
const plus=(a,b)=>up(a+b),times=(a,b)=>up(a*b);
function gram(M){let C=tr(M),G=C.map(a=>C.map(b=>dot(a,b))),L=arr(3,()=>arr(3,()=>0)),U=arr(3,()=>arr(3,()=>0));
 // Scaled represented binary32 inputs: each product fits binary64 exactly barring impossible dynamic range here.
 // Use directed interval accumulation for the three products; source F64/double build requires product bounds too.
 for(let i=0;i<3;i++)for(let j=0;j<3;j++){let l=0,u=0;for(let k=0;k<3;k++){let p=C[i][k]*C[j][k];l=down(l+p);u=up(u+p)}L[i][j]=l;U[i][j]=u}
 let Cabs=arr(3,i=>arr(3,j=>Math.max(Math.abs(L[i][j]),Math.abs(U[i][j])))),row=Cabs.map(r=>r.reduce((s,v)=>plus(s,v),0)),gersh=Math.max(...arr(3,i=>plus(U[i][i],Cabs[i].filter((_,j)=>i!==j).reduce((s,v)=>plus(s,v),0)))),low=Math.min(...arr(3,i=>down(L[i][i]-Cabs[i].filter((_,j)=>i!==j).reduce((s,v)=>plus(s,v),0))));
 const muL=down(down(down(L[0][0]+L[1][1])+L[2][2])/3),muU=up(up(up(U[0][0]+U[1][1])+U[2][2])/3);
 let variance=0;for(let i=0;i<3;i++){let v=Math.max(Math.abs(down(L[i][i]-muU)),Math.abs(up(U[i][i]-muL)));variance=plus(variance,times(v,v));for(let j=i+1;j<3;j++)variance=plus(variance,times(2,times(Cabs[i][j],Cabs[i][j])))}
 let trace=plus(muU,up(Math.sqrt(times(up(2/3),variance))));
 let w=row.map(v=>Math.max(v,1e-100)),coll=0;for(let i=0;i<3;i++){let S=Cabs[i].reduce((s,v,j)=>plus(s,times(v,w[j])),0);coll=Math.max(coll,up(S/w[i]))}
 let all=Math.min(gersh,trace,coll),frob=up(U[0][0]+up(U[1][1]+U[2][2])),pow2=0;for(let i=0;i<3;i++)for(let j=0;j<3;j++)pow2=plus(pow2,times(Cabs[i][j],Cabs[i][j]));let trace2=up(Math.sqrt(pow2));
 return {G,L,U,gersh,low,trace,coll,trace2,all,frob};
}
function invT(M){let a=M[0],b=M[1],c=M[2],d=dot(a,cross(b,c));if(d===0)return null;return [cross(b,c),cross(c,a),cross(a,b)].map(r=>mul(r,1/d))}
function chooseLOD(scale,t){let k=0;for(let v of [.01,.025,.055,.11,.23,.45]){if(v*scale>t)break;k++}return k}
const cLimit=.999,angleCap=Math.asin((1-cLimit*cLimit)/(1+cLimit*cLimit))*180/Math.PI;
let groups={},viol=0,badNormalBound=0,invalid=0,phase={};
for(let kind of ["rigid","uniform","row_scaled","orthogonal","near_uniform","hierarchy","hierarchy_near","equal_shear","equal_tiny","small_shear","singular","scale_extreme"]){
 let st={n:1600,oldFalse:0,newFalse:0,oldWrong:0,newWrong:0,gershWrong:0,gershUniform:0,conformalUniform:0,conformalWrong:0,normalizedConformalUniform:0,normalizedConformalWrong:0,unnecessaryNew:0,floatUpperBad:0,oldMaxAngle:0,newMaxAngle:0,meanOldRel:0,worstTimes:{gersh:0,trace:0,coll:0,trace2:0,all:0},meanTimes:{gersh:0,trace:0,coll:0,trace2:0,all:0},oldUnsafe:0,newFiner:0,gershFiner:0,lodN:0,normalBad:0,oldSourceExtreme:0};for(let i=0;i<st.n;i++){
  let orig=transform(kind).map(r=>r.map(Math.fround)),mx=Math.max(...orig.flatMap(r=>r.map(Math.abs)));if(!(mx>0&&Number.isFinite(mx))){invalid++;continue}
  let scale=2**Math.floor(Math.log2(mx)),M=orig.map(r=>mul(r,1/scale)),b=gram(M),E=eig(b.G),val=E.values,lo=val[0],hi=val[2],sigma=Math.sqrt(hi),trueWorst=lo>0?Math.asin(Math.min(1,(hi-lo)/(hi+lo)))*180/Math.PI:90;
  let source=tr(orig).map(a=>{let r=Math.fround(Math.fround(Math.fround(a[0]*a[0])+Math.fround(a[1]*a[1]))+Math.fround(a[2]*a[2]));return Math.fround(Math.sqrt(r))}),maxS=Math.max(...source),minS=Math.min(...source);if(!Number.isFinite(maxS)||maxS===0)st.oldSourceExtreme++;
  let dotF=(a,b)=>Math.fround(Math.fround(Math.fround(a[0]*b[0])+Math.fround(a[1]*b[1]))+Math.fround(a[2]*b[2])),conformal=m=>{let T=tr(m),d=T.map(a=>dotF(a,a)),eq=(a,b)=>a===b||Math.abs(Math.fround(a-b))<Math.max(Math.fround(.00001*Math.abs(a)),Math.fround(.00001));return eq(d[0],d[1])&&eq(d[0],d[2])&&Math.abs(dotF(T[0],T[1]))<.00001&&Math.abs(dotF(T[0],T[2]))<.00001&&Math.abs(dotF(T[1],T[2]))<.00001};
 let col=Math.sqrt(Math.max(...b.G.map((r,i)=>r[i]))),colMin=Math.sqrt(Math.min(...b.G.map((r,i)=>r[i]))),oldUniform=!(maxS>0&&Math.fround(minS/maxS)<cLimit),newUniform=b.low>0&&b.low>=up(times(cLimit,cLimit)*b.all);
  if(oldUniform)st.oldFalse++;if(newUniform)st.newFalse++;let gu=b.low>0&&b.low>=up(times(cLimit,cLimit)*b.gersh),cu=conformal(orig),cn=conformal(M);st.gershUniform+=gu;st.conformalUniform+=cu;st.normalizedConformalUniform+=cn;if(gu&&trueWorst>angleCap+1e-7)st.gershWrong++;if(cu&&trueWorst>angleCap+1e-7)st.conformalWrong++;if(cn&&trueWorst>angleCap+1e-7)st.normalizedConformalWrong++;
  if(oldUniform&&trueWorst>angleCap+1e-7)st.oldWrong++;
  if(newUniform&&trueWorst>angleCap+1e-7)st.newWrong++;
  if(!newUniform&&trueWorst<=angleCap)st.unnecessaryNew++;
  let upper=up(Math.sqrt(b.all)),gup=up(Math.sqrt(b.gersh));let fbuf=new ArrayBuffer(4),fView=new Float32Array(fbuf),iView=new Uint32Array(fbuf),realUpper=up(scale*upper);fView[0]=realUpper;if(fView[0]<realUpper)iView[0]++;if(fView[0]<sigma*scale*(1-1e-12))st.floatUpperBad++;if(upper+1e-12<sigma)viol++;
  st.meanOldRel+=col/sigma;for(let k of ["gersh","trace","coll","trace2","all"]){let ratio=Math.sqrt(b[k])/sigma;st.meanTimes[k]+=ratio;st.worstTimes[k]=Math.max(st.worstTimes[k],ratio);if(ratio<1-1e-11)viol++;}
  let iv=invT(M);if(iv){let worstN=normalize(E.vecs[0].map((v,j)=>v+E.vecs[2][j]));let sample=angle(normalize(mv(M,worstN)),normalize(mv(iv,worstN)));if(Math.abs(sample-trueWorst)>1e-4&&lo>1e-10)badNormalBound++;for(let j=0;j<5;j++){let n=normalize(arr(3,()=>2*rnd()-1)),a=angle(normalize(mv(M,n)),normalize(mv(iv,n)));if(a>trueWorst+1e-4&&lo>1e-10)st.normalBad++;}
   if(oldUniform)st.oldMaxAngle=Math.max(st.oldMaxAngle,sample);if(newUniform)st.newMaxAngle=Math.max(st.newMaxAngle,sample);}
  for(let j=0;j<16;j++){let t=sigma*2**(-7+7*rnd()),r=chooseLOD(sigma,t),o=chooseLOD(col,t),n=chooseLOD(upper,t),g=chooseLOD(gup,t);st.lodN++;if(o>r)st.oldUnsafe++;if(n>r)viol++;if(n<r)st.newFiner++;if(g<r)st.gershFiner++;}
 }
 st.meanOldRel/=st.n;for(let k of Object.keys(st.meanTimes))st.meanTimes[k]/=st.n;groups[kind]=st;
}
const W=72,H=56,frames=[],renderMetrics=[];
for(let c of [.001,.35,.6,.9]){let M=[[1,c,0],[0,Math.sqrt(1-c*c),0],[0,0,1]],I=invT(M),base=[],exact=[],diff=[],sq=0,peak=0,n=0;let L=normalize([-.35,.42,.82]),V=[0,0,1],half=normalize(L.map((x,i)=>x+V[i]));
 function shade(q){let nl=Math.max(0,dot(q,L)),nv=Math.max(1e-4,dot(q,V)),nh=Math.max(0,dot(q,half)),lh=Math.max(0,dot(L,half)),r=.38,a=r*r,k=a/(1-nh*nh+nh*nh*a*a),D=k*k/Math.PI,G=.5/(2*nl*nv*(1-a)+(nl+nv)*a),f=.07+.93*(1-lh)**5,spec=nl*D*G*f;return [.38,.24,.12].map(v=>.03+nl*v/Math.PI+spec)}
 for(let y=0;y<H;y++)for(let x=0;x<W;x++){let px=(x-(W-1)/2)*.045,py=((H-1)/2-y)*.04,uy=py/Math.sqrt(1-c*c),ux=px-c*uy,r=ux*ux+uy*uy;if(r>1){base.push([24,27,34]);exact.push([24,27,34]);diff.push([24,27,34]);continue}let N=[ux,uy,Math.sqrt(1-r)],wrong=normalize(mv(M,N)),good=normalize(mv(I,N)),a=shade(wrong),b=shade(good),tone=v=>Math.round(255*Math.sqrt(v/(1+v))),err=angle(wrong,good);base.push(a.map(tone));exact.push(b.map(tone));diff.push([Math.min(255,Math.round(err*255/90)),25,50]);for(let k=0;k<3;k++){sq+=(a[k]-b[k])**2;n++;peak=Math.max(peak,Math.abs(a[k]-b[k]))}}
 frames.push([base,exact,diff]);renderMetrics.push({shear:c,linearRMSE:Math.sqrt(sq/n),peak,foregroundChannels:n});}
return {angleCap,groups,viol,badNormalBound,invalid,W,H,frames,renderMetrics};
}
const result=run(),{frames,...metrics}=result;if(result.viol||result.badNormalBound||Object.values(result.groups).some(g=>g.newWrong||g.floatUpperBad))throw Error("unexpected Gram bound discrepancy");console.log(JSON.stringify(metrics,null,2));if(process.argv.includes("--filmstrip")){const fs=await import("node:fs"),W=result.W,H=result.H,labels=["Native-like model normal","Inverse transpose","Angle error (red)"];let out='<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="1280" viewBox="0 0 240 256"><rect width="240" height="256" fill="#16191f"/>';for(let j=0;j<frames.length;j++)for(let k=0;k<3;k++){let ox=k*80+4,oy=j*64+7;out+='<text x="'+ox+'" y="'+(oy-3)+'" font-family="monospace" font-size="2.65" fill="white">'+result.renderMetrics[j].shear+' '+labels[k]+'</text><g shape-rendering="crispEdges" transform="translate('+ox+' '+oy+')">';let paths=new Map();for(let i=0;i<frames[j][k].length;i++){let col=frames[j][k][i].map(z=>z.toString(16).padStart(2,"0")).join(""),d="M"+(i%W)+","+Math.floor(i/W)+"h1v1h-1z";paths.set(col,(paths.get(col)||"")+d)}for(let [c,p] of paths)out+='<path fill="#'+c+'" d="'+p+'"/>';out+='</g>'}out+='</svg>';fs.writeFileSync("filmstrip.svg",out);}
