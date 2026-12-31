function experiment(){
 let seed=0xbeef2291;const r=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
 const pi=Math.PI,tau=2*pi,eps=1e-5;
 const sinc=x=>Math.abs(x)<1e-5?1-x*x/6:Math.sin(x)/x;
 const R=(a,b,p)=>{let q=a*b,c=Math.cos(p);return (a*a+b*b+2*q*c)/(1+q*q+2*q*c)};
 // Integral of the reciprocal Airy denominator. F(x+2pi)=F(x)+2pi/(1-q^2).
 const anti=(q,x)=>{let k=Math.floor((x+pi)/tau), y=x-k*tau;
 return (k*tau+2*Math.atan2((1-q)*Math.sin(y/2),(1+q)*Math.cos(y/2)))/(1-q*q)};
 const closed=(a,b,p,w)=>w===0?R(a,b,p):1-(1-a*a)*(1-b*b)*(anti(a*b,p+w)-anti(a*b,p-w))/(2*w);
 const ref=(a,b,p,w,N)=>{let z=0;for(let j=0;j<=N;j++)z+=(j===0||j===N?1:j%2?4:2)*R(a,b,p-w+2*w*j/N);return z/(3*N)};
 const mid=(a,b,p,w,N)=>{let z=0;for(let j=0;j<N;j++)z+=R(a,b,p-w+2*w*(j+.5)/N);return z/N};
 let out={seed:"0xbeef2291",epsilon:eps,rows:{}};
 for(let family of ["normal-dielectric","high-contrast","high-contrast-tiny","tiny-spread","broad-spread"]){
 let s={n:300,accepted:0,refused:0,point:0,series:0,closed:0,series_terms:0,max_series_error:0,max_bound_violation:0,max_closed_error:0,max_hybrid_error:0,max_reference_drift:0,sum_center_sq:0,sum_mid16_sq:0,sum_hybrid_sq:0};
 for(let i=0;i<s.n;i++){
 // All refractive indices positive; large index contrast deliberately atypical.
 let n0=1,n1=family.startsWith("high-contrast")?20+80*r():1.2+1.8*r(),n2=family.startsWith("high-contrast")?1:1.1+2.9*r();
 let a=(n0-n1)/(n0+n1),b=(n1-n2)/(n1+n2),q=a*b,C=(1-a*a)*(1-b*b)/(1-q*q);
 let p=tau*(r()*20-10),w=family.endsWith("tiny")||family==="tiny-spread"?10**(-12+8*r()):family==="broad-spread"?pi*(2+12*r()):pi*3*r();
 let terms=0,rho=Math.abs(q);
 // Stronger tail uses |sinc(kw)| <= min(1,1/(kw)).
 function bound(k){return 2*C*rho**(k+1)/(1-rho)*Math.min(1,1/((k+1)*w));}
 while(terms<2&&bound(terms)>eps-1e-12)terms++;
 const pointBound=(1-a*a)*(1-b*b)*rho*w/(1-rho)**4; const point=pointBound<=eps-1e-12; const ok=!point&&bound(terms)<=eps-1e-12;
 let h=1-C;for(let k=1;k<=terms;k++)h-=2*C*(-q)**k*Math.cos(k*p)*sinc(k*w);
 let exact=ref(a,b,p,w,8192), cl=closed(a,b,p,w);s.max_reference_drift=Math.max(s.max_reference_drift,Math.abs(ref(a,b,p,w,4096)-exact));
 // Strong exact-real antiderivative baseline may lose precision for narrow spread.
 
 let val=point?R(a,b,p):ok?h:cl; s[point?"point":ok?"series":"closed"]++;
 s[ok||point?"accepted":"refused"]++; if(point)s.max_bound_violation=Math.max(s.max_bound_violation,Math.abs(val-exact)-pointBound);if(ok){s.series_terms+=terms;s.max_series_error=Math.max(s.max_series_error,Math.abs(h-exact));s.max_bound_violation=Math.max(s.max_bound_violation,Math.abs(h-exact)-bound(terms));}
 s.max_hybrid_error=Math.max(s.max_hybrid_error,Math.abs(val-exact)); s.max_closed_error=Math.max(s.max_closed_error,Math.abs(cl-exact));
 s.sum_center_sq+=(R(a,b,p)-exact)**2;s.sum_mid16_sq+=(mid(a,b,p,w,16)-exact)**2;s.sum_hybrid_sq+=(val-exact)**2;
 }
 for(let k of ["center","mid16","hybrid"])s[k+"_rmse"]=Math.sqrt(s["sum_"+k+"_sq"]/s.n);
 out.rows[family]=s;
 }
 return out;
}

console.log(JSON.stringify(experiment(),null,2));
