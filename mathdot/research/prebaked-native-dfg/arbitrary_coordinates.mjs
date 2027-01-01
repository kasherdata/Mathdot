import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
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

const root=process.argv[2], bakedFile=process.argv[3];
let seed=0x21967248;
function rng(){seed=(1664525*seed+1013904223)>>>0;return (seed+.5)/4294967296;}
function half(h){let e=(h>>10)&31,m=h&1023;return (h>>15?-1:1)*(e===0?m*2**-24:(1+m/1024)*2**(e-15));}
function read(path){let b=readFileSync(path);if(b.length<65536)throw Error('short');return Array.from({length:32768},(_,i)=>half(b.readUInt16LE(i*2)));}
let old=read(join(root,'clamp_old.bin')),fresh=read(bakedFile);
function sample(T,v,r){let x=Math.min(127,Math.max(0,128*v-.5)),y=Math.min(127,Math.max(0,128*(1-r)-.5)),i=Math.floor(x),j=Math.floor(y),s=x-i,t=y-j;
 let a=(j*128+i)*2,b=(j*128+Math.min(127,i+1))*2,c=(Math.min(127,j+1)*128+i)*2,d=(Math.min(127,j+1)*128+Math.min(127,i+1))*2;
 return [0,1].map(k=>(1-t)*((1-s)*T[a+k]+s*T[b+k])+t*((1-s)*T[c+k]+s*T[d+k]));}
function brdf(q,f){return (1+f*(1/q[1]-1))*((1-f)*q[0]+f*q[1]);}
const cases=[];function add(g,v,r){cases.push({g,v:Math.max(.0001,v),r});}
for(let i=0;i<256;i++){add('uniform',(i+rng())/256,rng());}
for(let i=0;i<256;i++){add('grazing_smooth',10**(-4+4*rng()),10**(-5+5*rng()));}
for(let i=0;i<128;i++){add('cell_midpoints',(1+Math.floor(127*rng()))/128,(1+Math.floor(127*rng()))/128);}
for(let v of [.0001,.001,.00390625,.0078125,.05,.5,.99609375,1])for(let r of [0,1e-6,.0001,.001,.00390625,.0078125,.015625,.05,.5,.98,.99609375,1])add('edges',v,r);
const res={};let nonconv=[],worst=[];let start=Date.now();
function record(g,k,a,b,c){let p=res[g]??=(Object.create(null));let z=p[k]??={n:0,mea:0,meb:0,maxa:0,maxb:0,better:0,equal:0,worse:0,worse_over_001:0,worse_over_01:0};z.n++;z.mea+=a;z.meb+=b;z.maxa=Math.max(z.maxa,a);z.maxb=Math.max(z.maxb,b);if(b<a-1e-12)z.better++;else if(b>a+1e-12){z.worse++;if(b-a>.001)z.worse_over_001++;if(b-a>.01)z.worse_over_01++;worst.push({g,k,old:a,bake:b,delta:b-a,...c});}else z.equal++;}
for(const c of cases){let ref;try{ref=converged(c.v,c.r);}catch(e){nonconv.push({...c,error:String(e)});continue;}
 let a=sample(old,c.v,c.r),b=sample(fresh,c.v,c.r);
 record(c.g,'AB_max',err(a,ref.q),err(b,ref.q),c);
 for(let f of [.04,.2,.5,.95]) record(c.g,'F0_'+f,Math.abs(brdf(a,f)-brdf(ref.q,f)),Math.abs(brdf(b,f)-brdf(ref.q,f)),c);
}
for(let g of Object.values(res))for(let z of Object.values(g)){z.mea/=z.n;z.meb/=z.n;}
worst.sort((a,b)=>b.delta-a.delta);
console.log(JSON.stringify({case_count:cases.length,converged:cases.length-nonconv.length,nonconv:nonconv.slice(0,12),res,worst:worst.slice(0,15),wall_ms:Date.now()-start}));
