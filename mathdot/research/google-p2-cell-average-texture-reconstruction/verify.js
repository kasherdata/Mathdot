// Analytic 1D cell averages, not a native renderer or a texture asset benchmark.
const N=128,K=8,cs=[-1/24,3/640,-5/7168,35/294912,-63/2883584];
const clamp=x=>Math.min(1,Math.max(0,x)), display=x=>{x=clamp(x);return 255*(x<=.0031308?12.92*x:1.055*x**(1/2.4)-.055)};
const choose=(n,k)=>{let a=1;for(let j=1;j<=k;j++)a=a*(n-j+1)/j;return a};
const recon=(a,i,m)=>{let v=a[i+6];for(let r=1;r<=m;r++){let d=0;for(let j=0;j<=2*r;j++)d+=(-1)**j*choose(2*r,j)*a[i+6+j-r];v+=cs[r-1]*d}return v};
let out={};
for(const family of ['smooth','step','pulse']){
 let qs={};for(let m of ['raw','ordinary3','high5','high11','ordinary3clip','high5clip','high11clip'])qs[m]={ss:0,n:0,under:0,over:0,max:0,rawExt:0};
 for(let j=0;j<K;j++){
  let f=.015+.03*j,p=.109+.137*j,w=.15+.10*j,center=32.11+7.23*j;
  let g=x=>family==='smooth'?.5+.45*Math.cos(2*Math.PI*(f*x+p)):family==='step'?(x<center?.1:.9):(Math.abs(x-center)<w/2?.95:.08);
  let avg=x=>family==='smooth'?.5+.45*Math.sin(Math.PI*f)/(Math.PI*f)*Math.cos(2*Math.PI*(f*x+p)):family==='step'?.1+.8*clamp(x+.5-center):.08+.87*Math.max(0,Math.min(x+.5,center+w/2)-Math.max(x-.5,center-w/2));
  let a=Array.from({length:N+12},(_,i)=>avg(i-6));
  for(let i=0;i<N;i++){
   let z=g(i),b=a[i+6],r1=b+(2*b-a[i+5]-a[i+7])/24,r2=recon(a,i,2),r5=recon(a,i,5),lo=Math.min(a[i+5],b,a[i+7]),hi=Math.max(a[i+5],b,a[i+7]);
   if(Math.abs(r1-recon(a,i,1))>1e-13)throw Error('algebra');
   let clip=x=>Math.min(hi,Math.max(lo,x));
   let vals={raw:b,ordinary3:r1,high5:r2,high11:r5,ordinary3clip:clip(r1),high5clip:clip(r2),high11clip:clip(r5)};
   for(let [name,x] of Object.entries(vals)){let q=qs[name],e=Math.abs(display(x)-display(z));q.ss+=e*e;q.n++;q.under+=x<0;q.over+=x>1;q.max=Math.max(q.max,e);q.rawExt+=x<lo-1e-13||x>hi+1e-13;}
  }
 }
 out[family]=Object.fromEntries(Object.entries(qs).map(([k,q])=>[k,{rms:Math.sqrt(q.ss/q.n),max:q.max,outside01:q.under+q.over,outsideLocal:q.rawExt,n:q.n}]));
}
console.log(JSON.stringify(out,null,2));
