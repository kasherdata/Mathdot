const PI=Math.PI;
function gl(n){const x=[],w=[];for(let i=1;i<=Math.ceil(n/2);i++){let z=Math.cos(PI*(i-.25)/(n+.5)),p=0,pp=0;for(let k=0;k<32;k++){let p0=1,p1=z;for(let j=2;j<=n;j++){let p2=((2*j-1)*z*p1-(j-1)*p0)/j;p0=p1;p1=p2;}p=p1;pp=n*(z*p1-p0)/(z*z-1);let nz=z-p/pp;if(Math.abs(nz-z)<2e-15){z=nz;break;}z=nz;}let ww=2/((1-z*z)*pp*pp);x.push(-z);w.push(ww);if(Math.abs(z)>1e-14){x.push(z);w.push(ww);}}return {x,w};}
const cache=new Map();function gs(n){if(!cache.has(n))cache.set(n,gl(n));return cache.get(n);}
function geom(v,r,u,c){let a=r*r,a2=a*a,d=(1-u)+a2*u,hz=Math.sqrt((1-u)/d),hs=Math.sqrt(a2*u/d),vx=Math.sqrt((1-v)*(1+v)),hv=v*hz+vx*hs*c,nl=2*hv*hz-v;if(hv<=0||nl<=0)return [0,0];let gv=Math.hypot(a*Math.sqrt(Math.max(0,(1-v)*(1+v))),v),gl=Math.hypot(a*Math.sqrt(Math.max(0,(1-nl)*(1+nl))),nl),wt=2*nl*hv/(hz*(nl*gv+v*gl)),f=Math.pow(1-Math.min(1,hv),5);return [wt*(1-f),wt*f];}
function reference(v,r,n){const {x,w}=gs(n);let a=r*r,theta=Math.acos(v);function cdf(t){let q=Math.tan(t/2)**2;return q/(q+a*a);}let ua=cdf(PI/2-theta),ub=cdf(PI/2+theta),cuts=[0,ua,ub];for(let k=1;k<=12;k++){let b=10**(-k);if(b<ub)cuts.push(b);if(1-b<ub)cuts.push(1-b);}cuts=[...new Set(cuts.filter(b=>b>=0&&b<=ub))].sort((a,b)=>a-b);let A=0,B=0,vx=Math.sqrt((1-v)*(1+v));for(let j=1;j<cuts.length;j++){let lo=cuts[j-1],hi=cuts[j],du=(hi-lo)/2;if(du<1e-16)continue;for(let i=0;i<n;i++){let u=(hi+lo)/2+du*x[i],den=1-u+a*a*u,z=Math.sqrt((1-u)/den),h=Math.sqrt(a*a*u/den),phi=PI;if(vx>1e-15&&h>0){let q=v*(1-2*z*z)/(2*vx*h*z);phi=q>=1?0:q<=-1?PI:Math.acos(q);}else if(2*z*z<=1)phi=0;if(!phi)continue;for(let k=0;k<n;k++){let ph=phi*(1+x[k])/2,[aa,bb]=geom(v,r,u,Math.cos(ph)),q=w[i]*du*w[k]*phi/(2*PI);A+=q*aa;B+=q*bb;}}}return [A,B];}
import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
const dir=process.argv[2];if(!dir)throw Error('fixture directory required');
const rows=JSON.parse(readFileSync(join(dir,'cases.json'),'utf8'));
const expected=[...Array.from({length:1024},(_,i)=>({v:(i%32+.5)/32,r:(Math.floor(i/32)+.5)/32,group:'grid'}))];
for(const v of [.001,.005,.02,.1,.5,1])for(const r of [.01,.075,.25,.9])expected.push({v,r,group:'stress'});
for(const v of [.0001,.0003,.0015,.003,.0075,.015,.03,.06,.15,.35,.7,.97,.9999])for(const r of [.001,.003,.025,.05,.12,.3,.6,.85,.999])expected.push({v,r,group:'held-out'});
if(rows.length!==1165||rows.some((r,i)=>r.v!==expected[i].v||r.r!==expected[i].r||r.group!==expected[i].group))throw Error('wrong fixed case list');
const err=(a,b)=>Math.max(Math.abs(a[0]-b[0]),Math.abs(a[1]-b[1]));
const raw=Buffer.alloc(rows.length*16);let maxInitial=0,maxFinal=0,fallbacks=0;const results=[];const start=Date.now();
for(let i=0;i<rows.length;i++){let c=rows[i],q48=reference(c.v,c.r,48),q96=reference(c.v,c.r,96),e=err(q48,q96),q=q96,final=e;maxInitial=Math.max(maxInitial,e);
 if(!Number.isFinite(e))throw Error('nonfinite oracle');if(e>1e-8){q=reference(c.v,c.r,192);final=err(q96,q);fallbacks++;}if(final>1e-8||!Number.isFinite(final)||!q.every(Number.isFinite)||q[0]<0||q[1]<0||q[0]+q[1]>1.00001)throw Error('oracle convergence');maxFinal=Math.max(maxFinal,final);
 raw.writeDoubleLE(q[0],16*i);raw.writeDoubleLE(q[1],16*i+8);results.push({...c,q48,q96,q,initialDelta:e,finalDelta:final});}
writeFileSync(join(dir,'converged_ref64.bin'),raw,{flag:'wx'});
writeFileSync(join(dir,'oracle-report.json'),JSON.stringify({count:rows.length,maxInitial,maxFinal,fallbacks,oracleWallMs:Date.now()-start,results},null,2),{flag:'wx'});
console.log(JSON.stringify({count:rows.length,maxInitial,maxFinal,fallbacks,oracleWallMs:Date.now()-start}));
