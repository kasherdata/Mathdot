// Bounded local plane-wave envelope specialist; visual displacement, not fluid solver.
// Analytic exact direct wave baseline. No empirical thresholds fitted to output.
const LIMIT=0.001, RX=0.5, RY=0.5, RT=0.25, BIN=0.20, MIN=8;
function rng(seed){let x=seed|0;return()=>{x^=x<<13;x^=x>>>17;x^=x<<5;return(x>>>0)/4294967296}}
function modes(seed,family){
 const r=rng(seed),m=[];
 for(let i=0;i<192;i++){
  let g=i%8,kx,ky;
  if(family==="clustered"||family==="mixed"&&i<96){
   kx=(3+g)*BIN+(r()-.5)*.06;ky=(2+(g%3))*BIN+(r()-.5)*.06;
  }else if(family==="wide"){
   kx=(3+g)*BIN+(r()-.5)*.4;ky=(2+(g%3))*BIN+(r()-.5)*.4;
  }else {kx=1+8*r();ky=-4+8*r()}
  const a=.005+.095*r(),phase=6.283185307179586*r();
  m.push({kx,ky,w:Math.hypot(kx,ky),a,phase})
 }
 return m
}
function direct(m,x,y,t){
 let h=0,gx=0,gy=0;
 for(const q of m){const p=q.kx*x+q.ky*y-q.w*t+q.phase,s=Math.sin(p),c=Math.cos(p);h+=q.a*c;gx-=q.a*q.kx*s;gy-=q.a*q.ky*s}
 return [h,gx,gy]
}
// polynomial P(z)=sum a exp(i phase) (1+i delta dot z-(delta dot z)^2/2)
const exps=[[0,0,0],[1,0,0],[0,1,0],[0,0,1],[2,0,0],[0,2,0],[0,0,2],[1,1,0],[1,0,1],[0,1,1]];
function construct(m,scale=1){
 const map=new Map(),groups=[],fallback=[];
 for(const q of m){let kx=Math.round(q.kx/BIN)*BIN,ky=Math.round(q.ky/BIN)*BIN,key=kx+":"+ky;
  if(!map.has(key))map.set(key,{kx,ky,w:Math.hypot(kx,ky),m:[]});map.get(key).m.push(q)}
 for(const g of map.values()){
  let hr=0,gr=0,ay=0,ag=0;
  const re=Array(10).fill(0),im=Array(10).fill(0);
  for(const q of g.m){
   let dx=q.kx-g.kx,dy=q.ky-g.ky,dt=g.w-q.w;
   let b=scale*(RX*Math.abs(dx)+RY*Math.abs(dy)+RT*Math.abs(dt));
   let r3=b*b*b/6,r2=b*b/2;
   hr+=q.a*r3;
   gr+=q.a*(Math.hypot(g.kx,g.ky)*r3+Math.hypot(dx,dy)*r2);
   ay+=q.a;ag+=q.a*Math.hypot(q.kx,q.ky);
   const a=q.a*Math.cos(q.phase),c=q.a*Math.sin(q.phase);
   const vals=[1,dx,dy,dt,-dx*dx/2,-dy*dy/2,-dt*dt/2,-dx*dy,-dx*dt,-dy*dt];
   for(let j=0;j<10;j++){
    // Linear terms multiplied by i; quadratic signed real factors.
    if(j>=1&&j<=3){re[j]-=c*vals[j];im[j]+=a*vals[j]}
    else{re[j]+=a*vals[j];im[j]+=c*vals[j]}
   }
  }
  if(g.m.length>=MIN&&hr<=LIMIT*ay&&gr<=LIMIT*ag)groups.push({...g,re,im,hr,gr});
  else fallback.push(...g.m);
 }
 return {groups,fallback,hr:groups.reduce((s,g)=>s+g.hr,0),gr:groups.reduce((s,g)=>s+g.gr,0),scale};
}
function approx(P,m,x,y,t){
 if(Math.abs(x)>RX*P.scale||Math.abs(y)>RY*P.scale||Math.abs(t)>RT*P.scale)return direct(m,x,y,t);
 let [h,gx,gy]=direct(P.fallback,x,y,t);
 const v=[1,x,y,t,x*x,y*y,t*t,x*y,x*t,y*t],vx=[0,1,0,0,2*x,0,0,y,t,0],vy=[0,0,1,0,0,2*y,0,x,0,t];
 for(const g of P.groups){
  let a=0,b=0,ax=0,bx=0,ay=0,by=0;
  for(let j=0;j<10;j++){a+=v[j]*g.re[j];b+=v[j]*g.im[j];ax+=vx[j]*g.re[j];bx+=vx[j]*g.im[j];ay+=vy[j]*g.re[j];by+=vy[j]*g.im[j]}
  let phi=g.kx*x+g.ky*y-g.w*t,c=Math.cos(phi),s=Math.sin(phi);
  h+=c*a-s*b;
  gx+=c*(ax-g.kx*b)-s*(bx+g.kx*a);
  gy+=c*(ay-g.ky*b)-s*(by+g.ky*a);
 }
 return [h,gx,gy]
}
function truncate(m){
 let h=m.reduce((s,q)=>s+q.a,0)*LIMIT,g=m.reduce((s,q)=>s+q.a*Math.hypot(q.kx,q.ky),0)*LIMIT;
 let removed=new Set();
 for(const q of m.slice().sort((a,b)=>a.a-b.a)){let ag=q.a*Math.hypot(q.kx,q.ky);if(q.a<=h&&ag<=g){removed.add(q);h-=q.a;g-=ag}}
 return m.filter(q=>!removed.has(q))
}
function evalAll(){
 let out=[];
 for(const family of ["clustered","mixed","wide","dispersed"])for(const scale of [1,4])for(const seed of [173,571,1091,3011]){
  let m=modes(seed,family),P=construct(m,scale),T=truncate(m),r=rng(seed+981);
  let maxH=0,maxG=0,sumH=0,sumG=0,maxTH=0,maxTG=0,violations=0;
  for(let i=0;i<512;i++){
   let x=(r()*2-1)*RX*scale,y=(r()*2-1)*RY*scale,t=(r()*2-1)*RT*scale;
   if(i<8){x=(i&1?1:-1)*RX*scale;y=(i&2?1:-1)*RY*scale;t=(i&4?1:-1)*RT*scale}
   let a=direct(m,x,y,t),b=approx(P,m,x,y,t),d=direct(T,x,y,t);
   let eh=Math.abs(a[0]-b[0]),eg=Math.hypot(a[1]-b[1],a[2]-b[2]);
   maxH=Math.max(maxH,eh);maxG=Math.max(maxG,eg);sumH+=eh*eh;sumG+=eg*eg;
   maxTH=Math.max(maxTH,Math.abs(a[0]-d[0]));maxTG=Math.max(maxTG,Math.hypot(a[1]-d[1],a[2]-d[2]));
   // Binary64 experiment only, not outward floating-point bound.
   if(eh>P.hr+1e-12||eg>P.gr+1e-12)violations++;
  }
  const outside=approx(P,m,scale*RX+.01,0,0),ref=direct(m,scale*RX+.01,0,0);
  if(outside.some((x,i)=>x!==ref[i]))throw Error("fallback");
  // Independently difference the candidate height to ensure derivative is its derivative.
  let fd=0;
  for(let i=0;i<32;i++){let x=(r()*2-1)*RX*scale*.9,y=(r()*2-1)*RY*scale*.9,t=(r()*2-1)*RT*scale*.9,e=1e-6;
   let c=approx(P,m,x,y,t),dx=(approx(P,m,x+e,y,t)[0]-approx(P,m,x-e,y,t)[0])/(2*e),dy=(approx(P,m,x,y+e,t)[0]-approx(P,m,x,y-e,t)[0])/(2*e);
   fd=Math.max(fd,Math.hypot(dx-c[1],dy-c[2]))}
  out.push({family,scale,seed,groups:P.groups.length,modes:192,fallback:P.fallback.length,trigPairCalls:P.fallback.length+P.groups.length,truncateCalls:T.length,boundH:P.hr,boundG:P.gr,maxH,maxG,rmseH:Math.sqrt(sumH/512),rmseG:Math.sqrt(sumG/512),maxTH,maxTG,violations,fd})
 }
 return out
}
function bench(){let out=[];for(let family of ["clustered","mixed","wide","dispersed"]){let m=modes(881,family),P=construct(m),r=rng(1919),points=Array.from({length:12000},()=>[(r()*2-1)*RX,(r()*2-1)*RY,(r()*2-1)*RT]);let checksum=0,times={direct:[],approx:[]};let fns={direct:([x,y,t])=>direct(m,x,y,t),approx:([x,y,t])=>approx(P,m,x,y,t)};for(let order of [["direct","approx"],["approx","direct"],["direct","approx"],["approx","direct"],["direct","approx"],["approx","direct"]])for(let name of order){let start=Date.now();let sum=0;for(let p of points){let a=fns[name](p);sum+=a[0]+a[1]+a[2]}times[name].push(Date.now()-start);checksum+=sum}out.push({family,times,checksum,calls:P.groups.length+P.fallback.length})}return out}
console.log(JSON.stringify(bench(),null,2));
