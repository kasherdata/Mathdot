// Exact V8-tested function body with a Node file-input wrapper.
// node this-file.mjs [dfg-rne-128x129.rg16f] > rerun.json
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
const path=process.argv[2]||new URL("../native-dfg-compact/dfg-rne-128x129.rg16f",import.meta.url);
const rawBytes=readFileSync(path), sha=b=>createHash("sha256").update(b).digest("hex");
if(rawBytes.length!==66048||sha(rawBytes)!=="6bfa6b24e8df2ec66c57effcd3550f4754bcdd6be0a470f09a52192b61067769"||sha(rawBytes.subarray(0,65536))!=="2a4295d0a511e9bf5f734d9c1d7d56a07def1b7493e9406e1712e5b0a7e5a9a1")throw Error("incorrect validated synthetic DFG");
function experiment(raw){

const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),mix=(a,b,t)=>a*(1-t)+b*t,
dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),unit=a=>{let l=Math.hypot(...a);return a.map(x=>x/l);},
add=(a,b)=>a.map((x,i)=>x+b[i]),scale=(a,s)=>a.map(x=>x*s),v3=x=>[x,x,x];
const half=x=>x<1024?x*2**-24:(1+(x%1024)/1024)*2**((x>>10)-15);
const T=[];for(let i=0;i<65536;i+=4)T.push([half(raw[i]+256*raw[i+1]),half(raw[i+2]+256*raw[i+3])]);
function sample(v,r){let x=clamp(128*v-.5,0,127),y=clamp(128*(1-r)-.5,0,127),i=Math.floor(x),j=Math.floor(y),u=x-i,t=y-j;let a=T[j*128+i],b=T[j*128+Math.min(i+1,127)],c=T[Math.min(j+1,127)*128+i],d=T[Math.min(j+1,127)*128+Math.min(i+1,127)];return [0,1].map(k=>mix(mix(a[k],b[k],u),mix(c[k],d[k],u),t));}
function params(t){let {a,m,s}=t,f=a.map(c=>mix(.16*s*s,c,m)),fd=clamp(16.5*(f[0]+f[1]+f[2]),m,1),fe=clamp(50*f[1],m,1);return {f,fd,fe,d:scale(a,1-m)};}
function kernel(n,l,v,r){let h=unit(add(l,v)),nl=Math.max(0,dot(n,l)),nv=Math.max(.0001,dot(n,v)),nh=clamp(dot(n,h)),lh=clamp(dot(l,h)),a=r*r,z=1-nh*nh+a*a*nh*nh,D=a*a/(Math.PI*z*z),G=.5/mix(2*nl*nv,nl+nv,a),t=(1-lh)**5,[A,B]=sample(nv,r),K=1/B-1;
return {q:nl*D*G,t,A,B,K,lam:nl/Math.PI};}
function shade(t,l,v){let {f,fd,fe,d}=params(t),{q,t:k,A,B,K,lam}=kernel(t.n,l,v,t.r);return {direct:f.map((x,i)=>q*(1+K*x)*(x*(1-k)+fd*k)+lam*d[i]),env:f.map((x,i)=>(1+K*x)*((B-A)*x+fe*A)+.25*d[i])};}
function moment(ts){let mean={a:[0,0,0],m:0,s:0,r:0,n:[0,0,0]},D=[0,0,0],M1=[0,0,0],M2=[0,0,0],fdMin=1,feMin=1,rmin=1,rmax=0,nmin=1;
for(let p of ts){let w=p.w,{f,fd,fe,d}=params(p);mean.a=add(mean.a,scale(p.a,w));mean.m+=w*p.m;mean.s+=w*p.s;mean.r+=w*p.r;mean.n=add(mean.n,scale(p.n,w));D=add(D,scale(d,w));M1=add(M1,scale(f,w));M2=add(M2,scale(f.map(x=>x*x),w));fdMin=Math.min(fdMin,fd);feMin=Math.min(feMin,fe);rmin=Math.min(rmin,p.r);rmax=Math.max(rmax,p.r);nmin=Math.min(nmin,dot(ts[0].n,p.n));}
mean.n=unit(mean.n);return {mean,D,M1,M2,ok:fdMin>=1&&feMin>=1&&rmax-rmin<1e-12&&nmin>1-1e-12};}
function hround(x){if(x===0)return 0;let step=Math.max(2**-24,2**(Math.floor(Math.log2(x))-10)),z=x/step,n=Math.floor(z),f=z-n;return (n+(f>.5||(f===.5&&n%2)?1:0))*step;}
function mshade(m,l,v,quant=false){let {D,M1,M2,mean}=m;if(quant){D=D.map(hround);M1=M1.map(hround);M2=M2.map(hround);}let {q,t,A,B,K,lam}=kernel(mean.n,l,v,mean.r);return {direct:M1.map((x,i)=>q*((1-t)*x+t+K*((1-t)*M2[i]+t*x))+lam*D[i]),env:M1.map((x,i)=>A+(B-A)*x+K*(A*x+(B-A)*M2[i])+.25*D[i])};}
function ref(ts,l,v){let y={direct:v3(0),env:v3(0)};for(let t of ts){let s=shade(t,l,v);for(let k of ['direct','env'])y[k]=add(y[k],scale(s[k],t.w));}return y;}
let state=0x180c7f41;function rnd(){state=(Math.imul(state,1664525)+1013904223)>>>0;return state/2**32;}
function range(a,b){return mix(a,b,rnd());}function dir(){let z=range(.08,1),p=range(0,2*Math.PI);return [Math.sqrt(1-z*z)*Math.cos(p),Math.sqrt(1-z*z)*Math.sin(p),z];}

