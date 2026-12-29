function run(){
const f=x=>Math.exp(-.11*x*x)/Math.cosh(x/2), integrate=(g,N=32768)=>{let h=24/N,s=g(-12)+g(12);for(let i=1;i<N;i++)s+=(i%2?4:2)*g(-12+i*h);return s*h/3};
let z=integrate(f),v=integrate(x=>x*x*f(x))/z,sig=Math.sqrt(v);
let h=(w,N=32768)=>integrate(x=>f(x)*Math.cos(w*x/sig),N)/z;
let rows=[],maxDiff=0,min=1;for(let i=0;i<=160;i++){let w=i*Math.PI/40,exact=Math.exp(-w*w/2),p=h(w),r=h(w,16384);maxDiff=Math.max(maxDiff,Math.abs(p-r));min=Math.min(min,p);if(i%10===0)rows.push({w,p,gaussian:exact,ratio:p/exact})}
function findScale(target){let lo=0,hi=8;for(let j=0;j<50;j++){let m=(lo+hi)/2;if(h(Math.PI*m)>target)lo=m;else hi=m}return (lo+hi)/2}
let targets=[.1,.03,.01,.003,.001],matched=targets.map(target=>{let sp=findScale(target),sg=Math.sqrt(-2*Math.log(target))/Math.PI;return {target,poitouVariance:sp*sp,gaussianVariance:sg*sg,pass:[.5,1,1.5,2,2.5].map(w=>({w,poitou:h(w*sp),gaussian:Math.exp(-.5*w*w*sg*sg)}))}});
let tails=[1,2,3,4,5,6].map(r=>{let n=32768,B=r*sig,dx=24/n;let mass=0;for(let i=0;i<n;i++){let x=-12+(i+.5)*dx;if(Math.abs(x)>B)mass+=f(x)*dx/z}return {r,poitouMassOutside:mass}})
let discrete=[];for(let width of [.5,1,2,4])for(let rad of [2,3,4]){let r=Math.ceil(width*rad),k=kind=>{let w=[];for(let i=-r;i<=r;i++)w.push(kind===0?Math.exp(-.5*(i/width)**2):f(i*sig/width));let s=w.reduce((a,b)=>a+b,0);return w.map(x=>x/s)},g=k(0),p=k(1),response=(w,o)=>w.reduce((s,x,i)=>s+x*Math.cos((i-r)*o),0),G=1,P=1;for(let j=0;j<=1024;j++){let o=j*Math.PI/1024;G=Math.min(G,response(g,o));P=Math.min(P,response(p,o))}discrete.push({width,rad,taps:2*r+1,gaussianMin:G,poitouMin:P,nyquistGaussian:response(g,Math.PI),nyquistPoitou:response(p,Math.PI)})}return {normalization:z,variance:v,grid:rows,min,maxDiff,matched,tails,discrete}
}
console.log(JSON.stringify(run(),null,2));