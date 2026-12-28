const PI=Math.PI;
function gl(n){const x=[],w=[];for(let i=1;i<=Math.ceil(n/2);i++){let z=Math.cos(PI*(i-.25)/(n+.5)),p=0,pp=0;for(let k=0;k<32;k++){let p0=1,p1=z;for(let j=2;j<=n;j++){let p2=((2*j-1)*z*p1-(j-1)*p0)/j;p0=p1;p1=p2;}p=p1;pp=n*(z*p1-p0)/(z*z-1);let nz=z-p/pp;if(Math.abs(nz-z)<2e-15){z=nz;break;}z=nz;}let ww=2/((1-z*z)*pp*pp);x.push(-z);w.push(ww);if(Math.abs(z)>1e-14){x.push(z);w.push(ww);}}return {x,w};}
const cache=new Map();function gs(n){if(!cache.has(n))cache.set(n,gl(n));return cache.get(n);}
function geom(v,r,u,c){let a=r*r,a2=a*a,d=(1-u)+a2*u,hz=Math.sqrt((1-u)/d),hs=Math.sqrt(a2*u/d),vx=Math.sqrt((1-v)*(1+v)),hv=v*hz+vx*hs*c,nl=2*hv*hz-v;if(hv<=0||nl<=0)return [0,0];let gv=Math.hypot(a*Math.sqrt(Math.max(0,(1-v)*(1+v))),v),gl=Math.hypot(a*Math.sqrt(Math.max(0,(1-nl)*(1+nl))),nl),wt=2*nl*hv/(hz*(nl*gv+v*gl)),f=Math.pow(1-Math.min(1,hv),5);return [wt*(1-f),wt*f];}
function reference(v,r,n){const {x,w}=gs(n);let a=r*r,theta=Math.acos(v);function cdf(t){let q=Math.tan(t/2)**2;return q/(q+a*a);}let ua=cdf(PI/2-theta),ub=cdf(PI/2+theta),cuts=[0,ua,ub];for(let k=1;k<=12;k++){let b=10**(-k);if(b<ub)cuts.push(b);if(1-b<ub)cuts.push(1-b);}cuts=[...new Set(cuts.filter(b=>b>=0&&b<=ub))].sort((a,b)=>a-b);let A=0,B=0,vx=Math.sqrt((1-v)*(1+v));for(let j=1;j<cuts.length;j++){let lo=cuts[j-1],hi=cuts[j],du=(hi-lo)/2;if(du<1e-16)continue;for(let i=0;i<n;i++){let u=(hi+lo)/2+du*x[i],den=1-u+a*a*u,z=Math.sqrt((1-u)/den),h=Math.sqrt(a*a*u/den),phi=PI;if(vx>1e-15&&h>0){let q=v*(1-2*z*z)/(2*vx*h*z);phi=q>=1?0:q<=-1?PI:Math.acos(q);}else if(2*z*z<=1)phi=0;if(!phi)continue;for(let k=0;k<n;k++){let ph=phi*(1+x[k])/2,[aa,bb]=geom(v,r,u,Math.cos(ph)),q=w[i]*du*w[k]*phi/(2*PI);A+=q*aa;B+=q*bb;}}}return [A,B];}
function direct(v,r,n){let{x,w}=gs(n),a=r*r,a2=a*a,vx=Math.sqrt((1-v)*(1+v)),gv=Math.sqrt(a2+(1-a2)*v*v),A=0,B=0;for(let i=0;i<n;i++){let nl=(1+x[i])/2,ls=Math.sqrt((1-nl)*(1+nl)),gl=Math.sqrt(a2+(1-a2)*nl*nl);for(let j=0;j<n;j++){let ph=PI*(x[j]+1)/2,lx=ls*Math.cos(ph),ly=ls*Math.sin(ph),hx=vx+lx,hy=ly,hz=v+nl,hs=Math.hypot(hx,hy,hz),nz=hz/hs,hv=(vx*hx+v*hz)/hs;let D=a2/(PI*(1+(a2-1)*nz*nz)**2),wt=D*nl/(2*(nl*gv+v*gl)),f=(1-Math.min(1,hv))**5,q=w[i]*w[j]*PI/2;A+=wt*(1-f)*q;B+=wt*f*q}}return [A,B]}
import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
const dir=process.argv[2];if(!dir)throw Error('fixture directory required');
const rows=JSON.parse(readFileSync(join(dir,'cases.json'),'utf8'));
const expected=[...Array.from({length:4096},(_,i)=>({v:(i%64+.5)/64,r:(Math.floor(i/64)+.5)/64,group:'grid'}))];
for(const v of [.001,.005,.02,.1,.5,1])for(const r of [.01,.075,.25,.9])expected.push({v,r,group:'stress'});
for(const v of [.0001,.0003,.0015,.003,.0075,.015,.03,.06,.15,.35,.7,.97,.9999])for(const r of [.001,.003,.025,.05,.12,.3,.6,.85,.999])expected.push({v,r,group:'held-out'});
if(rows.length!==4237||rows.some((r,i)=>r.v!==expected[i].v||r.r!==expected[i].r||r.group!==expected[i].group))throw Error('wrong fixed case list');
const err=(a,b)=>Math.max(Math.abs(a[0]-b[0]),Math.abs(a[1]-b[1]));
const finitePair=q=>q.every(x=>Number.isFinite(x)&&x>=0);
const valid=q=>finitePair(q)&&q[0]+q[1]<=1.00001;
const raw=Buffer.alloc(rows.length*16);let maxInitial=0,maxFinal=0,q192Count=0,fallbacks=0;const results=[];const start=Date.now();
const q192Grid=new Set([0,1,63,64,127,511,1023,2047,3071,4032,4095]);
for(let i=0;i<rows.length;i++){let c=rows[i],q48=reference(c.v,c.r,48),q96=reference(c.v,c.r,96),e=err(q48,q96),q=q96,final=e,q192=null;maxInitial=Math.max(maxInitial,e);
 if(!finitePair(q48)||!finitePair(q96)||!Number.isFinite(e))throw Error('nonfinite oracle row '+i);
 if(c.group!=='grid'||q192Grid.has(i)||e>1e-8){q192=reference(c.v,c.r,192);q=q192;final=err(q96,q);q192Count++;if(e>1e-8)fallbacks++;}
 if(final>1e-8||!Number.isFinite(final)||!valid(q))throw Error('oracle convergence row '+i+' '+final);
 maxFinal=Math.max(maxFinal,final);raw.writeDoubleLE(q[0],16*i);raw.writeDoubleLE(q[1],16*i+8);results.push({...c,q48,q96,q192,q,initialDelta:e,finalDelta:final});}