let styles=['checker','stripe','speckle','border'],results={};
const N=32;const sRGB=x=>x<=.0031308?12.92*x:1.055*x**(1/2.4)-.055,linear=x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4;function pattern(g,x,y){if(g==='checker')return ((x+y)%2);if(g==='stripe')return ((x%7)<2);if(g==='border')return x<2||y<2||x>=N-2||y>=N-2;return rnd()<.17;}
function weightsFor(u,v,lod){let out=new Map();for(let [lev,lw] of [[Math.floor(lod),1-lod%1],[Math.min(5,Math.floor(lod)+1),lod%1]]){if(lw===0)continue;let block=2**lev,n=N/block,x=u*n-.5,y=v*n-.5,i=Math.floor(x),j=Math.floor(y),fx=x-i,fy=y-j;for(let [dx,dy,bw]of [[0,0,(1-fx)*(1-fy)],[1,0,fx*(1-fy)],[0,1,(1-fx)*fy],[1,1,fx*fy]]){let xx=(i+dx+n)%n,yy=(j+dy+n)%n;for(let by=0;by<block;by++)for(let bx=0;bx<block;bx++){let id=(yy*block+by)*N+xx*block+bx;out.set(id,(out.get(id)||0)+lw*bw/(block*block));}}}return out;}
function mipMask(bits,level){let b=2**level,n=N/b,out=[];for(let y=0;y<n;y++)for(let x=0;x<n;x++){let p=0;for(let j=0;j<b;j++)for(let i=0;i<b;i++)p+=bits[(y*b+j)*N+x*b+i];out.push(p/(b*b));}return out;}
function maskSample(mips,u,v,lod,quant){let result=0;for(let [lev,lw] of [[Math.floor(lod),1-lod%1],[Math.min(5,Math.floor(lod)+1),lod%1]]){if(lw===0)continue;let n=N/2**lev,x=u*n-.5,y=v*n-.5,i=Math.floor(x),j=Math.floor(y),fx=x-i,fy=y-j;for(let [dx,dy,bw]of [[0,0,(1-fx)*(1-fy)],[1,0,fx*(1-fy)],[0,1,(1-fx)*fy],[1,1,fx*fy]]){let xx=(i+dx+n)%n,yy=(j+dy+n)%n,p=mips[lev][yy*n+xx];result+=lw*bw*(quant==='u8'?Math.round(p*255)/255:quant==='half'?hround(p):quant==='srgb_bad'?linear(Math.round(p*255)/255):quant==='srgb_correct'?linear(Math.round(sRGB(p)*255)/255):p);}}return result;}

