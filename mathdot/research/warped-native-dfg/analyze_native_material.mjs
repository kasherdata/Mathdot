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

const root=process.argv[2],prior=process.argv[3];
function load(tag,base=root){let s=readFileSync(join(base,tag+'.log'),'utf8').replace(/^\uFEFF/,'');let j=JSON.parse(s.split(/\r?\n/).filter(x=>x.startsWith('DFG_MAT=')).at(-1).slice(8));return {j,diag:s.split(/\r?\n/).filter(x=>/ERROR|WARNING/.test(x))};}
function brdf(q,f){return (1+f*(1/q[1]-1))*((1-f)*q[0]+f*q[1]);}
function inv(v){return v<=.04045?v/12.92:((v+.055)/1.055)**2.4;}
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const out={};
for(let test of ['edge','center']){
 const white=load(test+'-off-safe-white').j;
 const pts=white.records.map(q=>({v:test==='edge'?q.v:(q.x+.5)/128,r:test==='edge'?q.r:(127.5-q.y)/128}));
 const refs=pts.map(q=>converged(q.v,q.r));let maxConv=Math.max(...refs.map(q=>q.final));
 const row={format:white.format,ramp32:white.ramp[32],white_min:Math.min(...white.records.map(q=>q.rgb[0])),white_max:Math.max(...white.records.map(q=>q.rgb[0])),maxConv,materials:{}};
 for(let mode of ['metal','dielectric','white','toon','unlit']){
  const a=load(test+'-off-safe-'+mode),b=load(test+'-on-safe-'+mode);
  const x={off_on_exact:eq(a.j.records,b.j.records)&&eq(a.j.ramp,b.j.ramp),diag:[...a.diag,...b.diag],gpu_off:0,gpu_on:0};
  for(let [k,j] of [['gpu_off',a.j],['gpu_on',b.j]]){let t=j.gpu_ms.slice().sort((a,b)=>a-b);x[k]=(t[39]+t[40])/2;}
  if(test==='center'){let old=load('pre-off-safe-'+mode,prior);x.previous_off_exact=eq(old.j.records,a.j.records)&&eq(old.j.ramp,a.j.ramp);}
  if(mode==='metal'||mode==='dielectric'){
   const raw=load(test+'-off-raw-'+mode),braw=load(test+'-on-raw-'+mode);
   x.both_enabled_exact=eq(b.j.records,braw.j.records)&&eq(b.j.ramp,braw.j.ramp);x.raw_diags=[...raw.diag,...braw.diag];
   if(test==='center'){let old=load('pre-off-raw-'+mode,prior);x.previous_raw_exact=eq(old.j.records,raw.j.records)&&eq(old.j.ramp,raw.j.ramp);}
   let f0=mode==='metal'?[.2,.5,.8]:[.04,.04,.04],e=[];
   for(let i=0;i<pts.length;i++){
    let scale=white.records[i].rgb[0];if(test==='center')scale=inv(scale);
    for(let k=0;k<3;k++){let target=scale*brdf(refs[i].q,f0[k]),before=a.j.records[i].rgb[k],after=b.j.records[i].rgb[k],rawold=raw.j.records[i].rgb[k];
     if(test==='center'){before=inv(before);after=inv(after);rawold=inv(rawold);}
     e.push({v:pts[i].v,r:pts[i].r,f0:f0[k],before:Math.abs(before-target),after:Math.abs(after-target),raw:Math.abs(rawold-target),value_before:before,value_after:after,target});
    }
   }
   const mean=(k)=>e.reduce((s,t)=>s+t[k],0)/e.length,max=(k)=>Math.max(...e.map(t=>t[k]));x.metrics={n:e.length,mean_before:mean('before'),mean_after:mean('after'),mean_raw:mean('raw'),max_before:max('before'),max_after:max('after'),max_raw:max('raw'),better:e.filter(t=>t.after<t.before-1e-12).length,equal:e.filter(t=>Math.abs(t.after-t.before)<=1e-12).length,worse:e.filter(t=>t.after>t.before+1e-12).length,worse_001:e.filter(t=>t.after>t.before+.001).length,worst:e.sort((a,b)=>(b.after-b.before)-(a.after-a.before)).slice(0,8)}
  }
  row.materials[mode]=x;
 }
 out[test]=row;
}
console.log(JSON.stringify(out));
