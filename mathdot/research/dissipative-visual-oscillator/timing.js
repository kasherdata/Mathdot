// Nonlinear autonomous visual oscillator x'=y-F(x), y'=-x.
// Not physical x-position/velocity unless explicitly transformed; F odd nonnegative coeff.
function F(x,k){return x*(k[0]+x*x*(k[1]+x*x*k[2]))}
function energy(z){return (z[0]**2+z[1]**2)/2}
function rot(z,h){let c=Math.cos(h),s=Math.sin(h);return [c*z[0]+s*z[1],-s*z[0]+c*z[1]]}
function damp13(x,k,h){let [a,b]=k;if(a===0)return x/Math.sqrt(1+2*b*x*x*h);
 let e=Math.exp(-a*h),d=-Math.expm1(-2*a*h);return x*e/Math.sqrt(1+b/a*x*x*d)}
function damp(x,k,h){let u=damp13(x,k,h/2);u/=Math.pow(1+4*k[2]*u**4*h,.25);return damp13(u,k,h/2)}
function DRD(z,k,h){let a=[damp(z[0],k,h/2),z[1]],b=rot(a,h);return [damp(b[0],k,h/2),b[1]]}
function RDR(z,k,h){let a=rot(z,h/2),b=[damp(a[0],k,h),a[1]];return rot(b,h/2)}
function mid(z,k,h){
 let B=z[0]+h*z[1]/2,A=1+h*h/4,lo=Math.min(0,B/A),hi=Math.max(0,B/A),m=B/A,it=0;
 for(;it<50;it++){
  let r=A*m+h/2*F(m,k)-B;
  if(Math.abs(r)<=1e-14*(1+Math.abs(B)))break;
  if(r<0)lo=m;else hi=m;
  let d=A+h/2*(k[0]+3*k[1]*m*m+5*k[2]*m**4),n=m-r/d;
  m=n>lo&&n<hi?n:(lo+hi)/2;
 }
 if(it===50)throw Error("mid solve");
 return {z:[2*m-z[0],z[1]-h*m],it:it+1}
}
function linear(z,a,h){
 let b=a/2,d=b*b-1;
 if(d>1e-10){let w=Math.sqrt(d),slow=-1/(b+w),fast=-b-w,es=Math.exp(slow*h),ef=Math.exp(fast*h),den=slow-fast;
  let x=((es*(-a-fast)-ef*(-a-slow))*z[0]+(es-ef)*z[1])/den;
  let y=(-(es-ef)*z[0]+(-es*fast+ef*slow)*z[1])/den;
  return [x,y]
 }
 let w=Math.sqrt(Math.abs(d)),e=Math.exp(-b*h),c=d>0?Math.cosh(w*h):Math.cos(w*h),s=w===0?h:d>0?Math.sinh(w*h)/w:Math.sin(w*h)/w;
 return [e*(c*z[0]+s*(-b*z[0]+z[1])),e*(c*z[1]+s*(-z[0]+b*z[1]))]
}
function NLN(z,k,h){
 let q=[0,k[1],k[2]],a=[damp(z[0],q,h/2),z[1]],b=linear(a,k[0],h);
 return [damp(b[0],q,h/2),b[1]]
}
function sdirk(z,k,h){
 const gamma=1-1/Math.sqrt(2),g=h*gamma;
 function stage(base){let A=1+g*g,B=base[0]+g*base[1],lo=Math.min(0,B/A),hi=Math.max(0,B/A),x=B/A,it=0;
  for(;it<50;it++){let r=A*x+g*F(x,k)-B;if(Math.abs(r)<=1e-14*(1+Math.abs(B)))break;if(r<0)lo=x;else hi=x;let n=x-r/(A+g*(k[0]+3*k[1]*x*x+5*k[2]*x**4));x=n>lo&&n<hi?n:(lo+hi)/2}
  if(it===50)throw Error("stage");return {z:[x,base[1]-g*x],it:it+1}
 }
 let a=stage(z),b=stage([z[0]+h*(1-gamma)*(a.z[1]-F(a.z[0],k)),z[1]-h*(1-gamma)*a.z[0]]);
 return {z:b.z,it:a.it+b.it}
}
function rk4(z,k,h){let rhs=z=>[z[1]-F(z[0],k),-z[0]],add=(a,b,t)=>[a[0]+t*b[0],a[1]+t*b[1]],a=rhs(z),b=rhs(add(z,a,h/2)),c=rhs(add(z,b,h/2)),d=rhs(add(z,c,h));return z.map((v,i)=>v+h*(a[i]+2*b[i]+2*c[i]+d[i])/6)}
function ref(z,k,T,frames){
 let t=0,h=.001,Y=z.slice(),out=[];
 for(let i=1;i<=frames;i++){
  let end=T*i/frames;
  while(t<end-1e-14){h=Math.min(h,end-t);if(h<1e-12)throw Error("ref step");let a=rk4(Y,k,h),b=rk4(rk4(Y,k,h/2),k,h/2),e=Math.hypot(a[0]-b[0],a[1]-b[1])/(1e-11*(1+Math.hypot(...b)));
   if(e<=1){Y=b;t+=h}
   h*=Number.isFinite(e)?Math.max(.1,Math.min(2,.9*Math.max(e,1e-10)**(-.2))):.1
  }
  out.push(Y.slice())
 }
 return out
}
function rng(seed){let x=seed|0;return()=>{x^=x<<13;x^=x>>>17;x^=x<<5;return(x>>>0)/4294967296}}
function make(seed,fam){
 let r=rng(seed),k=fam==="light"?[.02+.3*r(),.03+.3*r(),.01+.1*r()]:fam==="nonlinear"?[.2+2*r(),2+10*r(),1+8*r()]:fam==="stiffLinear"?[100+800*r(),.02+.4*r(),.02+.4*r()]:[.2+2*r(),50+500*r(),30+300*r()];
 return {k,z:[.2+1.2*r(),(r()-.5)*2]}
}
function test(){
 let out=[];
 for(let fam of ["light","nonlinear","stiffLinear","stiffNonlinear"])for(let fps of [60,30,10]){
  let a={fam,fps,n:32,methods:{}};
  for(let m of ["mid","sdirk","DRD","RDR","NLN"])a.methods[m]={rmseSum:0,max:0,energyUp:0,iter:0};
  for(let seed=1;seed<=32;seed++){
   let {k,z}=make(seed*1193,fam),T=2,n=T*fps,target=ref(z,k,T,n);
   for(let name of Object.keys(a.methods)){
    let y=z.slice(),stat=a.methods[name],sum=0;
    for(let i=0;i<n;i++){
     let prev=energy(y);if(name==="mid"||name==="sdirk"){let b=(name==="mid"?mid:sdirk)(y,k,1/fps);y=b.z;stat.iter+=b.it}else y=(name==="DRD"?DRD:name==="RDR"?RDR:NLN)(y,k,1/fps);
     if(energy(y)>prev+1e-12)stat.energyUp++;
     let e=Math.hypot(y[0]-target[i][0],y[1]-target[i][1]);stat.max=Math.max(stat.max,e);sum+=e*e
    }
    stat.rmseSum+=sum/n;
   }
  }
  out.push(a)
 }
 return out
}
function timing(){
 let sets=Array.from({length:1000},(_,i)=>{let fam=["light","nonlinear","stiffLinear","stiffNonlinear","mixed"][i%5],p=make(7819+i*613,fam),r=rng(i*5929+5);if(fam==="mixed"){p.k=[10**(2*r()),10**(2*r()),10**(2*r())]}let h=1/60,a=Math.sqrt(2*energy(p.z)),n=h*(3*p.k[1]*a*a+5*p.k[2]*a**4);p.fn=p.k[0]*h>=1?NLN:n>=.1?DRD:RDR;return p});
 let times={hybrid:[],sdirk:[],sdirk4:[]},sum=0;
 for(let order of [["hybrid","sdirk","sdirk4"],["sdirk4","sdirk","hybrid"],["sdirk","hybrid","sdirk4"]])for(let name of order){
  let start=Date.now(),y=sets.map(x=>x.z.slice());
  for(let j=0;j<120;j++)for(let i=0;i<sets.length;i++){
   let p=sets[i];if(name==="hybrid")y[i]=p.fn(y[i],p.k,1/60);else for(let k=0;k<(name==="sdirk4"?4:1);k++)y[i]=sdirk(y[i],p.k,1/(name==="sdirk4"?240:60)).z
  }
  times[name].push(Date.now()-start);sum+=y.reduce((s,x)=>s+x[0]+x[1],0)
 }
 return {times,sum}
}
console.log(JSON.stringify(timing(),null,2));