const directChecks=[];
for(const v of [.078125,.265625,.515625,.765625,.984375])for(const rough of [.515625,.625,.765625,.875,.984375]){
 const d96=direct(v,rough,96),d192=direct(v,rough,192),q96=reference(v,rough,96),q192=reference(v,rough,192),dc=err(d96,d192),qc=err(q96,q192),cross=err(d192,q192);
 if(!valid(d96)||!valid(d192)||!valid(q192)||dc>1e-7||qc>1e-8||cross>1e-7)throw Error('independent direct cross-check');
 directChecks.push({v,r:rough,d96,d192,q96,q192,dc,qc,cross});}
const falseConvergence=[];
for(const [v,rough] of [[.5,.0001],[.75,.0003],[1,.001]]){
 const d24=direct(v,rough,24),d48=direct(v,rough,48),q96=reference(v,rough,96),q192=reference(v,rough,192),delta=err(d24,d48),truthDelta=err(q96,q192),error=err(d48,q192);
 if(!valid(d24)||!valid(d48)||!valid(q192)||delta>1e-8||truthDelta>1e-8||error<.9)throw Error('false-convergence witness changed');
 falseConvergence.push({v,r:rough,d24,d48,q96,q192,delta,truthDelta,error});}
writeFileSync(join(dir,'converged_ref64.bin'),raw,{flag:'wx'});
const report={count:rows.length,maxInitial,maxFinal,q192Count,fallbacks,oracleWallMs:Date.now()-start,directChecks,falseConvergence,results};
writeFileSync(join(dir,'oracle-report.json'),JSON.stringify(report,null,2),{flag:'wx'});
console.log(JSON.stringify({count:rows.length,maxInitial,maxFinal,q192Count,fallbacks,oracleWallMs:report.oracleWallMs,directMax:Math.max(...directChecks.map(x=>x.cross)),falseConvergence}));
