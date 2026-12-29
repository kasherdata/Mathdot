
function run(SEED){
 const mul=(a,b)=>[a[0]*b[0]+a[1]*b[2],a[0]*b[1]+a[1]*b[3],a[2]*b[0]+a[3]*b[2],a[2]*b[1]+a[3]*b[3]];
 const bin=(a,n)=>{let p=[1,0,0,1];while(n){if(n&1)p=mul(p,a);n>>=1;if(n)a=mul(a,a)}return p};
 const scalarBin=(m,n)=>{let [a,b,c,d]=m,x=1,y=0,z=0,w=1;while(n){if(n&1){let t=x*a+y*c,u=x*b+y*d,v=z*a+w*c,l=z*b+w*d;x=t;y=u;z=v;w=l}n>>=1;if(n){let t=a*a+b*c,u=b*(a+d),v=c*(a+d),l=d*d+b*c;a=t;b=u;c=v;d=l}}return [x,y,z,w]};
 const isValid=(m,n)=>Number.isInteger(n)&&n>=0&&n<=512&&m.every(Number.isFinite);
 // Restrict infinity norm of update <=1; sufficient for bounded discrete steps.
 const norm=m=>Math.max(Math.abs(m[0])+Math.abs(m[1]),Math.abs(m[2])+Math.abs(m[3]));
 const guard=(m,n)=>isValid(m,n)&&norm(m)<=1;
 // Exact normalized centered Cayley-Hamilton reduction, no eigenvalue division.

 function red(m,n){
  let s=m[0]/2+m[3]/2,c=(m[0]-m[3])/2,b=m[1],d=m[2],q=c*c+b*d;
  let x=1,y=0,u=s,v=1;
  while(n){if(n&1){let a=x*u+q*y*v,t=x*v+y*u;x=a;y=t}n>>=1;if(n){let a=u*u+q*v*v;v=2*u*v;u=a}}
  return [x+y*c,y*b,y*d,x-y*c]
 }
 const exact=(m,n)=>{let a=m.map(v=>BigInt(v*1024)),p=[1n,0n,0n,1n],k=n;while(k){if(k&1)p=mul(p,a);k>>=1;if(k)a=mul(a,a)}let bits=10*n;return p.map(z=>{let s=z<0n?-1:1;z=z<0n?-z:z;if(z===0n)return 0;let l=z.toString(2).length,sh=Math.max(0,l-54);return s*Number(z>>BigInt(sh))*2**(sh-bits)})};
 // Closed form using real eigenvalues or conjugate pair; repeated Jordan limit.
 function closed(m,n){
  let s=(m[0]+m[3])/2,c=(m[0]-m[3])/2,b=m[1],d=m[2],q=c*c+b*d,x,y;
  if(!n)return [1,0,0,1];
  if(q===0){x=s**n;y=n*s**(n-1)}
  else if(q>0){let r=Math.sqrt(q),p=(s+r)**n,t=(s-r)**n;x=(p+t)/2;y=(p-t)/(2*r)}
  else {let r=Math.sqrt(-q),rho=Math.hypot(s,r),th=Math.atan2(r,s);x=rho**n*Math.cos(n*th);y=rho**n*Math.sin(n*th)/r}
  return [x+y*c,y*b,y*d,x-y*c]
 }
 let rnd=(state=>()=>((state=Math.imul(state,1664525)+1013904223|0)>>>0)/4294967296)(SEED);
 let rand=(a,b)=>Math.floor(a+rnd()*(b-a+1)),rows=[];
 for(let fam of ["generic-contract","symmetric","elliptic","jordan","near-repeated","nonnormal","unstable","nilpotent"]){
  for(let j=0;j<600;j++){
   let ix=()=>rand(-1024,1024),m;
   if(fam==="generic-contract"){let a=ix(),d=ix(),b=rand(-(1024-Math.abs(a)),1024-Math.abs(a)),c=rand(-(1024-Math.abs(d)),1024-Math.abs(d));m=[a,b,c,d]}
   if(fam==="symmetric"){let a=ix(),d=ix(),b=rand(-(1024-Math.max(Math.abs(a),Math.abs(d))),1024-Math.max(Math.abs(a),Math.abs(d)));m=[a,b,b,d]}
   if(fam==="elliptic"){let a=ix(),b=rand(-(1024-Math.abs(a)),1024-Math.abs(a));m=[a,b,-b,a]}
   if(fam==="jordan"){let a=ix(),b=rand(-(1024-Math.abs(a)),1024-Math.abs(a));m=[a,b,0,a]}
   if(fam==="near-repeated"){let a=rand(-1023,1023),b=rand(-(1023-Math.abs(a)),1023-Math.abs(a));m=[a,b,rand(-1,1),a+rand(-1,1)]}
   if(fam==="nonnormal")m=[rand(900,1023),rand(1024,4096),0,rand(900,1023)];
   if(fam==="unstable")m=[rand(1025,1400),rand(-200,200),rand(-200,200),rand(1025,1400)];
   if(fam==="nilpotent"){let a=rand(-512,512);m=[a,a,-a,-a]}
   m=m.map(v=>v/1024);let n=[0,1,2,3,7,31,64,127,255,512][j%10];rows.push({fam,m,n})
  }
 }
 let err=(a,b)=>Math.max(...a.map((v,i)=>Math.abs(v-b[i])))/Math.max(1,...b.map(Math.abs));
 let summary={},global={timings:{},cases:rows.length};
 for(let {fam,m,n} of rows){let s=summary[fam]??={count:0,eligible:0,binary:0,red:0,closed:0,acceptedMax:0,worse:0};s.count++;let ref=exact(m,n),a=scalarBin(m,n),b=red(m,n),c=closed(m,n);let e=err(b,ref),e0=err(a,ref),e1=err(c,ref);s.binary=Math.max(s.binary,e0);s.red=Math.max(s.red,e);s.closed=Math.max(s.closed,e1);if(guard(m,n)){s.eligible++;s.acceptedMax=Math.max(s.acceptedMax,e);if(e>e0+1e-12)s.worse++}}
 let valid=rows.filter(r=>guard(r.m,r.n));let sink=0;
 for(let [name,f] of [["scalarBinary",scalarBin],["closed",closed],["reduction",red],["guarded",(m,n)=>guard(m,n)?red(m,n):scalarBin(m,n)]]){for(let i=0;i<2;i++)for(let r of valid)sink+=f(r.m,r.n)[0];let ts=[];for(let t=0;t<5;t++){let st=Date.now();for(let k=0;k<32;k++)for(let r of valid)sink+=f(r.m,r.n)[0];ts.push(Date.now()-st)}global.timings[name]=ts}
 return {summary,global,sink}
}
console.log(JSON.stringify([run(83741),run(198271)],null,2))