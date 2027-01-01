const L=Array.from({length:401},(_,i)=>380+i);
const bell=(l,m,a,b)=>Math.exp(-.5*((l-m)*(l<m?a:b))**2);
const xyz=L.map(l=>[1.056*bell(l,599.8,.0264,.0323)+.362*bell(l,442,.0624,.0374)-.065*bell(l,501.1,.049,.0382),.821*bell(l,568.8,.0213,.0247)+.286*bell(l,530.9,.0613,.0322),1.217*bell(l,437,.0845,.0278)+.681*bell(l,459,.0385,.0725)]);
const matrix=[[3.2406,-1.5372,-.4986],[-.9689,1.8758,.0415],[.0557,-.204,1.057]];
const rgb=matrix.map(row=>xyz.map(v=>v.reduce((s,x,i)=>s+x*row[i],0)));
for(let c=0;c<3;c++){const sum=rgb[c].reduce((a,b)=>a+b,0);rgb[c]=rgb[c].map(x=>x/sum)}
const white=new Array(L.length).fill(1);
const integ=(p,r=white)=>rgb.map(c=>c.reduce((s,x,i)=>s+x*p[i]*r[i],0));
const clamp=x=>Math.max(0,Math.min(1,x));
const srgb=x=>{x=clamp(x);return x<=.0031308?12.92*x:1.055*x**(1/2.4)-.055;};
// Authored Planckian spectrum, scale by max incident RGB channel (same peak channel exposure).
const planck=T=>{const p=L.map(l=>1/((l/550)**5*Math.expm1(14387768.77/(l*T))));const max=Math.max(...integ(p));return p.map(x=>x/max)};
const pairs=[["bubble",1.33,1.0],["oil-water",1.46,1.33],["oxide-dielectric-proxy",2.10,1.55],["lacquer-dielectric-proxy",1.65,2.15]];
const reference=(th,n1,n2,c)=>{const s2=1-c*c,cf=Math.sqrt(1-s2/(n1*n1)),cb=Math.sqrt(1-s2/(n2*n2));const ap=(n1*c-cf)/(n1*c+cf),bp=(n2*cf-n1*cb)/(n2*cf+n1*cb),as=(c-n1*cf)/(c+n1*cf),bs=(n1*cf-n2*cb)/(n1*cf+n2*cb);return L.map(l=>{const phase=Math.cos(4*Math.PI*n1*th*cf/l);const r=(a,b)=>(a*a+b*b+2*a*b*phase)/(1+a*a*b*b+2*a*b*phase);return .5*(r(ap,bp)+r(as,bs))});};
const temps=[1900,2150,2600,3200,3600,4500,5500,6200,8000,10000];
// Established lookup in reciprocal temperature with five explicit blackbody nodes. This averages linear radiance, not an inferred SPD.
const bakeTemps=[1800,2600,4000,6500,11000], bake=bakeTemps.map(T=>planck(T));
const seq=temps.map(T=>{let k=0;while(k<bakeTemps.length-2&&T>bakeTemps[k+1])k++;const a=(1/T-1/bakeTemps[k])/(1/bakeTemps[k+1]-1/bakeTemps[k]);return {T,p:planck(T),k,a}});
const out=seq.map(q=>{const exact=integ(q.p),mix=bake[q.k].map((v,i)=>(1-q.a)*v+q.a*bake[q.k+1][i]),mixed=integ(mix);let bound=rgb.map((w,c)=>{if(mixed[c]<=1e-4)return null;const k=exact[c]/mixed[c];let pos=0,neg=0;for(let i=0;i<w.length;i++){let a=w[i]*(q.p[i]-k*mix[i]);if(a>0)pos+=a;else neg-=a;}return Math.max(pos,neg)});return {T:q.T,incident:exact,mixed,bound}});console.log(JSON.stringify(out,null,2));
