// Joint material/normal moment compression: preserve linear filtering of raw joint moments.
// Synthetic F64 periodic trilinear fixture, no quantization or native renderer.
"use strict";
let seed=0x126f7e3a;
function rnd(){seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return (seed>>>0)/4294967296}
const N=32,D=8;
const zero=n=>Array(n).fill(0),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.sqrt(dot(a,a));
function unit(x,y,z){let l=Math.hypot(x,y,z);return [x/l,y/l,z/l]}
function phi(n){let [x,y,z]=n;return [x,y,z,x*x-z*z,y*y-z*z,x*y,x*z,y*z]}
function add(a,b,w){for(let j=0;j<a.length;j++)a[j]+=w*b[j]}
function sub(a,b){return a.map((x,i)=>x-b[i])}
function scale(a,s){return a.map(x=>x*s)}
function wrap(x,n){return ((x%n)+n)%n}
function make(name){let cells=[];for(let y=0;y<N;y++)for(let x=0;x<N;x++){let u=(x+.5)/N,v=(y+.5)/N,m,n,w=2*Math.PI;
 if(name==="stripe-coherent"){m=(x%8)<4?1:0;n=m?unit(.55+.028*Math.sin(w*u),.03*Math.cos(w*v),.8):unit(-.5,.15*Math.sin(w*v),.8)}
 else if(name==="smooth-edge"){m=x+y>27?1:0;n=m?unit(.6*Math.sin(w*u),.12*Math.cos(w*v),.8):unit(-.25,.2*Math.sin(w*v),1)}
 else if(name==="checker-broad"){m=((x+y)&1);n=unit(.83*Math.sin(w*u*3),.83*Math.cos(w*v*4),.24+.65*rnd())}
 else if(name==="constant-normal-class"){m=(x%8)<4?1:0;n=m?unit(.6,.1,.9):unit(-.5,.2,.8)}
 else {m=rnd()<.5?1:0;n=unit(2*rnd()-1,2*rnd()-1,.04+rnd())}
 cells.push({m,f:phi(n)})}return cells}
function makeLevels(cells){let p=0,mean=zero(D);for(let t of cells){p+=t.m;add(mean,t.f,t.m)}mean=scale(mean,1/p);let proto=cells.map(t=>({p:t.m,F:t.f.slice(),B:scale(sub(t.f,mean),t.m)}));
 let levels=[{n:N,cells:proto}];while(levels.at(-1).n>1){let old=levels.at(-1),n=old.n/2,entries=[];for(let y=0;y<n;y++)for(let x=0;x<n;x++){let z={p:0,F:zero(D),B:zero(D)};for(let j=0;j<2;j++)for(let i=0;i<2;i++){let t=old.cells[(2*y+j)*old.n+2*x+i];z.p+=t.p/4;add(z.F,t.F,.25);add(z.B,t.B,.25)}entries.push(z)}levels.push({n,cells:entries})}return {mean,levels}}
function basis(levels){let A=Array.from({length:D},()=>zero(D));for(let lev of levels)for(let t of lev.cells){for(let i=0;i<D;i++)for(let j=0;j<D;j++)A[i][j]+=t.B[i]*t.B[j]}
 let V=[];for(let k=0;k<D;k++){let x=Array.from({length:D},()=>rnd()-.5);
 for(let it=0;it<80;it++){let y=A.map(a=>dot(a,x));for(let b of V)add(y,b,-dot(y,b));let l=norm(y);if(l<1e-14){y=zero(D);y[k]=1;for(let b of V)add(y,b,-dot(y,b));l=norm(y);if(l<1e-14){for(let j=0;j<D&&l<1e-14;j++){y=zero(D);y[j]=1;for(let b of V)add(y,b,-dot(y,b));l=norm(y)}}}if(l<1e-14)break;x=scale(y,1/l)}
 for(let b of V)add(x,b,-dot(x,b));let l=norm(x);if(l<1e-12)break;V.push(scale(x,1/l))}
 return V}
function taps(L,u,v,lod){let lo=Math.floor(lod),hi=Math.min(lo+1,L.length-1),a=lod-lo,out=[];function put(k,w){let n=L[k].n,x=u*n-.5,y=v*n-.5,i=Math.floor(x),j=Math.floor(y),s=x-i,t=y-j;for(let dy=0;dy<2;dy++)for(let dx=0;dx<2;dx++){let wt=w*(dx?s:1-s)*(dy?t:1-t);if(wt)out.push({w:wt,c:L[k].cells[wrap(j+dy,n)*n+wrap(i+dx,n)]})}}put(lo,1-a);put(hi,a);return out}
function stats(){return {n:0,accepted:0,violations:0,actualMax:0,boundMax:0,maxAccepted:0,baselineRMS:0}}
let results={};
for(let name of ["stripe-coherent","smooth-edge","checker-broad","constant-normal-class","noise"]){
 let {mean,levels}=makeLevels(make(name)),V=basis(levels);
 let rs=Object.fromEntries([0,1,2,4,8].map(k=>[k,stats()])); 
 // precompute exact final-level per-texel residual norms, do not recursively average covariance
 for(let L of levels)for(let c of L.cells){c.coef=V.map(v=>dot(v,c.B));c.res={};
   for(let k of [0,1,2,4,8]){let p=zero(D);for(let j=0;j<Math.min(k,V.length);j++)add(p,V[j],c.coef[j]);c.res[k]=norm(sub(c.B,p))}}
 for(let i=0;i<4096;i++){let t=taps(levels,rnd(),rnd(),rnd()*(levels.length-1));let mass=0,total=zero(D),B=zero(D);for(let a of t){mass+=a.w*a.c.p;add(total,a.c.F,a.w);add(B,a.c.B,a.w)}
   let L=Array.from({length:D},()=>.3*(rnd()-.5)),albedoDiff=.1+.8*rnd(),lenL=norm(L),M1=scale(mean,mass);add(M1,B,1);
   // All constant/independent terms are identical; this isolates the cross term.
   let exact=albedoDiff*dot(L,M1),indep=albedoDiff*dot(L,scale(total,mass));
   for(let k of [0,1,2,4,8]){let stat=rs[k],A=zero(D),R=0;for(let a of t){for(let j=0;j<Math.min(k,V.length);j++)add(A,V[j],a.w*a.c.coef[j]);R+=a.w*a.c.res[k]}
     let M=scale(mean,mass);add(M,A,1);let e=Math.abs(albedoDiff*dot(L,M)-exact),bound=albedoDiff*lenL*R;stat.n++;stat.actualMax=Math.max(stat.actualMax,e);stat.boundMax=Math.max(stat.boundMax,bound);if(e>bound+1e-12)stat.violations++;if(bound<=.001){stat.accepted++;stat.maxAccepted=Math.max(stat.maxAccepted,e)}stat.baselineRMS+=(indep-exact)**2
   }
 }
 for(let s of Object.values(rs))s.baselineRMS=Math.sqrt(s.baselineRMS/s.n);results[name]=rs
}
console.log(JSON.stringify(results,null,2))

