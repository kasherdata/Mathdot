
function run(){
 const pi=Math.PI,deg=180/pi,R=.38,target=.5/deg;
 const len=x=>Math.hypot(...x),dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0),mul=(a,k)=>a.map(v=>v*k),add=(a,b)=>a.map((v,i)=>v+b[i]),sub=(a,b)=>a.map((v,i)=>v-b[i]),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=x=>mul(x,1/len(x)),proj=(x,n)=>sub(x,mul(n,dot(x,n))),ang=(a,b)=>Math.atan2(len(cross(a,b)),dot(a,b))*deg;
 const T=[[0,0,-1],[1,0,0],[1,0,0]],B=[[0,1,0],[0,0,-1],[0,1,0]];
 function f(r,q){return r/Math.sqrt(1-r*r)-q*r}
 function opt(r){let a=1,b=1/Math.sqrt(1-r*r);for(let i=0;i<80;i++){let q=(a+b)/2,r0=Math.sqrt(Math.max(0,1-q**(-2/3)));if(f(r,q)>-f(r0,q))a=q;else b=q}let q=(a+b)/2,r0=Math.sqrt(Math.max(0,1-q**(-2/3)));return {q,r0,E:Math.max(f(r,q),-f(r0,q))}}
 function limit(mode){let a=0,b=.9;for(let i=0;i<80;i++){let r=(a+b)/2,z=Math.sqrt(1-r*r),e=mode==="root"?Math.SQRT2*r*(1-z)/(z*z):mode==="mean"?r*(1-z)/(2*z*z):mode==="mid"?r*(1/z-1)/2:opt(r).E;if(e<=target)a=r;else b=r}return a}
 const q=opt(R).q,E=opt(R).E;
 let seed=91837;const random=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
 function sphere(){let z=2*random()-1,t=2*pi*random(),r=Math.sqrt(1-z*z);return [r*Math.cos(t),r*Math.sin(t),z]}
 function weights(n,k){let w=n.map(v=>Math.abs(v)**k);return mul(w,1/w.reduce((s,v)=>s+v,0))}
 const chart=(i,xy)=>add(mul(T[i],xy[0]),mul(B[i],xy[1]));
 function full(n,w,xy){let a=[0,0,0];for(let i=0;i<3;i++){let z=Math.sqrt(1-dot(xy[i],xy[i]));a=add(a,mul(chart(i,xy[i]),w[i]/z))}return norm(add(n,proj(a,n)))}
 function fixed(n,w,xy,c=q){let a=[0,0,0];for(let i=0;i<3;i++)a=add(a,mul(chart(i,xy[i]),w[i]*c));return norm(add(n,proj(a,n)))}
 function shared(n,w,xy){let a=[0,0,0],mu=0;for(let i=0;i<3;i++){mu+=w[i]*Math.sqrt(1-dot(xy[i],xy[i]));a=add(a,mul(chart(i,xy[i]),w[i]))}return norm(add(n,proj(mul(a,1/mu),n)))}
 function native(n,w,xy,depth=1){let avg=[0,0],t=[0,0,0],b=[0,0,0];for(let i=0;i<3;i++){avg=add(avg,mul(xy[i],w[i]));t=add(t,mul(T[i],Math.abs(n[i])));b=add(b,mul(B[i],Math.abs(n[i])))}t=norm(t);b=norm(b);return norm(add(mul(n,1-depth+depth*Math.sqrt(Math.max(0,1-dot(avg,avg)))),mul(add(mul(t,avg[0]),mul(b,avg[1])),depth)))}
 const F=Math.fround, fm=(a,b)=>F(F(a)*F(b)),fa=(a,b)=>F(F(a)+F(b)),fs=(a,b)=>F(F(a)-F(b)),fd=(a,b)=>F(F(a)/F(b)),fDot=(a,b)=>a.reduce((s,x,i)=>fa(s,fm(x,b[i])),0),fNorm=a=>{const l=F(Math.sqrt(fDot(a,a)));return a.map(x=>fd(x,l))};
 function fixedF32(n,w,xy){n=fNorm(n.map(F));let a=[0,0,0];for(let i=0;i<3;i++)for(let j=0;j<3;j++)a[j]=fa(a[j],fm(w[i],fa(fm(T[i][j],xy[i][0]),fm(B[i][j],xy[i][1]))));a=a.map(x=>fm(x,q));let d=fDot(a,n);return fNorm(a.map((x,i)=>fa(n[i],fs(x,fm(n[i],d)))))}
 function disk(r,edge=false){let a=2*pi*random(),u=r*(edge?1:Math.sqrt(random()));return [u*Math.cos(a),u*Math.sin(a)]}
 let stats={n:0,boundViol:0,float32Viol:0,maxFixed:0,maxF32:0,maxShared:0,maxNative:0,meanFixed:0,meanF32:0,meanShared:0,meanNative:0,fp32Delta:0};
 for(let i=0;i<40000;i++){
  let N=sphere(),w=weights(N,1+7*random()),xy=Array.from({length:3},()=>{if(i%2===0)return disk(R,i%8===0);let a=Array.from({length:8},()=>disk(R,true)),p=a.map(()=>random()),ps=p.reduce((s,v)=>s+v);return a.reduce((s,v,j)=>add(s,mul(v,p[j]/ps)),[0,0])});
  const ref=full(N,w,xy),f=fixed(N,w,xy),ff=fixedF32(N,w,xy),sc=shared(N,w,xy),na=native(N,w,xy);
  const errors=[ang(ref,f),ang(ref,ff),ang(ref,sc),ang(ref,na)];stats.n++;
  stats.maxFixed=Math.max(stats.maxFixed,errors[0]);stats.maxF32=Math.max(stats.maxF32,errors[1]);stats.maxShared=Math.max(stats.maxShared,errors[2]);stats.maxNative=Math.max(stats.maxNative,errors[3]);stats.meanFixed+=errors[0];stats.meanF32+=errors[1];stats.meanShared+=errors[2];stats.meanNative+=errors[3];stats.fp32Delta=Math.max(stats.fp32Delta,ang(f,ff));if(errors[0]>E*deg+1e-10)stats.boundViol++;if(errors[1]>.5)stats.float32Viol++;
 }for(let key of ["meanFixed","meanF32","meanShared","meanNative"])stats[key]/=stats.n;
 let r0=opt(R).r0,s1=R/Math.sqrt(1-R*R),s2=r0/Math.sqrt(1-r0*r0),w1=s2/(s1+s2),N=[0,Math.sqrt(w1),Math.sqrt(1-w1)],w=[0,w1,1-w1],xy=[[0,0],[R,0],[-r0,0]],extreme={N,w,xy,E:E*deg,angle:ang(full(N,w,xy),fixed(N,w,xy)),f32Angle:ang(full(N,w,xy),fixedF32(N,w,xy)),slopeDifference:E,expectedAngle:Math.atan(E)*deg};
 // UNORM8/BC5-like model: independently quantized endpoints and nearest of 8 interpolated palette values. Not actual GPU decode nor native encoder.
 let encoding={blocks:6000,rgbaOutside:0,bc5Outside:0,maxOriginal:0,maxRGBA:0,maxBC5:0,maxOvershoot:0},encode=x=>Math.round(255*(x*.5+.5)),decode=x=>2*x/255-1;
 function bc(xs){let hi=encode(Math.max(...xs)),lo=encode(Math.min(...xs));let palette=[hi,lo,...Array.from({length:6},(_,j)=>((6-j)*hi+(j+1)*lo)/7)];return xs.map(x=>decode(palette.reduce((a,b)=>Math.abs(decode(a)-x)<=Math.abs(decode(b)-x)?a:b)))}
 for(let i=0;i<encoding.blocks;i++){let block=Array.from({length:16},()=>disk(R,i%2===0));let ra=block.map(v=>v.map(x=>decode(encode(x)))),x=bc(block.map(v=>v[0])),y=bc(block.map(v=>v[1])),ba=x.map((v,j)=>[v,y[j]]);let a=Math.max(...block.map(len)),b=Math.max(...ra.map(len)),c=Math.max(...ba.map(len));encoding.maxOriginal=Math.max(encoding.maxOriginal,a);encoding.maxRGBA=Math.max(encoding.maxRGBA,b);encoding.maxBC5=Math.max(encoding.maxBC5,c);encoding.maxOvershoot=Math.max(encoding.maxOvershoot,c-a);if(b>R+1e-12)encoding.rgbaOutside++;if(c>R+1e-12)encoding.bc5Outside++;}
 // Exact height and weight derivative challenger. UV1 signs as generated; positive normal green means image-v derivative sign reversed.
 const H=(u,v)=>.045*Math.sin(4*u+1.3*v)+.026*Math.cos(1.7*u-3.2*v);
 const du=(u,v)=>.18*Math.cos(4*u+1.3*v)-.0442*Math.sin(1.7*u-3.2*v),dv=(u,v)=>.0585*Math.cos(4*u+1.3*v)+.0832*Math.sin(1.7*u-3.2*v);
 const uv=(p,i,S)=>{let q=p.map((x,j)=>x*S[j]);return i===0?[-q[2],-q[1]]:i===1?[q[0],q[2]]:[q[0],-q[1]]};
 function hAt(p,n,S){let w=weights(n,2);return w.reduce((a,b,i)=>a+b*H(...uv(p,i,S)),0)}
 function slopes(p,n,S,scaled){let w=weights(n,2),g=[0,0,0];for(let i=0;i<3;i++){let c=uv(p,i,S),v=add(mul(T[i],du(...c)),mul(B[i],-dv(...c)));if(scaled)v=v.map((a,j)=>a*S[j]);g=add(g,mul(v,w[i]))}return proj(g,n);}
 let height={};for(let kind of ["planar_unit","planar_scaled","planar_negative","sphere_frozen","sphere_variable"]){let st={n:1000,meanScaled:0,maxScaled:0,meanUnscaled:0,maxUnscaled:0};for(let i=0;i<st.n;i++){let n=sphere(),p=kind.startsWith("sphere")?n:mul(sphere(),2*random()),ax=norm(cross(n,Math.abs(n[2])<.8?[0,0,1]:[1,0,0])),ay=cross(n,ax),S=kind==="planar_scaled"?[2,.4,1.7]:kind==="planar_negative"?[-1.4,.7,1.7]:[1,1,1],eps=1e-5;
  const sample=(t,k)=>{let pp=add(p,mul(t,k));if(kind.startsWith("sphere"))pp=norm(pp);return hAt(pp,kind==="sphere_variable"?pp:n,S)};
  const fd0=(sample(ax,eps)-sample(ax,-eps))/(2*eps),fd1=(sample(ay,eps)-sample(ay,-eps))/(2*eps),gref=add(mul(ax,fd0),mul(ay,fd1)),nref=norm(sub(n,gref)),ns=norm(sub(n,slopes(p,n,S,true))),nu=norm(sub(n,slopes(p,n,S,false)));let a=ang(nref,ns),b=ang(nref,nu);st.meanScaled+=a;st.meanUnscaled+=b;st.maxScaled=Math.max(st.maxScaled,a);st.maxUnscaled=Math.max(st.maxUnscaled,b);
 } st.meanScaled/=st.n;st.meanUnscaled/=st.n;height[kind]=st}
 // Exact dominant-chart normal_scale semantics, and a concrete nonuniform transform counterexample.
 const d=.3,axisN=[0,0,1],axisW=[0,0,1],axisXY=[[0,0],[0,0],[.35,.13]],nativeDepth=native(axisN,axisW,axisXY,d),slopeDepth=norm(add(axisN,mul(chart(2,axisXY[2]),d/Math.sqrt(1-dot(axisXY[2],axisXY[2]))))),compatDepth=norm(add(axisN,mul(chart(2,axisXY[2]),d/(1-d+d*Math.sqrt(1-dot(axisXY[2],axisXY[2]))))));
 const axisDepth={nativeVsScaledSlopeDegrees:ang(nativeDepth,slopeDepth),nativeVsCompatibilityDegrees:ang(nativeDepth,compatDepth)};
 // Actual generated world triplanar vertex T/B use inverse(MODEL_NORMAL_MATRIX), then Forward+ model matrix;
