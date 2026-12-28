const pi=Math.PI,eps=1e-6,refeps=1e-12;
const B=v=>1+1/Math.sqrt(2*pi*v);
const g=(x,v)=>Math.exp(-x*x/(2*v))/Math.sqrt(2*pi*v);
const w=x=>x-Math.floor(x+.5);
const ts=(N,v)=>2*g(N+.5,v)/(-Math.expm1(-(N+1)/v));
const tf=(N,v)=>2*Math.exp(-2*pi*pi*v*(N+1)**2)/(-Math.expm1(-2*pi*pi*v*(2*N+3)));
function ns(v,tau,fn){for(let n=0;n<10000;n++)if(fn(n,v)<=tau)return n;throw Error('tail cap');}
function sp(z,v,N){z=w(z);let s=0;for(let i=-N;i<=N;i++)s+=g(z+i,v);return s;}
function fo(z,v,M){z=w(z);let s=1;for(let i=1;i<=M;i++)s+=2*Math.exp(-2*pi*pi*v*i*i)*Math.cos(2*pi*i*z);return s;}
function route(a,b,c,swap,dualInner){if(swap)[a,b]=[b,a];let s=b-c*c/a;let N=ns(a,eps/(2*B(s)),ts),M=ns(s,eps/(2*B(a)),dualInner?tf:ts);
return {a,s,c,swap,dualInner,N,M,cost:(2*N+1)*(1+(dualInner?2*M:2*M+1)),name:(dualInner?'mixed':'spatial')+(swap?'YX':'XY')};}
function ev(r,x,y){if(r.swap)[x,y]=[y,x];x=w(x);y=w(y);let h=0;for(let i=-r.N;i<=r.N;i++){let t=x+i;h+=g(t,r.a)*(r.dualInner?fo(y-r.c/r.a*t,r.s,r.M):sp(y-r.c/r.a*t,r.s,r.M));}return h;}
function cov(u,v,ang){const p=Math.cos(ang),q=Math.sin(ang);return [u*u*p*p+v*v*q*q,u*u*q*q+v*v*p*p,(u*u-v*v)*p*q];}
function oracle(a,b,c,largest,x,y){let det=a*b-c*c,N=ns(largest,refeps*Math.sqrt(det)/(2*largest*B(largest)),ts);x=w(x);y=w(y);let h=0;for(let i=-N;i<=N;i++)for(let j=-N;j<=N;j++){let X=x+i,Y=y+j;h+=Math.exp(-(b*X*X-2*c*X*Y+a*Y*Y)/(2*det))/(2*pi*Math.sqrt(det));}return h;}
function fullDual(a,b,c,smallest,x,y,M){x=w(x);y=w(y);let h=0;for(let i=-M;i<=M;i++)for(let j=-M;j<=M;j++)h+=Math.exp(-2*pi*pi*(a*i*i+2*c*i*j+b*j*j))*Math.cos(2*pi*(i*x+j*y));return h;}
let st=123456789;function rng(){st=(Math.imul(st,1664525)+1013904223)>>>0;return st/2**32;}
const families=[['isotropic narrow',.025,.025,0],['isotropic wide',.9,.9,0],['axial narrow-wide',.035,1.2,0],['axial moderate-wide',.15,.9,0],['8deg narrow-wide',.035,1.2,8],['45deg narrow-wide',.035,1.2,45],['45deg moderate-wide',.15,.9,45],['30deg moderate',.25,.4,30],['axial extremely wide',.4,2,0]];
let rows=[],checks=0,dualchecks=0,worstError=0;
for(const [name,u,v,ang] of families){
 let [a,b,c]=cov(u,v,ang*pi/180), rr=[route(a,b,c,false,false),route(a,b,c,true,false),route(a,b,c,false,true),route(a,b,c,true,true)].sort((a,b)=>a.cost-b.cost);
 let r0=rr.filter(r=>!r.dualInner)[0],r1=rr[0];
 let fM=ns(u*u,eps/(2*B(u*u)),tf),fcost=2*(2*fM+1)**2,select=fcost<r1.cost?'dual':r1.name;
 let maxErr=0,maxDual=0,maxAny=0;
 for(let k=0;k<128;k++){
 let x=k===0?0:rng()-.5,y=k===0?0:rng()-.5;
 let ref=oracle(a,b,c,v*v,x,y),z=ev(r1,x,y);
 for(let r of rr){const e=Math.abs(ev(r,x,y)-ref);maxAny=Math.max(maxAny,e);checks++;if(e>eps+1e-10)throw Error('route mismatch '+name+' '+r.name+' '+e);}
 maxErr=Math.max(maxErr,Math.abs(z-ref));
 if(fcost<50000){let zz=fullDual(a,b,c,u*u,x,y,fM),de=Math.abs(zz-ref);dualchecks++;maxDual=Math.max(maxDual,de);if(de>eps+1e-10)throw Error('dual mismatch '+de);}
 }
 worstError=Math.max(worstError,maxAny,maxDual);
 rows.push({name,bestConditional:r1.name,directCost:r0.cost,mixedCost:r1.cost,dualCost:fcost,select,chosenCost:Math.min(fcost,r1.cost),costReduction:1-Math.min(fcost,r1.cost)/r0.cost,maxErr,maxAny,maxDual,dualChecked:fcost<50000});
}
const counter1={narrowTrue:oracle(.025**2,.025**2,0,.025**2,0,0),narrowFixedFourier4:fullDual(.025**2,.025**2,0,.025**2,0,0,4),narrowFixedFourier4AtQuarter:fullDual(.025**2,.025**2,0,.025**2,.25,.25,4),narrowTrueAtQuarter:oracle(.025**2,.025**2,0,.025**2,.25,.25)};
const counter2={wideTrue:oracle(.9**2,.9**2,0,.9**2,.5,.5),wideFixedSpatial1:sp(.5,.9**2,1)**2};
const output={eps,refeps,checks,dualchecks,worstError,rows,counter1,counter2};
console.log(JSON.stringify(output,null,2));
