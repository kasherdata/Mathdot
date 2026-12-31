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
import {readFileSync,writeFileSync} from 'node:fs';import {join} from 'node:path';
const dir=process.argv[2];if(!dir)throw Error('fixture directory required');
const cases=JSON.parse(readFileSync(join(dir,'cases.json'),'utf8')),truth=readFileSync(join(dir,'converged_ref64.bin'));if(cases.length!==4237||truth.length!==4237*16)throw Error('fixed case count');
const methods={legacy:(v,r)=>ndf(v,r,4096),vndf:(v,r)=>vndf(v,r,4096,'cap'),transformed:(v,r)=>qsplit(v,r,4096,true)};
const modes=Object.keys(methods),results={},records=[];
for(const order of [modes,[modes[1],modes[2],modes[0]],[modes[2],modes[0],modes[1]]]){
 for(const name of order){const t=performance.now(),raw=Buffer.alloc(cases.length*16);let calls=0,max=0,sq=0,worst=-1,peak=0;
 for(let i=0;i<cases.length;i++){const c=cases[i],z=methods[name](c.v,c.r);if(!z.value.every(x=>Number.isFinite(x)&&x>=0)||z.calls>4096)throw Error('finite plan invalid');calls+=z.calls;for(let j=0;j<2;j++){let v=z.value[j];raw.writeDoubleLE(v,16*i+8*j);let d=Math.abs(v-truth.readDoubleLE(16*i+8*j));if(d>max){max=d;worst=2*i+j;}sq+=d*d}peak=Math.max(peak,z.value[0]+z.value[1]);}
 records.push({name,wallMs:performance.now()-t,calls,max,rms:Math.sqrt(sq/(cases.length*2)),worst,peak});if(results[name]&&!raw.equals(results[name]))throw Error('CPU repeat mismatch');results[name]=raw;
 }}
for(const [name,raw]of Object.entries(results))writeFileSync(join(dir,'finite-'+name+'.bin'),raw,{flag:'wx'});
writeFileSync(join(dir,'cpu-report.json'),JSON.stringify({cases:cases.length,records,repeatExact:true},null,2),{flag:'wx'});console.log(JSON.stringify({records}));