// a positive diagonal nonuniform model thus stretches built axes by squared scale before normalization.
 const nw=norm([.6,.4,.68]),ww=weights(nw,2),xyw=[[.23,-.16],[-.16,.17],[.27,.08]],scale=[3,.5,1.7],tw=norm(T.reduce((a,v,i)=>add(a,mul(v,Math.abs(nw[i]))),[0,0,0])),bw=norm(B.reduce((a,v,i)=>add(a,mul(v,Math.abs(nw[i]))),[0,0,0])),tStretch=norm(tw.map((x,i)=>x*scale[i]*scale[i])),bStretch=norm(bw.map((x,i)=>x*scale[i]*scale[i])),av=xyw.reduce((a,v,i)=>add(a,mul(v,ww[i])),[0,0]),z=Math.sqrt(1-dot(av,av)),nativeStretched=norm(add(mul(nw,z),add(mul(tStretch,av[0]),mul(bStretch,av[1])))),nativeRigid=native(nw,ww,xyw),worldRef=full(nw,ww,xyw);
 // local bump transport and world-projected transformed-vector semantics do not commute with nonuniform scales.
 const Nlocal=norm(nw.map((x,i)=>x*scale[i])),wl=weights(Nlocal,2),localBump=full(Nlocal,wl,xyw),transport=norm(localBump.map((x,i)=>x/scale[i]));let sum=[0,0,0];for(let i=0;i<3;i++)sum=add(sum,mul(chart(i,xyw[i]).map((x,j)=>x*scale[j]),wl[i]/Math.sqrt(1-dot(xyw[i],xyw[i]))));const wrongWorld=norm(add(nw,proj(sum,nw)));
 const transform={scale,worldNormal:nw,worldRigidVsNonuniformGeneratedDegrees:ang(nativeRigid,nativeStretched),worldRefVsStretchedDegrees:ang(worldRef,nativeStretched),localThenInverseTransposeVsProjectTransformedVectorDegrees:ang(transport,wrongWorld)};
 return {R,opt:opt(R),transform,rhoLimits:Object.fromEntries(["root","mean","mid","opt"].map(k=>[k,limit(k)])),stats,extreme,encoding,height,axisDepth};
}

const result=run();if(result.stats.boundViol||result.stats.float32Viol)throw Error("unexpected bound violation");console.log(JSON.stringify(result,null,2));
