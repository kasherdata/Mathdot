
const ANGLES=[.05,1/7,.25,.5,.75,1],ROUGH=[.15,.3,.55,.8,1];
const MATERIALS=[
{name:'high_f0',n:[.22,.65,1.3],k:[3.8,2.9,2.0]},
{name:'mid_f0',n:[2.5,2.9,3.2],k:[3.4,2.8,2.4]},
{name:'low_f0',n:[1.5,1.9,2.3],k:[.4,.7,1.1]},
{name:'mixed_channels',n:[.18,1.2,2.8],k:[4.4,.8,2.1]},
{name:'edge_negative',n:[.9,.24,1.8],k:[1.1,1.1,1.6]}
];
const clamp=(v,a,b)=>Math.min(b,Math.max(a,v));
function conductor(n,k,c){c=clamp(c,0,1);let u=1-c*c,x=n*n-k*k-u,y=Math.hypot(x,2*n*k),a=Math.sqrt(Math.max(0,(y+x)/2)),t1=y+c*c,t2=2*c*a,rs=(t1-t2)/(t1+t2),t3=c*c*y+u*u,t4=t2*u,rp=rs*(t3-t4)/(t3+t4);return (rs+rp)/2;}
const F=(m,c)=>m.n.map((n,i)=>conductor(n,m.k[i],c));
function coef(f0,edge){let p=(1/7)*(6/7)**6;return clamp((f0+(1-f0)*(6/7)**5-edge)/p,-5*(1-f0),f0/p+4*(1-f0));}
function schlick(f0,c){return f0+(1-f0)*(1-c)**5;}
function corrected(f0,a,c){return clamp(schlick(f0,c)-a*c*(1-c)**6,0,1);}
for(let m of MATERIALS){m.f0=F(m,1);m.edge=F(m,1/7);m.a=m.f0.map((f,i)=>coef(f,m.edge[i]));}
const cache=new Map();
function gauss(n){if(cache.has(n))return cache.get(n);let out=[];for(let i=0;i<Math.ceil(n/2);i++){let z=Math.cos(Math.PI*(i+.75)/(n+.5)),d=0;for(let j=0;j<64;j++){let p=1,q=z;for(let k=2;k<=n;k++){let t=((2*k-1)*z*q-(k-1)*p)/k;p=q;q=t;}d=n*(z*q-p)/(z*z-1);let nz=z-q/d;if(Math.abs(nz-z)<2e-15){z=nz;break;}z=nz;}let w=2/((1-z*z)*d*d);out.push([z,w]);if(z!==0&&i*2+1!==n)out.push([-z,w]);}cache.set(n,out);return out;}
function integrate(v,r,n){let a=r*r,a2=a*a,vx=Math.sqrt(1-v*v),k=a/2,dv=v*(1-k)+k,theta=Math.acos(v),cdf=t=>{let q=Math.tan(t/2)**2;return q/(q+a2);},end=cdf(Math.PI/2+theta),cuts=[0,cdf(Math.PI/2-theta),end];for(let j=1;j<11;j++){let p=10**(-j);if(p<end)cuts.push(p);if(1-p<end)cuts.push(1-p);}cuts=[...new Set(cuts)].sort((a,b)=>a-b);let G=gauss(n),A=0,B=0,C=0,physical=MATERIALS.map(()=>[0,0,0]);
for(let j=1;j<cuts.length;j++){let du=(cuts[j]-cuts[j-1])/2;if(du<1e-16)continue;for(let [x,wx] of G){let u=(cuts[j]+cuts[j-1])/2+du*x,den=(1-u)+a2*u,hz=Math.sqrt((1-u)/den),hs=Math.sqrt(a2*u/den),q0=v*(hz*hz-hs*hs),q1=2*vx*hs*hz,phi=q1>0?Math.acos(clamp(-q0/q1,-1,1)):q0>0?Math.PI:0;if(phi<=0)continue;for(let [p,wp]of G){let hv=clamp(v*hz+vx*hs*Math.cos(phi*(1+p)/2),0,1),nl=2*hv*hz-v;if(nl<=0||hv<=0)continue;let w=wx*wp*du*phi/(2*Math.PI)*nl*hv/(hz*dv*(nl*(1-k)+k)),m=1-hv;A+=w*m**5;B+=w;C+=w*hv*m**6;for(let i=0;i<MATERIALS.length;i++)for(let c=0;c<3;c++)physical[i][c]+=w*conductor(MATERIALS[i].n[c],MATERIALS[i].k[c],hv);}}}
return {A,B,C,physical};}
function envRef(v,r){let x=integrate(v,r,32),y=integrate(v,r,64),diff=(a,b)=>Math.max(Math.abs(a.A-b.A),Math.abs(a.B-b.B),Math.abs(a.C-b.C),...a.physical.flat().map((z,i)=>Math.abs(z-b.physical.flat()[i]))),e=diff(x,y),last=e;if(e>2e-7){let z=integrate(v,r,128);last=diff(y,z);y=z;}let {A,B,C,physical}=y;return{v,r,convergence:last,A,B,C,materials:MATERIALS.map((m,i)=>{let K=m.f0.map(f=>1+f*(1/B-1));return{name:m.name,legacy:m.f0.map((f,c)=>K[c]*(f*B+(1-f)*A)),corrected:m.f0.map((f,c)=>K[c]*(f*B+(1-f)*A-m.a[c]*C)),physical:physical[i].map((f,c)=>f*K[c]),single:physical[i]};})};}
function reference(){let direct=[],env=[];for(let v of ANGLES){direct.push({v,materials:MATERIALS.map(m=>({name:m.name,legacy:m.f0.map(f=>schlick(f,v)),corrected:m.f0.map((f,c)=>corrected(f,m.a[c],v)),physical:F(m,v)}))});for(let r of ROUGH)env.push(envRef(v,r));}return {angles:ANGLES,roughness:ROUGH,materials:MATERIALS,direct,env};}

console.log(JSON.stringify(reference(),null,2));
