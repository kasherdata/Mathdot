// Independent periodic scalar fractional-LOD witness. No engine code.
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),mod=(x,n)=>(x%n+n)%n,PI=Math.PI;
function make(seed,kind,n){
 let s=seed;const rng=()=>((s=(Math.imul(s,1664525)+1013904223)>>>0)/4294967296);let a=Array.from({length:n*n},()=>rng()-.5),phase=Array.from({length:8},()=>rng()*2*PI);
 const get=(i,j)=>a[mod(j,n)*n+mod(i,n)];
 return Array.from({length:n*n},(_,i)=>{let x=i%n,y=i/n|0,u=x/n,v=y/n,z=0;
 if(kind==='smooth')z=.5+.23*Math.sin(2*PI*u+phase[0])+.12*Math.sin(2*PI*(u+v)+phase[1]);
 else if(kind==='stripe')z=.5+.4*Math.sin(2*PI*(n/8*u+2*v)+phase[0]);
 else if(kind==='checker')z=(x+y)%2?.95:.05;
 else if(kind==='edge')z=mod(x+Math.floor(y/4),n)<n/2?.13:.87;
 else if(kind==='impulse')z=.2;
 else if(kind==='noise')z=.5+.8*get(x,y);
 else if(kind==='cloud')z=.5+.31*Math.sin(2*PI*(2*u+v)+phase[0])+.12*Math.sin(2*PI*(5*u-3*v)+phase[1])+.05*get(x,y);
 else if(kind==='band')z=.5+.11*Math.sin(2*PI*(5*u+7*v)+phase[2])+.22*Math.sin(2*PI*(3*u-5*v)+phase[3])+.14*Math.sin(2*PI*(11*u+4*v)+phase[4]);
 else if(kind==='flat')z=.5;
 if(kind==='impulse')z=(x===Math.floor(n/3)&&y===Math.floor(n/4))?.99:.2;
 return Math.round(clamp(z,0,1)*255)/255;});
}
function pyramid(base,n){let A=[{a:base,n}];while(n>1){let m=n/2,b=[];for(let y=0;y<m;y++)for(let x=0;x<m;x++){let i=2*x+2*y*n,z=Math.round(base[i]*255)+Math.round(base[i+1]*255)+Math.round(base[i+n]*255)+Math.round(base[i+n+1]*255);b.push(((z+2)>>2)/255);}n=m;base=b;A.push({a:b,n});}return A;}
function sample(M,x,y,n0){let n=M.n,scale=n0/n,xx=x/scale-.5,yy=y/scale-.5,i=Math.floor(xx),j=Math.floor(yy),u=xx-i,v=yy-j;const g=(a,b)=>M.a[mod(b,n)*n+mod(a,n)];return (1-v)*((1-u)*g(i,j)+u*g(i+1,j))+v*((1-u)*g(i,j+1)+u*g(i+1,j+1));}
function bw(x,w,n){
 let a=x-w/2,b=x+w/2,t=a,vec=Array(n).fill(0);
 while(t<b-1e-13){let i=Math.floor(t-.5+1e-14),e=Math.min(b,i+1.5),u=t-(i+.5),v=e-(i+.5),d=(e-t)/w;if(e<=t)throw Error('partition');
  vec[mod(i,n)]+=d*(1-(u+v)/2);vec[mod(i+1,n)]+=d*(u+v)/2;t=e;}
 return vec.flatMap((v,i)=>v?[{i,w:v}]:[]);
}
// 8-point Gaussian quadrature per piecewise linear hat interval, truncate 7 sigma.
const nodes=[-.9602898564975363,-.7966664774136267,-.525532409916329,-.1834346424956498,.1834346424956498,.525532409916329,.7966664774136267,.9602898564975363],gs=[.1012285362903763,.2223810344533745,.3137066458778873,.362683783378362,.362683783378362,.3137066458778873,.2223810344533745,.1012285362903763];
function gw(x,w,n){
 let sigma=w/Math.sqrt(12),a=x-7*sigma,b=x+7*sigma,t=a,vec=Array(n).fill(0),sum=0;
 while(t<b-1e-13){let i=Math.floor(t-.5+1e-14),e=Math.min(b,i+1.5),d=(e-t)/2,c=(e+t)/2;if(e<=t)throw Error('partition');
 for(let k=0;k<nodes.length;k++){let p=c+d*nodes[k],u=p-(i+.5),v=d*gs[k]*Math.exp(-.5*((p-x)/sigma)**2);vec[mod(i,n)]+=v*(1-u);vec[mod(i+1,n)]+=v*u;sum+=v;}t=e;}
 return vec.flatMap((v,i)=>v?[{i,w:v/sum}]:[]);
}
function target(base,x,y,w,n,kind){let wx=(kind==='gauss'?gw:bw)(x,w,n),wy=(kind==='gauss'?gw:bw)(y,w,n),z=0;for(const u of wx)for(const v of wy)z+=base[u.i+v.i*n]*u.w*v.w;return z;}
const alt={variance:f=>(4**f-1)/3,linear:f=>f};
function buildSamples(A,kind,k,count,seed){
 let n=A[0].n,s=seed;const r=()=>((s=(Math.imul(s,1664525)+1013904223)>>>0)/4294967296);
 let out=[];for(let i=0;i<count;i++){let x=r()*n,y=r()*n,f=(i%9)/8,w=2**(k+f);let lo=sample(A[k],x,y,n),hi=sample(A[k+1],x,y,n),T=target(A[0].a,x,y,w,n,kind);out.push({f,lo,hi,T,x,y,w,k});}return out;
}
function fit(rows,power){
 let n=0,d=0;for(const {f,lo,hi,T} of rows){let w=(f*(1-f))**power,x=w*(hi-lo);n+=x*(T-lo-f*(hi-lo));d+=x*x;}
 // derivative max f(1-f)=1; squared max derivative=sqrt(3)/9≈.19245.
 return clamp(d?n/d:0,power===1?-1:-3*Math.sqrt(3),power===1?1:3*Math.sqrt(3));
}
function fitLUT(rows){
 let n=Array(9).fill(0),d=Array(9).fill(0);for(const {f,lo,hi,T} of rows){let i=Math.round(f*8),x=hi-lo;n[i]+=x*(T-lo);d[i]+=x*x;}
 let vals=n.map((x,i)=>i===0?0:i===8?1:d[i]?clamp(x/d[i],0,1):i/8);
 // exact weighted isotonic regression for interior fractions; endpoints remain 0/1.
 let blocks=[];for(let i=1;i<=7;i++){blocks.push({a:i,b:i,w:d[i]||1e-20,v:vals[i]});while(blocks.length>1&&blocks.at(-2).v>blocks.at(-1).v){let b=blocks.pop(),a=blocks.pop(),w=a.w+b.w;blocks.push({a:a.a,b:b.b,w,v:(a.v*a.w+b.v*b.w)/w});}}
 blocks.forEach(b=>{for(let i=b.a;i<=b.b;i++)vals[i]=b.v;});return vals;
}
const interp=(L,f)=>{let x=clamp(f,0,1)*8,i=Math.min(7,Math.floor(x)),t=x-i;return L[i]*(1-t)+L[i+1]*t;};
function sampleLod(A,x,y,L){L=clamp(L,0,A.length-1);let k=Math.min(A.length-2,Math.floor(L)),f=L-k,n=A[0].n;return sample(A[k],x,y,n)*(1-f)+sample(A[k+1],x,y,n)*f;}
function taps16(A,x,y,w,kind,mip=false){let n=A[0].n,z=0;const p=kind==='gauss'?[-1.650680123885785,-.524647623275290,.524647623275290,1.650680123885785].map(v=>v*w/Math.sqrt(6)):[-.375,-.125,.125,.375].map(v=>v*w);const ww=kind==='gauss'?[.081312835447245,.804914090005513,.804914090005513,.081312835447245].map(v=>v/Math.sqrt(PI)):[.25,.25,.25,.25];for(let i=0;i<4;i++)for(let j=0;j<4;j++)z+=ww[i]*ww[j]*(mip?sampleLod(A,x+p[i],y+p[j],Math.max(0,Math.log2(w/4))):sample(A[0],x+p[i],y+p[j],n));return z;}
function fitBias(A,kind,seed){let rows=Array.from({length:3},(_,k)=>buildSamples(A,kind,k,288,seed+k*103)).flat();let best={b:0,e:Infinity};for(let i=-24;i<=24;i++){let b=i/24,e=0;for(const p of rows)e+=(sampleLod(A,p.x,p.y,p.k+p.f+b)-p.T)**2;if(e<best.e)best={b,e};}return best.b;}
function fitBiased(A,rows,bias,power){const cap=power===1?1:3*Math.sqrt(3);let best={b:0,e:Infinity};for(let i=-24;i<=24;i++){let beta=cap*i/24,e=0;for(const P of rows){let f=P.f,z=sampleLod(A,P.x,P.y,P.k+bias+f+beta*(f*(1-f))**power);e+=(z-P.T)**2;}if(e<best.e)best={b:beta,e};}return best.b;}
function model(A,kind,k,seed,bias){let train=buildSamples(A,kind,k,288,seed),test=buildSamples(A,kind,k,513,seed+5039);
 const beta=fit(train,1),smooth=fit(train,2),L=fitLUT(train),bq=fitBiased(A,train,bias,1),bs=fitBiased(A,train,bias,2);
 let M={beta,smooth,L,bq,bs,rows:test.length,metrics:{}};
 const maps={...alt,quad:f=>f+beta*f*(1-f),smooth:f=>f+smooth*(f*(1-f))**2,lut:f=>interp(L,f),bias:null,biasQuad:f=>f+bq*f*(1-f),biasSmooth:f=>f+bs*(f*(1-f))**2,biasVariance:alt.variance,taps16:null,taps16mip:null};
 const pred=(name,alpha,P)=>name==='bias'?sampleLod(A,P.x,P.y,k+P.f+bias):name.startsWith('bias')?sampleLod(A,P.x,P.y,k+alpha(P.f)+bias):name.startsWith('taps16')?taps16(A,P.x,P.y,P.w,kind,name==='taps16mip'):P.lo+alpha(P.f)*(P.hi-P.lo);
 for(const [name,alpha] of Object.entries(maps)){let s=0,ma=0,mean=0,better=0,worse=0;for(const P of test){const {f,lo,hi,T}=P;let e=pred(name,alpha,P)-T,b=lo+f*(hi-lo)-T;s+=e*e;ma=Math.max(ma,Math.abs(e));mean+=e;if(Math.abs(e)<Math.abs(b)-1e-12)better++;else if(Math.abs(e)>Math.abs(b)+1e-12)worse++;}M.metrics[name]={rmse:Math.sqrt(s/test.length),max:ma,bias:mean/test.length,better,worse};}
 // independent random fractional values not aligned to training f. Smooth paths across this integer-LOD interval.
 const n=A[0].n;
 for(const [name,alpha] of Object.entries(maps)){let s=0,ma=0,sMotion=0,maxMotion=0,prev=null,prevT=null;for(let i=0;i<192;i++){let f=i/191,x=mod(seed*.13+3.7*i/191,n),y=mod(seed*.07+7.2*i/191,n),w=2**(k+f),lo=sample(A[k],x,y,n),hi=sample(A[k+1],x,y,n),T=target(A[0].a,x,y,w,n,kind),z=pred(name,alpha,{x,y,w,f,lo,hi}),e=z-T;
  s+=e*e;ma=Math.max(ma,Math.abs(e));if(prev!==null){let dm=(z-prev)-(T-prevT);sMotion+=dm*dm;maxMotion=Math.max(maxMotion,Math.abs(dm));}prev=z;prevT=T;
 }Object.assign(M.metrics[name],{pathRmse:Math.sqrt(s/192),pathMax:ma,motionRmse:Math.sqrt(sMotion/191),motionMax:maxMotion});}
 return M;
}
function run(seed,n,kind,targetKind){const A=pyramid(make(seed,kind,n),n),out=[],bias=fitBias(A,targetKind,seed+20000);for(let k=0;k<3;k++)out.push(model(A,targetKind,k,seed+100*k,bias));const cross={};for(const name of ['linear','variance','quad','smooth','lut','bias','biasQuad','biasSmooth','biasVariance','taps16mip']){let es=0,ems=0,max=0,maxMotion=0,prev=null,prevT=null;for(let j=0;j<384;j++){let L=2.999*j/383,k=Math.floor(L),f=L-k,x=mod(seed*.219+9.4*j/383,n),y=mod(seed*.427+12.7*j/383,n),w=2**L,T=target(A[0].a,x,y,w,n,targetKind),p=out[k],a=name==='variance'?alt.variance(f):name==='quad'?f+p.beta*f*(1-f):name==='smooth'?f+p.smooth*(f*(1-f))**2:name==='lut'?interp(p.L,f):name==='biasQuad'?f+p.bq*f*(1-f):name==='biasSmooth'?f+p.bs*(f*(1-f))**2:name==='biasVariance'?alt.variance(f):f,z=name==='taps16mip'?taps16(A,x,y,w,targetKind,true):sampleLod(A,x,y,k+a+(name.startsWith('bias')?bias:0)),e=z-T;es+=e*e;max=Math.max(max,Math.abs(e));if(prev!==null){let dm=(z-prev)-(T-prevT);ems+=dm*dm;maxMotion=Math.max(maxMotion,Math.abs(dm));}prev=z;prevT=T;}cross[name]={rmse:Math.sqrt(es/384),motion:Math.sqrt(ems/383),max,maxMotion};}return {seed,n,kind,targetKind,bias,out,cross};}
function spectral(){let a=[];for(const lam of [.001,.01,.05,.1,.3,1,3,10]){let sL=0,sV=0,maL=0,maV=0,maxBound=0,viol=0;for(let i=0;i<=100;i++){let f=i/100,s=4**f,p=Math.exp(-lam),q=Math.exp(-4*lam),v=Math.exp(-s*lam),b=p+f*(q-p),a0=p+alt.variance(f)*(q-p),e=Math.abs(a0-v),bound=(s-1)*(4-s)/2*lam*lam*Math.exp(-lam);if(e>bound+1e-12)viol++;maxBound=Math.max(maxBound,bound);sL+=(b-v)**2;sV+=(a0-v)**2;maL=Math.max(maL,Math.abs(b-v));maV=Math.max(maV,e);}a.push({lam,logRMSE:Math.sqrt(sL/101),varianceRMSE:Math.sqrt(sV/101),logMax:maL,varianceMax:maV,maxBound,viol});}return a;}
if(typeof module!=='undefined')module.exports={run,spectral,make,pyramid,target,sample,fit,fitLUT};
