// Independent offline GGX convergence/measure crosscheck. No GPU or production code.
// Run: node ggx_convergence_witness.mjs > results.json
// Reference material: Heitz JCGT 2018; Mathdot Vulkan pilot at ec025e348e35968233846a5f46aa867234f1ca41.
const primary=()=>{
const PI=Math.PI;
function gl(n){const x=[],w=[];for(let i=1;i<=Math.ceil(n/2);i++){let z=Math.cos(PI*(i-.25)/(n+.5)),p=0,pp=0;for(let k=0;k<32;k++){let p0=1,p1=z;for(let j=2;j<=n;j++){let p2=((2*j-1)*z*p1-(j-1)*p0)/j;p0=p1;p1=p2;}p=p1;pp=n*(z*p1-p0)/(z*z-1);let nz=z-p/pp;if(Math.abs(nz-z)<2e-15){z=nz;break}z=nz;}let ww=2/((1-z*z)*pp*pp);x.push(-z);w.push(ww);if(Math.abs(z)>1e-14){x.push(z);w.push(ww)}}return {x,w}}
const gs=new Map([24,48,96].map(n=>[n,gl(n)]));
function geom(v,r,u,c){let alpha=r*r,a2=alpha*alpha,d=(1-u)+a2*u,hz=Math.sqrt((1-u)/d),hs=Math.sqrt(a2*u/d),vx=Math.sqrt((1-v)*(1+v));let hv=v*hz+vx*hs*c,nl=2*hv*hz-v;if(hv<=0||nl<=0)return [0,0];let gv=Math.hypot(alpha*Math.sqrt(Math.max(0,(1-v)*(1+v))),v),gl=Math.hypot(alpha*Math.sqrt(Math.max(0,(1-nl)*(1+nl))),nl),wt=2*nl*hv/(hz*(nl*gv+v*gl)),f=Math.pow(1-Math.min(1,hv),5);return [wt*(1-f),wt*f]}
function quad(v,r,n){const {x,w}=gs.get(n);let alpha=r*r,theta=Math.acos(v),ua,ub;function cdf(t){let q=Math.tan(t/2)**2;return q/(q+alpha*alpha)}ua=cdf(PI/2-theta);ub=cdf(PI/2+theta);let cuts=[0,ua,ub];for(let k=1;k<=12;k++){let a=10**(-k);if(a<ub)cuts.push(a);if(1-a<ub)cuts.push(1-a)}cuts=[...new Set(cuts.filter(a=>a>=0&&a<=ub))].sort((a,b)=>a-b);let A=0,B=0;const vx=Math.sqrt((1-v)*(1+v));for(let j=1;j<cuts.length;j++){let lo=cuts[j-1],hi=cuts[j],du=(hi-lo)/2;if(du<1e-16)continue;for(let i=0;i<n;i++){let u=(hi+lo)/2+du*x[i];let den=1-u+alpha*alpha*u,z=Math.sqrt((1-u)/den),h=Math.sqrt(alpha*alpha*u/den),phi=PI;if(vx>1e-15&&h>0){let q=v*(1-2*z*z)/(2*vx*h*z);phi=q>=1?0:q<=-1?PI:Math.acos(q)}else if(2*z*z<=1)phi=0;if(!phi)continue;for(let k=0;k<n;k++){let ph=phi*(1+x[k])/2,[a,b]=geom(v,r,u,Math.cos(ph));let q=w[i]*du*w[k]*phi/(2*PI);A+=q*a;B+=q*b}}}return [A,B]}
function rad(i){let u=0,a=.5;while(i){if(i&1)u+=a;a*=.5;i>>>=1}return u}
function hamm(v,r,n){let A=0,B=0;for(let i=0;i<n;i++){let [a,b]=geom(v,r,(i+.5)/n,Math.cos(2*PI*rad(i)));A+=a;B+=b}return [A/n,B/n]}
const err=(a,b)=>Math.max(Math.abs(a[0]-b[0]),Math.abs(a[1]-b[1]));
const grid=[.5/32,2.5/32,8.5/32,16.5/32,24.5/32,31.5/32],cases=[];for(const v of grid)for(const r of grid)cases.push({v,r,group:"grid"});
for(const v of [.001,.005,.02,.1,.5,1])for(const r of [.01,.075,.25,.9])cases.push({v,r,group:"stress"});
const out=[];for(const c of cases){let q24=quad(c.v,c.r,24),q48=quad(c.v,c.r,48),q96=quad(c.v,c.r,96),h2048=hamm(c.v,c.r,2048),h8192=hamm(c.v,c.r,8192),h32768=hamm(c.v,c.r,32768);out.push({...c,q24,q48,q96,h2048,h8192,h32768,conv:err(q48,q96),e2048:err(h2048,q96),e8192:err(h8192,q96),e32768:err(h32768,q96)})}
return out;};
const independent=()=>{
const PI=Math.PI;
function gl(n){const x=[],w=[];for(let i=1;i<=Math.ceil(n/2);i++){let z=Math.cos(PI*(i-.25)/(n+.5)),p=0,pp=0;for(let k=0;k<32;k++){let p0=1,p1=z;for(let j=2;j<=n;j++){let p2=((2*j-1)*z*p1-(j-1)*p0)/j;p0=p1;p1=p2;}p=p1;pp=n*(z*p1-p0)/(z*z-1);let nz=z-p/pp;if(Math.abs(nz-z)<2e-15){z=nz;break}z=nz;}let ww=2/((1-z*z)*pp*pp);x.push(-z);w.push(ww);if(Math.abs(z)>1e-14){x.push(z);w.push(ww)}}return {x,w}}
const gs=new Map([24,48,96].map(n=>[n,gl(n)]));
function geom(v,r,u,c){let alpha=r*r,a2=alpha*alpha,d=(1-u)+a2*u,hz=Math.sqrt((1-u)/d),hs=Math.sqrt(a2*u/d),vx=Math.sqrt((1-v)*(1+v));let hv=v*hz+vx*hs*c,nl=2*hv*hz-v;if(hv<=0||nl<=0)return [0,0];let gv=Math.hypot(alpha*Math.sqrt(Math.max(0,(1-v)*(1+v))),v),gl=Math.hypot(alpha*Math.sqrt(Math.max(0,(1-nl)*(1+nl))),nl),wt=2*nl*hv/(hz*(nl*gv+v*gl)),f=Math.pow(1-Math.min(1,hv),5);return [wt*(1-f),wt*f]}
function quad(v,r,n){const {x,w}=gs.get(n);let alpha=r*r,theta=Math.acos(v),ua,ub;function cdf(t){let q=Math.tan(t/2)**2;return q/(q+alpha*alpha)}ua=cdf(PI/2-theta);ub=cdf(PI/2+theta);let cuts=[0,ua,ub];for(let k=1;k<=12;k++){let a=10**(-k);if(a<ub)cuts.push(a);if(1-a<ub)cuts.push(1-a)}cuts=[...new Set(cuts.filter(a=>a>=0&&a<=ub))].sort((a,b)=>a-b);let A=0,B=0;const vx=Math.sqrt((1-v)*(1+v));for(let j=1;j<cuts.length;j++){let lo=cuts[j-1],hi=cuts[j],du=(hi-lo)/2;if(du<1e-16)continue;for(let i=0;i<n;i++){let u=(hi+lo)/2+du*x[i];let den=1-u+alpha*alpha*u,z=Math.sqrt((1-u)/den),h=Math.sqrt(alpha*alpha*u/den),phi=PI;if(vx>1e-15&&h>0){let q=v*(1-2*z*z)/(2*vx*h*z);phi=q>=1?0:q<=-1?PI:Math.acos(q)}else if(2*z*z<=1)phi=0;if(!phi)continue;for(let k=0;k<n;k++){let ph=phi*(1+x[k])/2,[a,b]=geom(v,r,u,Math.cos(ph));let q=w[i]*du*w[k]*phi/(2*PI);A+=q*a;B+=q*b}}}return [A,B]}
function rad(i){let u=0,a=.5;while(i){if(i&1)u+=a;a*=.5;i>>>=1}return u}
function hamm(v,r,n){let A=0,B=0;for(let i=0;i<n;i++){let [a,b]=geom(v,r,(i+.5)/n,Math.cos(2*PI*rad(i)));A+=a;B+=b}return [A/n,B/n]}
const err=(a,b)=>Math.max(Math.abs(a[0]-b[0]),Math.abs(a[1]-b[1]));

function direct(v,r,n){let {x,w}=gs.get(n),a=r*r,a2=a*a,vx=Math.sqrt(1-v*v),gv=Math.sqrt(a2+(1-a2)*v*v),A=0,B=0;for(let i=0;i<n;i++){let nl=(1+x[i])/2,ls=Math.sqrt(1-nl*nl),gl=Math.sqrt(a2+(1-a2)*nl*nl);for(let j=0;j<n;j++){let ph=PI*(x[j]+1)/2,lx=ls*Math.cos(ph),ly=ls*Math.sin(ph),hx=vx+lx,hy=ly,hz=v+nl,hs=Math.hypot(hx,hy,hz),nz=hz/hs,hv=(vx*hx+v*hz)/hs;let D=a2/(PI*(1+(a2-1)*nz*nz)**2),wt=D*nl/(2*(nl*gv+v*gl)),f=(1-Math.min(1,hv))**5,q=w[i]*w[j]*PI/2;A+=wt*(1-f)*q;B+=wt*f*q}}return [A,B]}
const rows=[];for(const v of [.078125,.265625,.515625,.765625,.984375])for(const r of [.515625,.765625,.984375]){const q=quad(v,r,96),d48=direct(v,r,48),d96=direct(v,r,96);rows.push({v,r,q,d48,d96,conv:err(d48,d96),error:err(q,d96)})}return rows;};
const rows=primary(),direct=independent();
if(rows.length!==60||direct.length!==15||rows.some(r=>!Number.isFinite(r.conv)||r.conv>1e-6)||direct.some(r=>!Number.isFinite(r.error)||r.error>1e-7)) throw new Error("quadrature convergence/cross-check failure");
console.log(JSON.stringify({rows,direct},null,2));