function commonBinary(a,b,p,L,V){let wa=1-p,wb=p,pa=params(a),pb=params(b),M1=pa.f.map((x,i)=>mix(x,pb.f[i],p)),M2=pa.f.map((x,i)=>mix(x*x,pb.f[i]*pb.f[i],p)),D=pa.d.map((x,i)=>mix(x,pb.d[i],p)),F90d=mix(pa.fd,pb.fd,p),F90e=mix(pa.fe,pb.fe,p),Cd=pa.f.map((x,i)=>mix(x*pa.fd,pb.f[i]*pb.fd,p)),Ce=pa.f.map((x,i)=>mix(x*pa.fe,pb.f[i]*pb.fe,p)),{q,t,A,B,K,lam}=kernel(a.n,L,V,a.r);
return {direct:M1.map((x,i)=>q*((1-t)*x+t*F90d+K*((1-t)*M2[i]+t*Cd[i]))+lam*D[i]),env:M1.map((x,i)=>A*F90e+(B-A)*x+K*(A*Ce[i]+(B-A)*M2[i])+.25*D[i])};}
function twoLobe(a,b,p,L,V){let q=shade(a,L,V),z=shade(b,L,V);return {direct:q.direct.map((x,i)=>mix(x,z.direct[i],p)),env:q.env.map((x,i)=>mix(x,z.env[i],p))};}
let output={};
for(let g of styles){let bits=Array.from({length:N*N},(_,i)=>+!!pattern(g,i%N,Math.floor(i/N))),mips=Array.from({length:6},(_,i)=>mipMask(bits,i));for(let mode of ['equal_bright','equal_dark','mixed_rough']){let row={n:0,maxMaskMismatch:0,predMaskBadMax:0,direct:{},env:{}};
for(let j=0;j<256;j++){let u=rnd(),v=rnd(),lod=range(0,5),weights=weightsFor(u,v,lod),p=0,ws=0;for(let [k,w]of weights){p+=bits[k]*w;ws+=w;}let L=dir(),V=dir(),r=range(.06,.9),a={a:[.08,.2,.11],m:0,s:.5,r,n:[0,0,1]},b={a:[.92,.63,.18],m:1,s:.5,r,n:[0,0,1]};if(mode==='equal_dark'){a={...a,a:[.003,.006,.002],m:0,s:.15};b={...b,a:[.01,.005,.02],m:.1,s:.2};}if(mode==='mixed_rough'){a.r=range(.06,.25);b.r=range(.6,.95);}
let pa=params(a),pb=params(b),a0=shade(a,L,V),b0=shade(b,L,V),p0=maskSample(mips,u,v,lod,"none"),p8=maskSample(mips,u,v,lod,"u8"),p16=maskSample(mips,u,v,lod,"half"),pbads=maskSample(mips,u,v,lod,"srgb_bad"),ps=maskSample(mips,u,v,lod,"srgb_correct"),
mean=moment([{...a,w:1-p0},{...b,w:p0}]).mean,base=shade(mean,L,V),wrongA=shade({...mean,a:a.a.map((x,i)=>linear(mix(sRGB(x),sRGB(b.a[i]),p0)))},L,V),pred=(z)=>mode==='mixed_rough'?twoLobe(a,b,z,L,V):commonBinary(a,b,z,L,V),full=pred(p0),q8=pred(p8),qh=pred(p16),qbad=pred(pbads),qs=pred(ps),wrongSingle=commonBinary({...a,r:mean.r},{...b,r:mean.r},p0,L,V);
row.n++;row.maxMaskMismatch=Math.max(row.maxMaskMismatch,Math.abs(p-p0),Math.abs(1-ws));row.predMaskBadMax=Math.max(row.predMaskBadMax,Math.abs(p-pbads));row.minF90=Math.min(row.minF90??1,pa.fd,pa.fe,pb.fd,pb.fe);
for(let k of ['direct','env']){let truth=a0[k].map((x,i)=>mix(x,b0[k][i],p)),e=x=>Math.max(...x[k].map((z,i)=>Math.abs(z-truth[i])))/(1+Math.max(...truth)),z=row[k],errs=[e(base),e(full),e(q8),e(qh),e(qbad),e(qs),e(wrongA),e(wrongSingle)];for(let [i,name]of ['base','exact','u8','half','srgbBad','srgbProper','wrongAlbedoMip','singleRough'].entries()){z[name+'Mean']=(z[name+'Mean']||0)+errs[i];z[name+'Max']=Math.max(z[name+'Max']||0,errs[i]);}z.u8Worse001=(z.u8Worse001||0)+(errs[2]>errs[0]+.001);z.halfWorse001=(z.halfWorse001||0)+(errs[3]>errs[0]+.001);z.singleWorse001=(z.singleWorse001||0)+(errs[7]>errs[0]+.001);}
}for(let k of ['direct','env'])for(let x of Object.keys(row[k]))if(x.endsWith('Mean'))row[k][x]/=row.n;output[g+'_'+mode]=row;}}
return output;
}
console.log(JSON.stringify(experiment(Array.from(rawBytes)),null,2));
