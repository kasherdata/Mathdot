const W=24,H=24,N=32,DX=.38,DY=.11,B=.05,beta=.18,PI=Math.PI;
const items=[['tiny-square',.22,.22,80,0],['tiny-square-hi',.22,.22,320,.47],['thin-trail',5,.12,80,.61],['thin-trail-hi',5,.12,320,.61],['mid-trail',4,.35,40,1.18],['wide-trail',4,.9,40,.61]];
const clamp=(x,l=0,h=1)=>Math.max(l,Math.min(h,x));const T=x=>x/(1+x),inv=y=>y/(1-y);const sRGB=x=>x<=.0031308?12.92*x:1.055*x**(1/2.4)-.055;
const disp=x=>255*sRGB(clamp(T(Math.max(0,x))));
function halton(i,b){let s=0,p=1/b;for(;i>0;i=Math.floor(i/b),p/=b)s+=(i%b)*p;return s;}
function inside(x,y,cx,cy,a,b,l,w){let A=(x-cx)*a+(y-cy)*b,C=-(x-cx)*b+(y-cy)*a;return Math.abs(A)<=l/2&&Math.abs(C)<=w/2;}
function rect(cx,cy,l,w,a,b){return [[-l/2,-w/2],[l/2,-w/2],[l/2,w/2],[-l/2,w/2]].map(([x,y])=>[cx+a*x-b*y,cy+b*x+a*y])}
function clipPoly(p,axis,x,sign){const q=[];for(let i=0;i<p.length;i++){const a=p[i],b=p[(i+1)%p.length],fa=(a[axis]-x)*sign,fb=(b[axis]-x)*sign;if(fa>=0)q.push(a);if((fa>=0)!=(fb>=0)){let t=fa/(fa-fb);q.push([a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])])}}return q;}
function area(p){let z=0;for(let i=0;i<p.length;i++){let a=p[i],b=p[(i+1)%p.length];z+=a[0]*b[1]-a[1]*b[0]}return Math.abs(z)/2;}
function exactCoverage(poly,x,y){let p=clipPoly(poly,0,x,1);p=clipPoly(p,0,x+1,-1);p=clipPoly(p,1,y,1);p=clipPoly(p,1,y+1,-1);return clamp(area(p));}
function fetch(buf,x,y){return buf[Math.max(0,Math.min(H-1,y))*W+Math.max(0,Math.min(W-1,x))]}
function catKernel(t){t=Math.abs(t);return t<1?1.5*t**3-2.5*t*t+1:t<2?-.5*t**3+2.5*t*t-4*t+2:0}
function cat(buf,u,v){let x=Math.floor(u),y=Math.floor(v),s=0;for(let i=-1;i<=2;i++)for(let j=-1;j<=2;j++)s+=catKernel(u-x-i)*catKernel(v-y-j)*fetch(buf,x+i,y+j);return s;}
function taa(cur,hist){const out=new Float64Array(W*H);for(let y=0;y<H;y++)for(let x=0;x<W;x++){let i=y*W+x,avg=0,sq=0;for(let v=-1;v<=1;v++)for(let u=-1;u<=1;u++){let val=fetch(cur,x+u,y+v);avg+=val/9;sq+=val*val/9}const d=Math.sqrt(Math.max(0,sq-avg*avg));let h1=Math.max(1e-12,clamp(cat(hist,x-DX,y-DY),avg-d,avg+d)),a=T(h1),b=T(cur[i]),diff=1-Math.abs(b-a)/Math.max(a,b,1.001),f=diff*diff/16;out[i]=inv(a+(b-a)*f);}return out;}
const kernel=Array.from({length:13},(_,i)=>Math.exp(-.5*((i-6)/2)**2));let zz=kernel.reduce((a,b)=>a+b,0);for(let i=0;i<kernel.length;i++)kernel[i]/=zz;
function blur(a){let t=new Float64Array(a.length),u=new Float64Array(a.length);for(let y=0;y<H;y++)for(let x=0;x<W;x++)for(let j=-6;j<=6;j++)t[y*W+x]+=kernel[j+6]*fetch(a,x+j,y);for(let y=0;y<H;y++)for(let x=0;x<W;x++)for(let j=-6;j<=6;j++)u[y*W+x]+=kernel[j+6]*fetch(t,x,y+j);return u;}
function post(a){let b=blur(a);return a.map((x,i)=>disp((1-beta)*x+beta*b[i]));}
function threshold(a){let b=blur(a.map(x=>Math.max(0,x-1)));return a.map((x,i)=>disp(x+beta*b[i]));}
function splat(cx,cy,l,w,a,b,E){let data=new Float64Array(W*H).fill(B),k=Math.max(1,Math.ceil(l*4)),flux=l*w*(E-B)/k;for(let j=0;j<k;j++){const z=l*((j+.5)/k-.5),x=cx+a*z-.5,y=cy+b*z-.5,ix=Math.floor(x),iy=Math.floor(y);for(let u=0;u<2;u++)for(let v=0;v<2;v++){let wt=(u?x-ix:1-(x-ix))*(v?y-iy:1-(y-iy));if(ix+u>=0&&ix+u<W&&iy+v>=0&&iy+v<H)data[(iy+v)*W+ix+u]+=flux*wt;}}return data;}
const methods=['jitter_TAA','inferred_coverage_from_TAA','ordinary_16_coverage','ordinary_16_coverage_TAA','analytic_coverage_TAA','flux_tent_sprite','exact_input_thresholded_glow'];let rows=[],maxAreaError=0,maxTentError=0;
for(const [name,l,w,E,angle] of items){const a=Math.cos(angle),b=Math.sin(angle),stats=methods.map(()=>({full:0,halo:0,halon:0,sig:0,sign:0,energy2:0,energyMax:0,fluxRatio:0,gt8:0,n:0,motion:0,motionn:0}));let hist1,hist16,histEx;let prev=methods.map(()=>null);let lastExact=null;
 for(let f=0;f<N;f++){
  const cx=5.6+DX*f,cy=8.1+DY*f,poly=rect(cx,cy,l,w,a,b),jx=halton(f+1,2),jy=halton(f+1,3);const exact=new Float64Array(W*H),jitter=new Float64Array(W*H),s16=new Float64Array(W*H);let ar=0;
  for(let y=0;y<H;y++)for(let x=0;x<W;x++){
   const i=y*W+x,c=exactCoverage(poly,x,y);ar+=c;exact[i]=B+(E-B)*c;jitter[i]=inside(x+jx,y+jy,cx,cy,a,b,l,w)?E:B;let z=0;for(let v=0;v<4;v++)for(let u=0;u<4;u++)z+=inside(x+(u+.5)/4,y+(v+.5)/4,cx,cy,a,b,l,w)?1:0;s16[i]=B+(E-B)*z/16;
  }
  maxAreaError=Math.max(maxAreaError,Math.abs(ar-l*w));
  let tent=splat(cx,cy,l,w,a,b,E),flux=tent.reduce((s,x)=>s+x-B,0);maxTentError=Math.max(maxTentError,Math.abs(flux-l*w*(E-B)));
  hist1=f===0?jitter:taa(jitter,hist1);hist16=f===0?s16:taa(s16,hist16);histEx=f===0?exact:taa(exact,histEx);
  let inferred=hist1.map(x=>B+(E-B)*clamp((T(x)-T(B))/(T(E)-T(B))));
  const r=post(exact),rb=blur(exact),bu=[hist1,inferred,s16,hist16,histEx,tent,exact],pred=[...bu.slice(0,-1).map(post),threshold(exact)];
  for(let j=0;j<methods.length;j++){let s=stats[j],px=pred[j],fu=bu[j].reduce((s,x)=>s+x-B,0)/(l*w*(E-B));s.energy2+=(fu-1)**2;s.energyMax=Math.max(s.energyMax,Math.abs(fu-1));s.fluxRatio+=fu;
   for(let i=0;i<r.length;i++){let e=px[i]-r[i];s.full+=e*e;s.n++;if(rb[i]-B>.03&&exact[i]===B){s.halo+=e*e;s.halon++;}if(rb[i]-B>.03||exact[i]>B){s.sig+=e*e;s.sign++;s.gt8+=Math.abs(e)>8;}if(prev[j]&&lastExact){let ep=prev[j][i]-lastExact[i];s.motion+=(e-ep)**2;s.motionn++;}}
   prev[j]=px;
  }lastExact=r;
 }
 rows.push({name,l,w,E,expectedFlux:l*w*(E-B),methods:Object.fromEntries(methods.map((m,j)=>{let s=stats[j];return[m,{fullCodeRMS:Math.sqrt(s.full/s.n),signalCodeRMS:Math.sqrt(s.sig/s.sign),haloCodeRMS:Math.sqrt(s.halo/s.halon),signalGt8:s.gt8/s.sign,fluxRelativeRMS:Math.sqrt(s.energy2/N),fluxRatio:s.fluxRatio/N,fluxMaxRelative:s.energyMax,temporalCodeRMS:Math.sqrt(s.motion/s.motionn)}]}))});
}
console.log(JSON.stringify({rows,maxAreaError,maxTentError},null,2));
