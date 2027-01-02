function cov(a,b,t){let c=Math.cos(t),s=Math.sin(t),x=a*a,y=b*b;return [c*c*x+s*s*y,c*s*(x-y),s*s*x+c*c*y]}
const det=A=>A[0]*A[2]-A[1]*A[1],mix=(A,B,k=.5)=>A.map((a,i)=>(1-k)*a+k*B[i]),scale=(A,k)=>A.map(a=>a*k),trinvprod=(A,B)=>(A[2]*B[0]+A[0]*B[2]-2*A[1]*B[1])/det(A);
function funsym(A,fn){let x=A[0],y=A[1],z=A[2],m=(x+z)/2,r=Math.hypot((x-z)/2,y),l=m+r,k=m-r;if(r<1e-14)return [fn(m),0,fn(m)];let u=fn(l),v=fn(k),mean=(u+v)/2,fac=(u-v)/(2*r);return [mean+fac*(x-m),fac*y,mean+fac*(z-m)]}
function geo(A,B){let k=Math.sqrt(det(B)/det(A)),d=Math.sqrt(trinvprod(A,B)+2*k);return A.map((a,i)=>(B[i]+k*a)/d)}
function proxy(A,x,y){return Math.exp(-.5*(A[2]*x*x-2*A[1]*x*y+A[0]*y*y)/det(A))}
function code(t){return 255*(t<=.0031308?12.92*t:1.055*t**(1/2.4)-.055)}
let out=[];
for(let group=0;group<3;group++){
 let stats={linear:{s:0,n:0,area:0,max:0},detfix:{s:0,n:0,area:0,max:0},geometric:{s:0,n:0,area:0,max:0},logEuclid:{s:0,n:0,area:0,max:0}};
 for(let i=0;i<256;i++){
  let p=2*Math.PI*(i+.5)/256,r=2*Math.PI*((i*37)%256+.5)/256;
  let a=.36+.12*Math.sin(p), b=.09+.025*Math.cos(r), t0=p;
  let a1=a,b1=b,t1=t0;
  if(group!==1){a1=a*Math.exp(.8*Math.cos(r));b1=b*Math.exp(.6*Math.sin(p+r))}
  if(group!==0)t1=t0+(Math.PI/12+5*Math.PI/12*(i+.5)/256)*Math.sign(Math.sin(r));
  let A=cov(a,b,t0), B=cov(a1,b1,t1), ref=cov(Math.sqrt(a*a1),Math.sqrt(b*b1),(t0+t1)/2), L=mix(A,B),D=scale(L,Math.sqrt(Math.sqrt(det(A)*det(B))/det(L)));
  let C={linear:L,detfix:D,geometric:geo(A,B),logEuclid:funsym(mix(funsym(A,Math.log),funsym(B,Math.log)),Math.exp)};
  for(let [k,M] of Object.entries(C)){
    let z=stats[k];z.area+=Math.abs(Math.sqrt(det(M)/det(ref))-1);
    for(let u=-10;u<=10;u++)for(let v=-10;v<=10;v++){
      let x=u*.08,y=v*.08,e=code(proxy(M,x,y))-code(proxy(ref,x,y));z.s+=e*e;z.n++;z.max=Math.max(z.max,Math.abs(e))
    }
  }
 }
 for(let z of Object.values(stats)){z.rms=Math.sqrt(z.s/z.n);z.area/=256;delete z.s}
 out.push(stats)
}
console.log(JSON.stringify(out,null,2));
