function J(n,z){if(n<0)return ((-n)%2?-1:1)*J(-n,z);let t=1;for(let j=1;j<=n;j++)t*=z/(2*j);let a=t;for(let j=1;j<50;j++){t*=-(z*z/4)/(j*(n+j));a+=t;if(Math.abs(t)<1e-15)break}return a}
const sinc=z=>Math.abs(z)<1e-8?1:Math.sin(z)/z,dot=(a,b)=>a[0]*b[0]+a[1]*b[1];let seed=4811;function r(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
const mats=Array.from({length:12},()=>({k:[12+8*r(),5*(r()-.5)],q:[5*(r()-.5),5+6*r()],h:[6+7*r(),5*(r()-.5)],b:.7+2.5*r(),c:.4+2*r(),p:6*r(),s:6*r()}));
function terms(m){let t=[];for(let n=-14;n<=14;n++)for(let j=-14;j<=14;j++){let a=J(n,m.b)*J(j,m.c);if(Math.abs(a)>1e-15)t.push({f:[m.k[0]+n*m.q[0]+j*m.h[0],m.k[1]+n*m.q[1]+j*m.h[1]],a,p:n*m.p+j*m.s})}return t.sort((a,b)=>Math.abs(b.a)-Math.abs(a.a))}
function texture(m,x,y){return .5+.5*Math.cos(m.k[0]*x+m.k[1]*y+m.b*Math.sin(m.q[0]*x+m.q[1]*y+m.p)+m.c*Math.sin(m.h[0]*x+m.h[1]*y+m.s))}
function grid(N){let a=[];for(let i=0;i<N;i++)for(let j=0;j<N;j++)a.push([(i+.5)/N-.5,(j+.5)/N-.5,1/(N*N)]);return a}
let G4=[-.4305681557970263,-.1699905217924281,.1699905217924281,.4305681557970263],W4=[.1739274225687269,.3260725774312731,.3260725774312731,.1739274225687269];const gauss=G4.flatMap((x,i)=>G4.map((y,j)=>[x,y,W4[i]*W4[j]]));
function integrate(m,P,U,V,Q){let c=0;for(const [a,b,w] of Q)c+=w*texture(m,P[0]+a*U[0]+b*V[0],P[1]+a*U[1]+b*V[1]);return c}
function spec(t,U,V,K,adaptive){let q=t.map(t=>({...t,w:t.a*sinc(dot(t.f,U)/2)*sinc(dot(t.f,V)/2)}));if(adaptive)q.sort((a,b)=>Math.abs(b.w)-Math.abs(a.w));return q.slice(0,K)}
function ev(t,P){let s=0;for(const q of t)s+=q.w*Math.cos(dot(q.f,P)+q.p);return .5+.5*s}
const G8=[-.9602898564975363,-.7966664774136267,-.525532409916329,-.1834346424956498,.1834346424956498,.525532409916329,.7966664774136267,.9602898564975363].map(x=>x*.5),W8=[.1012285362903763,.2223810344533745,.3137066458778873,.362683783378362,.362683783378362,.3137066458778873,.2223810344533745,.1012285362903763].map(x=>x*.5);const gauss8=G8.flatMap((x,i)=>G8.map((y,j)=>[x,y,W8[i]*W8[j]]));const q12=grid(12);
const K=32;let data=[],oracleDiff=0;const q96=grid(96),q4=grid(4),q6=grid(6),q8=grid(8);
function zoom(){
 let rms=Array(6).fill(0),dr=Array(6).fill(0),max=Array(6).fill(0),count=0,dcount=0;
 for(let m of mats){let t=terms(m);for(let j=0;j<10;j++){let P=[r()*4,r()*4],ang=j*.34,u=[Math.cos(ang),Math.sin(ang)],v=[-u[1],u[0]],last=null;
 for(let q=0;q<100;q++){let w=.08+.012*q,U=u.map(x=>x*w),V=v.map(x=>x*w*.2),full=spec(t,U,V,1e4,false),exact=ev(full,P),sorted=full.slice().sort((a,b)=>Math.abs(b.w)-Math.abs(a.w)),tau=Math.abs(sorted[32].w);
 let tapered=p=>sorted.slice(0,32).map(x=>({...x,w:x.w*(1-(tau/Math.abs(x.w))**p)}));
 let e=[ev(full.slice(0,32),P),ev(sorted.slice(0,32),P),ev(tapered(4),P),ev(tapered(8),P),ev(full.slice(0,48),P),ev(full.slice(0,64),P)].map(x=>x-exact);
 count++;for(let i=0;i<e.length;i++){rms[i]+=e[i]*e[i];if(last){let d=e[i]-last[i];dr[i]+=d*d;max[i]=Math.max(max[i],Math.abs(d))}}if(last)dcount++;last=e;
 }
 }}
 return {names:["fixed32","hard32","taper4","taper8","fixed48","fixed64"],samples:count,rmse:rms.map(x=>Math.sqrt(x/count)),temporal:dr.map(x=>Math.sqrt(x/dcount)),max};
}
function rebase(){
 const F=Math.fround;
 const phases=x=>((x+Math.PI)%(2*Math.PI)+2*Math.PI)%(2*Math.PI)-Math.PI;
 let out={};
 for(const magnitude of [0,1e3,1e6,1e9]){
  let count=0,naive=0,rebased=0,maxRebased=0;
  for(let i=0;i<mats.length;i++){let t=terms(mats[i]),origin=[magnitude*(i+1),-magnitude*(i*.3+2)];for(let j=0;j<5;j++){
   let ang=j*.61+i*.37,dir=[Math.cos(ang),Math.sin(ang)],v=[-dir[1],dir[0]],w=[.08,.2,.5,.85,1.3][j];
   let f=spec(t,dir.map(x=>x*w),v.map(x=>x*w*.2),64,false).map(q=>({...q,base:phases(dot(q.f,origin)+q.p)}));
   for(let k=0;k<32;k++){
    let U=[r()*4,r()*4],world=[F(origin[0]+U[0]),F(origin[1]+U[1])],local=U.map(F);
    let ref=.5,raw=.5,rb=.5;
    for(const q of f){ref+=.5*q.w*Math.cos(dot(q.f,U)+q.base);
      const fq=q.f.map(F),w=F(q.w);
      raw+=.5*w*Math.cos(F(F(F(fq[0]*world[0])+F(fq[1]*world[1]))+F(q.p)));
      rb+=.5*w*Math.cos(F(F(F(fq[0]*local[0])+F(fq[1]*local[1]))+F(q.base)));
    }
    naive+=(raw-ref)**2;rebased+=(rb-ref)**2;maxRebased=Math.max(maxRebased,Math.abs(rb-ref));count++;
   }
  }}
  out[magnitude]={count,naiveRMSE:Math.sqrt(naive/count),rebasedRMSE:Math.sqrt(rebased/count),maxRebased};
 }
 return out;
}
if(process.argv.includes("--rebase")){console.log(JSON.stringify(rebase()));process.exit(0)}
if(process.argv.includes("--zoom")){console.log(JSON.stringify(zoom()));process.exit(0)}
for(let mi=0;mi<mats.length;mi++){let m=mats[mi],t=terms(m);for(let j=0;j<5;j++){let ang=j*.61+mi*.37,u=[Math.cos(ang),Math.sin(ang)],v=[-u[1],u[0]],s=[.08,.2,.5,.85,1.3][j];let U=u.map(x=>x*s),V=v.map(x=>x*s*(j%2?.15:1)),a=spec(t,U,V,K,true),b=spec(t,U,V,K,false),full=spec(t,U,V,1e4,false);for(let k=0;k<32;k++){let P=[r()*4,r()*4],R=[P[0]+.013,P[1]-.009];let oracle=[integrate(m,P,U,V,q96),integrate(m,R,U,V,q96)],exact=[ev(full,P),ev(full,R)];oracleDiff=Math.max(oracleDiff,...oracle.map((x,i)=>Math.abs(x-exact[i])));data.push({m,U,V,P,R,a,b,b48:full.slice(0,48),b64:full.slice(0,64),exact})}}}
let methods={};for(const [name,Q] of Object.entries({grid16:q4,gauss16:gauss,grid36:q6,grid64:q8,gauss64:gauss8,grid144:q12}))methods[name]=d=>[integrate(d.m,d.P,d.U,d.V,Q),integrate(d.m,d.R,d.U,d.V,Q)];methods.fixed=d=>[ev(d.b,d.P),ev(d.b,d.R)];methods.adaptive=d=>[ev(d.a,d.P),ev(d.a,d.R)];methods.fixed48=d=>[ev(d.b48,d.P),ev(d.b48,d.R)];methods.fixed64=d=>[ev(d.b64,d.P),ev(d.b64,d.R)];let stats={};for(let [k,f] of Object.entries(methods)){let e=0,dt=0,max=0;for(let d of data){let v=f(d),a=v[0]-d.exact[0],b=v[1]-d.exact[1];e+=a*a+b*b;dt+=(b-a)**2;max=Math.max(max,Math.abs(a),Math.abs(b))}let st=Date.now(),sum=0;for(let i=0;i<15;i++)for(let d of data)sum+=f(d)[0];stats[k]={rmse:Math.sqrt(e/(2*data.length)),temporalRMSE:Math.sqrt(dt/data.length),max,ms:Date.now()-st,sum}}
console.log(JSON.stringify({pairs:data.length,oracleDiff,stats}))
