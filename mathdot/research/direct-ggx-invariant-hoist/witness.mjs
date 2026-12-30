const F=Math.fround,H=Math.f16round;let seed=12345678;const rnd=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return(seed>>>8)/16777216;};
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
function makeOps(R,half){
 let add=(x,y)=>R(x+y),sub=(x,y)=>R(x-y),mul=(x,y)=>R(x*y),div=(x,y)=>R(x/y),dot=(a,b)=>add(add(mul(a[0],b[0]),mul(a[1],b[1])),mul(a[2],b[2]));
 let norm=a=>{let l=R(Math.sqrt(dot(a,a)));return a.map(x=>div(x,l));};
 let cross=(a,b)=>[sub(mul(a[1],b[2]),mul(a[2],b[1])),sub(mul(a[2],b[0]),mul(a[0],b[2])),sub(mul(a[0],b[1]),mul(a[1],b[0]))];
 let mix=(a,b,t)=>add(mul(a,sub(R(1),t)),mul(b,t));
 let sch=u=>{let m=sub(R(1),u),m2=mul(m,m);return mul(mul(m2,m2),m);};
 let sat=x=>half?Math.min(R(65504),R(x)):x;
 function pre(N,V,r,f,m){let nv=Math.max(dot(N,V),R(1e-4)),a=mul(r,r),f90=clamp(dot(f,[R(50*.33),R(50*.33),R(50*.33)]),m,R(1));return {nv,a,f90,span:f.map(x=>sub(f90,x)),sv:sch(nv)};}
 function light(N,V,L,A,r,f,m,color,atten,spec,energy,burley,cache){
  let p=cache||pre(N,V,r,f,m),NL=Math.min(add(A,dot(N,L)),R(1)),cNL=Math.max(NL,R(0)),h=norm(V.map((x,i)=>add(x,L[i]))),LH=clamp(add(A,dot(L,h)),R(0),R(1));
  let diffuse=R(0);
  if(m<R(1)){
   if(burley){let fd90=sub(mul(mul(mul(R(2),LH),LH),r),R(.5));let fdv=add(R(1),mul(fd90,p.sv)),fdl=add(R(1),mul(fd90,sch(cNL)));diffuse=mul(mul(mul(R(1/Math.PI),fdv),fdl),cNL);}
   else diffuse=mul(cNL,R(1/Math.PI));
  }
  let diff=color.map(x=>mul(mul(x,diffuse),atten)),sp=[0,0,0];
  if(r>0){
   let NH=clamp(add(A,dot(N,h)),R(0),R(1)),a=mul(NH,p.a),k;
   if(half){let nxh=cross(N,h);k=div(p.a,add(dot(nxh,nxh),mul(a,a)));}else k=div(p.a,add(sub(R(1),mul(NH,NH)),mul(a,a)));
   let D=sat(mul(mul(k,k),R(1/Math.PI))),G=sat(div(R(.5),mix(mul(mul(R(2),cNL),p.nv),add(cNL,p.nv),p.a)));
   let s=sch(LH),Fres=f.map((x,i)=>add(x,mul(p.span[i],s)));
   sp=energy.map((x,i)=>mul(mul(mul(mul(mul(mul(mul(x,cNL),D),Fres[i]),G),color[i]),atten),spec));
  }
  return [...diff,...sp];
 }
 return {norm,pre,light};
}
const fops=makeOps(F,false);const vec=()=>fops.norm([F(rnd()*2-1),F(rnd()*2-1),F(rnd()*2-1)]);
let results=[];
for(let half of [false,true])for(let burley of [false,true]){
 let R=half?H:F,op=makeOps(R,half),s={half,burley,pixels:2000,lights:0,components:0,mismatch:0,nonfiniteRefused:0,directionalSharedNVInputDiff:0,directionalSharedOutputDiff:0,maxWrongReuse:0,maxWrongRelative:0};
 for(let i=0;i<2000;i++){
  let n=vec().map(R),view=vec(),v=view.map(R),vd=fops.norm(view).map(R),f=[R(.04+rnd()*.5),R(.04+rnd()*.5),R(.04+rnd()*.5)],r=i%29===0?R(0):R(.05+rnd()*.95),m=i%11===0?R(1):R(rnd()),energy=[R(1),R(.9),R(1.1)];
  let pre=op.pre(n,v,r,f,m),pred=op.pre(n,vd,r,f,m);
  if(pre.nv!==pred.nv)s.directionalSharedNVInputDiff++;
  let accum=Array(6).fill(R(0)),acc=accum.slice(),wrong=accum.slice();
  for(let j=0;j<32;j++){let L=vec().map(R),isDir=j%4===0,W=isDir?vd:v,c=[R(rnd()*.8),R(rnd()*.8),R(rnd()*.8)],A=R(rnd()*.05),atten=R(.1+rnd()*.9),spec=R(.2+rnd()*.8);
   let a=op.light(n,W,L,A,r,f,m,c,atten,spec,energy,burley,null),b=op.light(n,W,L,A,r,f,m,c,atten,spec,energy,burley,isDir?pred:pre),w=op.light(n,W,L,A,r,f,m,c,atten,spec,energy,burley,pre);
   if(a.some(x=>!Number.isFinite(x))||b.some(x=>!Number.isFinite(x))||w.some(x=>!Number.isFinite(x))){s.nonfiniteRefused++;continue;}
   s.lights++;for(let k=0;k<6;k++){s.components++;if(!Object.is(a[k],b[k]))s.mismatch++;if(isDir&&!Object.is(a[k],w[k]))s.directionalSharedOutputDiff++;if(isDir){s.maxWrongReuse=Math.max(s.maxWrongReuse,Math.abs(a[k]-w[k]));if(Math.abs(a[k])>1e-6)s.maxWrongRelative=Math.max(s.maxWrongRelative,Math.abs(a[k]-w[k])/Math.abs(a[k]));}accum[k]=R(accum[k]+a[k]);acc[k]=R(acc[k]+b[k]);}
  }
  for(let k=0;k<6;k++)if(Number.isFinite(accum[k])&&Number.isFinite(acc[k])&&!Object.is(accum[k],acc[k]))s.mismatch++;
 }
 results.push(s);
}
console.log(JSON.stringify(results));
