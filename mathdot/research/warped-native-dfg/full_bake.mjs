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


const dir=process.argv[2];if(!dir)throw Error('disposable output directory required');
const dim=128;let b=Buffer.alloc(dim*dim*4),qarr=Buffer.alloc(dim*dim*16),maxInitial=0,maxFinal=0,fallback=0,peak=0,worst=null,started=Date.now();
function halfBits(v){if(v===0)return 0;if(!Number.isFinite(v)||v<0||v>1.001)throw Error('bad coefficient '+v);let e=Math.floor(Math.log2(v));let step=e<-14?2**-24:2**(e-10),f=v/step,n=Math.floor(f),t=f-n,k=n+(t>.5||(t===.5&&n%2)?1:0);if(e<-14)return k;if(k===2048){e++;k=1024;}return ((e+15)<<10)|(k-1024);}
for(let y=0;y<dim;y++){for(let x=0;x<dim;x++){let sx=x/(dim-1),sy=y/(dim-1),v=.0001+.9999*sx**4,r=sy*sy;let o=converged(v,r);
 if(o.initial>maxInitial){maxInitial=o.initial;worst={x,y,v,r};}maxFinal=Math.max(maxFinal,o.final);fallback+=o.initial>1e-8?1:0;let i=y*dim+x;
 for(let c=0;c<2;c++){let z=o.q[c];peak=Math.max(peak,z);qarr.writeDoubleLE(z,(i*2+c)*8);b.writeUInt16LE(halfBits(z),(i*2+c)*2);}
}if(y%16===15)console.log('bake row '+y+' elapsed '+(Date.now()-started));}
writeFileSync(join(dir,'warped-rne-128.rg16f'),b,{flag:'wx'});writeFileSync(join(dir,'warped-reference-f64.bin'),qarr,{flag:'wx'});let out={dim,count:dim*dim,maxInitial,maxFinal,fallback,peak,worst,wall_ms:Date.now()-started};writeFileSync(join(dir,'warp-results.json'),JSON.stringify(out,null,2),{flag:'wx'});console.log(JSON.stringify(out));
