// Exact V8 experiment body, wrapped for Node.js file input/output.
// node fixture.mjs [old_rg16f] [aligned_128x129_rg16f] > result.json
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
const oldPath=process.argv[2]||new URL('../prebaked-native-dfg/clamp_old.bin',import.meta.url);
const freshPath=process.argv[3]||new URL('../native-dfg-compact/dfg-rne-128x129.rg16f',import.meta.url);
const oldBytes=readFileSync(oldPath), freshBytes=readFileSync(freshPath);
const sha=b=>createHash('sha256').update(b).digest('hex');
if(oldBytes.length!==65536||sha(oldBytes)!=='b81ab739bf49f8821f73bd174e1291860afd3fa20538435767d808d5db962188')throw Error('wrong historical safe native table');
if(freshBytes.length!==66048||sha(freshBytes)!=='6bfa6b24e8df2ec66c57effcd3550f4754bcdd6be0a470f09a52192b61067769'||sha(freshBytes.subarray(0,65536))!=='2a4295d0a511e9bf5f734d9c1d7d56a07def1b7493e9406e1712e5b0a7e5a9a1')throw Error('wrong aligned offline table');
function experiment(old,fresh,notify){
const PI=Math.PI;
function gl(n){let x=[],w=[];for(let i=1;i<=Math.ceil(n/2);i++){let z=Math.cos(PI*(i-.25)/(n+.5)),pp=0;for(let k=0;k<32;k++){let p0=1,p1=z;for(let j=2;j<=n;j++){let p2=((2*j-1)*z*p1-(j-1)*p0)/j;p0=p1;p1=p2;}pp=n*(z*p1-p0)/(z*z-1);let nz=z-p1/pp;if(Math.abs(nz-z)<2e-15){z=nz;break;}z=nz;}let ww=2/((1-z*z)*pp*pp);x.push(-z);w.push(ww);if(Math.abs(z)>1e-14){x.push(z);w.push(ww);}}return {x,w};}
const gsCache=new Map(),gs=n=>{if(!gsCache.has(n))gsCache.set(n,gl(n));return gsCache.get(n);};
function params(v,r){const a=r*r,k=a/2;return {v,r,a,a2:a*a,k,vx:Math.sqrt((1-v)*(1+v)),dv:v*(1-k)+k};}
function phiClip(p,hz,hs){let nl0=p.v*(hz*hz-hs*hs),nl1=2*p.vx*hs*hz;return nl1>0?Math.acos(Math.max(-1,Math.min(1,-nl0/nl1))):nl0>0?PI:0;}
function schlickGeom(p,hz,hs,cosphi){let hv=p.v*hz+p.vx*hs*cosphi,nl=2*hv*hz-p.v;if(!(hv>0&&nl>0))return [0,0];hv=Math.min(1,hv);nl=Math.min(1,nl);let w=nl*hv/(hz*p.dv*(nl*(1-p.k)+p.k)),fc=(1-hv)**5;return [w*fc,w];}
function reference(v,r,n=96){if(r===0)return [(1-v)**5,1];const p=params(v,r),{x,w}=gs(n),theta=Math.acos(v);const cdf=t=>{let q=Math.tan(t/2)**2;return q/(q+p.a2);};let ua=cdf(PI/2-theta),ub=cdf(PI/2+theta),cuts=[0,ua,ub];for(let k=1;k<=12;k++){let a=10**(-k);if(a<ub)cuts.push(a);if(1-a<ub)cuts.push(1-a);}cuts=[...new Set(cuts.filter(a=>a>=0&&a<=ub))].sort((a,b)=>a-b);let A=0,B=0;
for(let j=1;j<cuts.length;j++){let lo=cuts[j-1],hi=cuts[j],du=(hi-lo)/2;if(du<1e-16)continue;for(let i=0;i<n;i++){let u=(hi+lo)/2+du*x[i],d=(1-u)+p.a2*u,hz=Math.sqrt((1-u)/d),hs=Math.sqrt(p.a2*u/d),phi=phiClip(p,hz,hs);if(!(phi>0))continue;let fac=w[i]*du*phi/(2*PI);for(let k=0;k<n;k++){const [aa,bb]=schlickGeom(p,hz,hs,Math.cos(phi*(1+x[k])/2)),weight=fac*w[k];A+=weight*aa;B+=weight*bb;}}}return [A,B];}
const err=(a,b)=>Math.max(Math.abs(a[0]-b[0]),Math.abs(a[1]-b[1]));
function converged(v,r){let a=reference(v,r,48),b=reference(v,r,96),e=err(a,b),q=b,final=e;if(e>1e-8){q=reference(v,r,192);final=err(q,b);}if(!(final<=1e-8)||!q.every(Number.isFinite))throw Error('oracle nonconvergence '+v+','+r+','+final);return {q,initial:e,final};}


const half=x=>x<1024?x*2**-24:(1+(x%1024)/1024)*2**((x>>10)-15);
const decode=h=>{let t=[];for(let i=0;i<65536;i+=4)t.push([half(h[i]+256*h[i+1]),half(h[i+2]+256*h[i+3])]);return t;};const base=decode(fresh),legacy=decode(old);
const clamp=(x,a,b)=>Math.min(Math.max(x,a),b);
function sample(t,n,m,x,y){x=clamp(x,0,n-1);y=clamp(y,0,m-1);let a=Math.floor(x),b=Math.floor(y),c=Math.min(a+1,n-1),d=Math.min(b+1,m-1),u=x-a,v=y-b;return [0,1].map(k=>(1-v)*((1-u)*t[b*n+a][k]+u*t[b*n+c][k])+v*((1-u)*t[d*n+a][k]+u*t[d*n+c][k]));}
const normal=(t,v,r)=>sample(t,128,128,v*128-.5,(1-r)*128-.5);
const vmin=.0001,vmax=.03125,lnv=Math.log(vmax/vmin),lng=Math.log(1/vmin);
const smooth=t=>{t=clamp(t,0,1);return t*t*(3-2*t)};
function hround(x){if(x===0)return 0;let step=Math.max(2**-24,2**(Math.floor(Math.log2(x))-10));let z=x/step,i=Math.floor(z),f=z-i;return (i+(f>.5||(f===.5&&i%2)?1:0))*step;}
let seed=0x21967248;function rng(){seed=(1664525*seed+1013904223)>>>0;return (seed+.5)/4294967296;}
let cases=[];const add=(g,v,r)=>cases.push({g,v:Math.max(.0001,v),r});
for(let i=0;i<256;i++){add('uniform',(i+rng())/256,rng());}
for(let i=0;i<256;i++){add('grazing_smooth',10**(-4+4*rng()),10**(-5+5*rng()));}
for(let i=0;i<128;i++){add('cell_midpoints',(1+Math.floor(127*rng()))/128,(1+Math.floor(127*rng()))/128);}
for(let v of [.0001,.001,.00390625,.0078125,.05,.5,.99609375,1])for(let r of [0,1e-6,.0001,.001,.00390625,.0078125,.015625,.05,.5,.98,.99609375,1])add('edges',v,r);
let state=912723;function rand(){state=(Math.imul(1664525,state)+1013904223)>>>0;return state/4294967296;}
for(let i=0;i<300;i++){let v=vmin*Math.exp(rand()*lnv),q=Math.expm1(rand()*Math.log(6)),r=q*Math.sqrt(v);add("inside",v,r);} 
for(let i=0;i<200;i++){let v=vmin*Math.exp(rand()*Math.log(.1/vmin)),r=.001*Math.exp(rand()*Math.log(1/.001));add("mixed",v,r);} 
for(let i=0;i<100;i++){let v=vmin*Math.exp(rand()*lnv),r=rand()<.5?0:.01*Math.exp(rand()*Math.log(.04/.01));add("edge2",v,r);} 
for(let i=0;i<80;i++){let v=.015625+rand()*.04,r=.05+rand()*.6;add("seam",v,r);} 
for(let i=0;i<100;i++){let v=vmin*Math.exp(rand()*lnv),r=.1+rand()*.9;add("rough",v,r);} 
let nonconv=[],maxInitial=0,maxFinal=0,oracle=[];for(let c of cases){try{let a=converged(c.v,c.r);oracle.push(a.q);maxInitial=Math.max(maxInitial,a.initial);maxFinal=Math.max(maxFinal,a.final);}catch(e){nonconv.push([c,String(e)]);oracle.push(null);}}
notify(JSON.stringify({oracle:cases.length,nonconv,maxInitial,maxFinal}));
const yf=(v,r)=>Math.log1p(r/Math.sqrt(v))/Math.log1p(1/Math.sqrt(v));
const invy=(v,y)=>Math.sqrt(v)*Math.expm1(y*Math.log1p(1/Math.sqrt(v)));
const gx=v=>.5*Math.log(v/vmin)/lng+.5*(v-vmin)/(1-vmin);
function invgx(x){if(x===0)return vmin;if(x===1)return 1;let a=vmin,b=1;for(let k=0;k<45;k++){let m=(a+b)/2;if(gx(m)<x)a=m;else b=m;}return (a+b)/2;}
function brdf(q,f){return (1+f*(1/q[1]-1))*((1-f)*q[0]+f*q[1]);}
function run(name,nx,ny,xinv,xeval,blend){let tab=[],maxBakeCheck=0,bad=0;for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){let v=xinv(i/(nx-1)),r=clamp(invy(v,j/(ny-1)),0,1),a=reference(v,r,32);if((i%11===0&&j%11===0)||i===0&&j===ny-1)maxBakeCheck=Math.max(maxBakeCheck,err(a,reference(v,r,96)));if(!a.every(Number.isFinite)||a[0]<0||a[0]>a[1]+1e-8||a[1]>1+1e-8)bad++;tab.push(a.map(hround));}
let rep={},worst=[];for(let i=0;i<cases.length;i++){let c=cases[i],truth=oracle[i];if(!truth)continue;let {v,r,g}=c,a=normal(legacy,v,r),b=normal(base,v,r),t=sample(tab,nx,ny,xeval(v)*(nx-1),yf(v,r)*(ny-1)),w=blend(v),p=b.map((z,k)=>z*(1-w)+w*t[k]);for(let f of [-1,.04,.2,.5,.95]){let key=f===-1?"AB":"F"+f,ef=q=>f===-1?err(q,truth):Math.abs(brdf(q,f)-brdf(truth,f)),e0=ef(a),e1=ef(b),e2=ef(p),z=(rep[g]??={})[key]??={n:0,sumOld:0,sumAligned:0,sumNew:0,maxOld:0,maxAligned:0,maxNew:0,oldWorse:0,oldWorse001:0,alignedWorse001:0,oldWorstDelta:0};z.n++;z.sumOld+=e0;z.sumAligned+=e1;z.sumNew+=e2;z.maxOld=Math.max(z.maxOld,e0);z.maxAligned=Math.max(z.maxAligned,e1);z.maxNew=Math.max(z.maxNew,e2);if(e2>e0+1e-12)z.oldWorse++;if(e2>e0+.001){z.oldWorse001++;worst.push({g,key,v,r,e0,e1,e2,delta:e2-e0});}if(e2>e1+.001)z.alignedWorse001++;z.oldWorstDelta=Math.max(z.oldWorstDelta,e2-e0);}}
for(let g of Object.values(rep))for(let z of Object.values(g)){z.sumOld/=z.n;z.sumAligned/=z.n;z.sumNew/=z.n;}worst.sort((a,b)=>b.delta-a.delta);return {name,nx,ny,bad,maxBakeCheck,rep,worst:worst.slice(0,20)}}
let patch=run("patch",32,64,x=>vmin*Math.exp(x*lnv),v=>Math.log(v/vmin)/lnv,v=>1-smooth((v-.015625)/(vmax-.015625)));
notify(JSON.stringify(patch));let global=run("global",128,128,invgx,gx,v=>1);notify(JSON.stringify(global));return {oracle:{n:cases.length,nonconv,maxInitial,maxFinal},patch,global};

}
const result=experiment(Array.from(oldBytes),Array.from(freshBytes),message=>console.error(message));
console.log(JSON.stringify(result,null,2));
