const PI=Math.PI;
function gl(n){const x=[],w=[];for(let i=1;i<=Math.ceil(n/2);i++){let z=Math.cos(PI*(i-.25)/(n+.5)),p=0,pp=0;for(let k=0;k<32;k++){let p0=1,p1=z;for(let j=2;j<=n;j++){let p2=((2*j-1)*z*p1-(j-1)*p0)/j;p0=p1;p1=p2;}p=p1;pp=n*(z*p1-p0)/(z*z-1);let nz=z-p/pp;if(Math.abs(nz-z)<2e-15){z=nz;break;}z=nz;}let ww=2/((1-z*z)*pp*pp);x.push(-z);w.push(ww);if(Math.abs(z)>1e-14){x.push(z);w.push(ww);}}return {x,w};}
const cache=new Map();function gs(n){if(!cache.has(n))cache.set(n,gl(n));return cache.get(n);}
function geom(v,r,u,c){let a=r*r,a2=a*a,d=(1-u)+a2*u,hz=Math.sqrt((1-u)/d),hs=Math.sqrt(a2*u/d),vx=Math.sqrt((1-v)*(1+v)),hv=v*hz+vx*hs*c,nl=2*hv*hz-v;if(hv<=0||nl<=0)return [0,0];let gv=Math.hypot(a*Math.sqrt(Math.max(0,(1-v)*(1+v))),v),gl=Math.hypot(a*Math.sqrt(Math.max(0,(1-nl)*(1+nl))),nl),wt=2*nl*hv/(hz*(nl*gv+v*gl)),f=Math.pow(1-Math.min(1,hv),5);return [wt*(1-f),wt*f];}
function reference(v,r,n){const {x,w}=gs(n);let a=r*r,theta=Math.acos(v);function cdf(t){let q=Math.tan(t/2)**2;return q/(q+a*a);}let ua=cdf(PI/2-theta),ub=cdf(PI/2+theta),cuts=[0,ua,ub];for(let k=1;k<=12;k++){let b=10**(-k);if(b<ub)cuts.push(b);if(1-b<ub)cuts.push(1-b);}cuts=[...new Set(cuts.filter(b=>b>=0&&b<=ub))].sort((a,b)=>a-b);let A=0,B=0,vx=Math.sqrt((1-v)*(1+v));for(let j=1;j<cuts.length;j++){let lo=cuts[j-1],hi=cuts[j],du=(hi-lo)/2;if(du<1e-16)continue;for(let i=0;i<n;i++){let u=(hi+lo)/2+du*x[i],den=1-u+a*a*u,z=Math.sqrt((1-u)/den),h=Math.sqrt(a*a*u/den),phi=PI;if(vx>1e-15&&h>0){let q=v*(1-2*z*z)/(2*vx*h*z);phi=q>=1?0:q<=-1?PI:Math.acos(q);}else if(2*z*z<=1)phi=0;if(!phi)continue;for(let k=0;k<n;k++){let ph=phi*(1+x[k])/2,[aa,bb]=geom(v,r,u,Math.cos(ph)),q=w[i]*du*w[k]*phi/(2*PI);A+=q*aa;B+=q*bb;}}}return [A,B];}
function rad(i){let u=0,a=.5;while(i){if(i&1)u+=a;a*=.5;i>>>=1;}return u;}
function ndf(v,r,n){let A=0,B=0;for(let i=0;i<n;i++){let [a,b]=geom(v,r,(i+.5)/n,Math.cos(2*PI*rad(i)));A+=a;B+=b;}return {value:[A/n,B/n],calls:n};}
function evalVN(v,vx,a,gv,hx,hy,hz){const len=Math.hypot(hx,hy,hz);if(!len)return [0,0];hx/=len;hy/=len;hz/=len;const hv=v*hz+vx*hx,nl=2*hv*hz-v;if(hv<=0||nl<=0)return [0,0];const gl=Math.hypot(a*Math.sqrt(Math.max(0,(1-nl)*(1+nl))),nl),w=nl*(gv+v)/(nl*gv+v*gl),f=Math.pow(1-Math.min(1,hv),5);return [w*(1-f),w*f];}
function vndf(v,r,n,method){const a=r*r,vx=Math.sqrt((1-v)*(1+v)),gv=Math.hypot(a*vx,v),X=a*vx/gv,Z=v/gv;let A=0,B=0,rejected=0;
 for(let i=0;i<n;i++){const u=(i+.5)/n,az=rad(i),c=Math.cos(2*PI*az),s=Math.sin(2*PI*az);let hx,hy,hz;
 if(method==='cap'){const z=1-(1+Z)*u,e=Math.sqrt(Math.max(0,(1-z)*(1+z)));hx=a*(X+e*c);hy=a*e*s;hz=Z+z;}
 else{const e=Math.sqrt(u),p=e*c,q=(1-Z)/2*Math.sqrt(Math.max(0,1-p*p))+(1+Z)/2*e*s,f=Math.sqrt(Math.max(0,1-p*p-q*q));hx=a*(-Z*q+X*f);hy=a*p;hz=Math.max(0,X*q+Z*f);}
 const [x,y]=evalVN(v,vx,a,gv,hx,hy,hz);if(x===0&&y===0)rejected++;A+=x;B+=y;}
 return {value:[A/n,B/n],calls:n,rejected};
}
function q(y,v,vx,a,gv,n){const sn=Math.sin(y),cs=Math.cos(y),d=Math.hypot(cs,a*sn),hz=cs/d,hs=a*sn/d;let phi=PI;
 if(vx>1e-15&&hs>0){let c=v*(1-2*hz*hz)/(2*vx*hs*hz);phi=c>=1?0:c<=-1?PI:Math.acos(c);}else if(2*hz*hz<=1)phi=0;
 let A=0,B=0;if(phi===0)return [0,0];const {x,w}=gs(n),jac=2*cs*sn*phi/PI;
 for(let k=0;k<n;k++){const hv=v*hz+vx*hs*Math.cos(phi*(1+x[k])/2),nl=2*hv*hz-v;if(hv<=0||nl<=0)continue;const gl=Math.hypot(a*Math.sqrt(Math.max(0,(1-nl)*(1+nl))),nl),wt=2*nl*hv/(hz*(nl*gv+v*gl)),f=Math.pow(1-Math.min(1,hv),5),factor=w[k]*jac*wt/2;A+=factor*(1-f);B+=factor*f;}return [A,B];
}
function qsplit(v,r,budget,extra=true){const a=r*r,theta=Math.acos(v),vx=Math.sqrt((1-v)*(1+v)),gv=Math.hypot(a*vx,v),ya=Math.atan(Math.tan((PI/2-theta)/2)/a),yb=Math.atan(Math.tan((PI/2+theta)/2)/a);
 let cuts=[0,ya,yb];if(extra)for(let k=1;k<=7;k++){let d=10**(-k);if(d<yb)cuts.push(d);if(PI/2-d<yb&&PI/2-d>0)cuts.push(PI/2-d);}
 cuts=[...new Set(cuts)].sort((x,y)=>x-y);const m=cuts.length-1,n=Math.floor(Math.sqrt(budget/m)),{x,w}=gs(n);let A=0,B=0,calls=0;
 for(let j=0;j<m;j++){const lo=cuts[j],hi=cuts[j+1],du=hi-lo;for(let i=0;i<n;i++){const s=(1+x[i])/2,ang=PI*s/2,y=lo+du*Math.sin(ang)**2,jac=du*PI/2*Math.sin(2*ang);const [x0,y0]=q(y,v,vx,a,gv,n);A+=w[i]*jac*x0/2;B+=w[i]*jac*y0/2;calls+=n;}}
 return {value:[A,B],calls,m,n};
}
const err=(a,b)=>Math.max(Math.abs(a[0]-b[0]),Math.abs(a[1]-b[1]));
const cases=[],grid=[.5/32,2.5/32,8.5/32,16.5/32,24.5/32,31.5/32];
for(const v of grid)for(const r of grid)cases.push({v,r,group:'grid'});
for(const v of [.001,.005,.02,.1,.5,1])for(const r of [.01,.075,.25,.9])cases.push({v,r,group:'stress'});
for(const v of [.0001,.0003,.0015,.003,.0075,.015,.03,.06,.15,.35,.7,.97,.9999])for(const r of [.001,.003,.025,.05,.12,.3,.6,.85,.999])cases.push({v,r,group:'held-out'});
const methods={ndf2048:(v,r)=>ndf(v,r,2048),ndf8192:(v,r)=>ndf(v,r,8192),ndf32768:(v,r)=>ndf(v,r,32768),heitz2048:(v,r)=>vndf(v,r,2048,'heitz'),cap2048:(v,r)=>vndf(v,r,2048,'cap'),q2_512:(v,r)=>qsplit(v,r,512,false),log2048:(v,r)=>qsplit(v,r,2048,true),log4096:(v,r)=>qsplit(v,r,4096,true),log8192:(v,r)=>qsplit(v,r,8192,true)};
const rows=cases.map(c=>{const q48=reference(c.v,c.r,48),q96=reference(c.v,c.r,96),convergence=err(q48,q96);if(!Number.isFinite(convergence)||convergence>1e-8)throw Error('oracle convergence');const methodsOut={};for(const [name,solve] of Object.entries(methods)){let a=solve(c.v,c.r),e=err(a.value,q96);if(!Number.isFinite(e))throw Error('nonfinite candidate');methodsOut[name]={...a,error:e};}if(methodsOut.log4096.error>1e-6||methodsOut.log8192.error>1e-7)throw Error('quadrature acceptance');return {...c,q48,q96,convergence,methods:methodsOut};});
const groupSummary={};for(const group of ['grid','stress','held-out','all']){const rs=rows.filter(c=>group==='all'||c.group===group);const summaries={};for(const name of Object.keys(methods)){let sum=0,sq=0,max=-1,worst=null,minCalls=Infinity,maxCalls=0;for(const c of rs){const p=c.methods[name];sum+=p.error;sq+=p.error*p.error;if(p.error>max){max=p.error;worst=[c.v,c.r];}minCalls=Math.min(minCalls,p.calls);maxCalls=Math.max(maxCalls,p.calls);}summaries[name]={mean:sum/rs.length,rmse:Math.sqrt(sq/rs.length),max,worst,minCalls,maxCalls};}groupSummary[group]={count:rs.length,maxOracleConvergence:Math.max(...rs.map(c=>c.convergence)),methods:summaries};}
const q192=[[.0001,.003],[.0003,.003],[.0001,.05],[.0075,.85],[.0015,.999],[.005,.25],[.015625,.078125],[.1,.075],[.765625,.265625],[1,.9]].map(([v,r])=>{let q96=reference(v,r,96),q192=reference(v,r,192);return {v,r,q96,q192,delta:err(q96,q192)};});if(Math.max(...q192.map(x=>x.delta))>1e-9)throw Error('q192 convergence');
const hybrid=[1e-5,1e-6,1e-7].map(t=>{const out=rows.map(r=>{const a=qsplit(r.v,r.r,512,false),b=qsplit(r.v,r.r,1024,false),z=r.methods.log4096,ok=err(a.value,b.value)<=t,p=ok?b:z;return {ok,e:err(p.value,r.q96),calls:a.calls+b.calls+(ok?0:z.calls)}});return {t,count:out.length,accepted:out.filter(x=>x.ok).length,max:Math.max(...out.map(x=>x.e)),mean:out.reduce((s,x)=>s+x.e,0)/out.length,meanCalls:out.reduce((s,x)=>s+x.calls,0)/out.length}});
console.log(JSON.stringify({groupSummary,rows,q192,hybrid},null,2));
