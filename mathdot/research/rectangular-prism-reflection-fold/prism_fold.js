// node prism_fold.js. Internal ray parameterized by signed slopes dx/dz,dy/dz; all local.
function optical(ci,eta){let t=eta*eta*(1-ci*ci);if(t>=1)return [1,1];let ct=Math.sqrt(1-t),rs=(eta*ci-ct)/(eta*ci+ct),rp=(ci-eta*ct)/(ci+eta*ct);return [rs*rs,rp*rp]}
function axis(x,w,s,D,u=Number.EPSILON/2,limit=1e-3,round=Math.fround){
 let r=u<1e-12?x/w:round(x/w),k=u<1e-12?s*(D/w):round(s*round(D/w));
 let q=u<1e-12?r+k:round(r+k),err=8*u*(Math.abs(r)+Math.abs(k)+1);
 if(!Number.isFinite(q)||Math.abs(q)>2**40||err>limit||Math.abs(q-Math.round(q))<=err)return null;
 let j=Math.floor(q),f=q-j,odd=Math.abs(j%2)===1;
 return {pos:(odd?1-f:f)*w,count:Math.abs(j),sign:odd?-1:1,err};
}
function fast(g,u=Number.EPSILON/2){
 let {x,y,W,H,D,sx,sy,eta,sigma}=g;
 if(![x,y,W,H,D,sx,sy,eta,sigma].every(Number.isFinite)||!(x>0&&x<W&&y>0&&y<H&&D>0&&eta>1&&eta<3&&sigma>=0))return {kind:'domain'};
 let A=axis(x,W,sx,D,u),B=axis(y,H,sy,D,u);
 if(!A||!B)return {kind:'parity'};
 let n2=1+sx*sx+sy*sy,n=Math.sqrt(n2),eta2=eta*eta;
 let tx=eta2*(1+sy*sy)/n2,ty=eta2*(1+sx*sx)/n2,tz=eta2*(sx*sx+sy*sy)/n2;
 let margin=32*u*Math.max(1,tx,ty,tz);if(tz>=1-margin)return {kind:'end_tir'};
 if((A.count&&Math.abs(tx-1)<=margin)||(B.count&&Math.abs(ty-1)<=margin))return {kind:'critical'};
 let partialX=A.count&&tx<1,partialY=B.count&&ty<1;
 if((partialX&&sy!==0)||(partialY&&sx!==0))return {kind:'nonplanar_partial'};
 let [ex,ep]=optical(1/n,eta),Ts=1-ex,Tp=1-ep;
 let rs=1,rp=1;
 if(partialX){let [a,b]=optical(Math.abs(sx)/n,eta);rs=a**A.count;rp=b**A.count}
 if(partialY){let [a,b]=optical(Math.abs(sy)/n,eta);rs=a**B.count;rp=b**B.count}
 let length=D*n,abs=Math.exp(-sigma*length),energy=.5*(rs*Ts+rp*Tp)*abs;
 return {kind:partialX||partialY?'planar_partial':'tir_or_no_side',x:A.pos,y:B.pos,nx:A.count,ny:B.count,dx:eta*sx*A.sign/n,dy:eta*sy*B.sign/n,dz:Math.sqrt(1-tz),length,energy,coordBound:Math.max(A.err,B.err)};
}
// Independent event-by-event wall intersections, actual Fresnel power accumulation.
// Only accepted modes: nonplanar TIR side reflection leaves unpolarized state unpolarized.
function trace(g,maxEvents=1e6){
 let {x,y,W,H,D,sx,sy,eta,sigma}=g,z=0,ux=sx,uy=sy,n=Math.hypot(1,sx,sy),nx=0,ny=0,es=.5,ep=.5,length=0;
 for(let e=0;e<maxEvents;e++){
  let tx=ux>0?(W-x)/ux:ux<0?-x/ux:Infinity,ty=uy>0?(H-y)/uy:uy<0?-y/uy:Infinity,tz=D-z;
  if(tz<=tx&&tz<=ty){x+=ux*tz;y+=uy*tz;length+=tz*n;let [a,b]=optical(1/n,eta);return {x,y,nx,ny,dx:eta*ux/n,dy:eta*uy/n,dz:Math.sqrt(Math.max(0,1-eta*eta*(ux*ux+uy*uy)/(n*n))),length,energy:(es*(1-a)+ep*(1-b))*Math.exp(-sigma*length)}}
  let t=Math.min(tx,ty);if(!(t>=0&&Number.isFinite(t)))return null;
  x+=ux*t;y+=uy*t;z+=t;length+=t*n;
  // For exact simultaneous ideal orthogonal planes, both direction flips commute.
  if(tx<=ty){x=ux>0?W:0;let [a,b]=optical(Math.abs(ux)/n,eta);es*=a;ep*=b;ux=-ux;nx++}
  if(ty<=tx){y=uy>0?H:0;let [a,b]=optical(Math.abs(uy)/n,eta);es*=a;ep*=b;uy=-uy;ny++}
 }
 return null;
}
let seed=558112;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
let S={cases:0,kinds:{},accepted:0,referenceFails:0,maxCoord:0,maxDir:0,maxLengthRel:0,maxEnergyAbs:0,maxEnergyRelVisible:0,countMismatch:0,bounces:0,maxBounces:0,zeroBounce:0,partialCounter:null,partialTIRCounter:null,fp32:{cases:0,accepted:0,rejected:0,maxCoord:0,parityMismatch:0,boundViolation:0},exactDyadic:{cases:0,accepted:0,parityMismatch:0,maxCoord:0}};
function trial(g){let a=fast(g);S.cases++;S.kinds[a.kind]=(S.kinds[a.kind]||0)+1;
 if(a.kind!=='planar_partial'&&a.kind!=='tir_or_no_side')return;
 S.accepted++;let b=trace(g);if(!b){S.referenceFails++;return}
 let coord=Math.max(Math.abs(a.x-b.x)/g.W,Math.abs(a.y-b.y)/g.H),dir=Math.max(Math.abs(a.dx-b.dx),Math.abs(a.dy-b.dy),Math.abs(a.dz-b.dz));
 S.maxCoord=Math.max(S.maxCoord,coord);S.maxDir=Math.max(S.maxDir,dir);S.maxLengthRel=Math.max(S.maxLengthRel,Math.abs(a.length-b.length)/a.length);S.maxEnergyAbs=Math.max(S.maxEnergyAbs,Math.abs(a.energy-b.energy));if(b.energy>1e-9)S.maxEnergyRelVisible=Math.max(S.maxEnergyRelVisible,Math.abs(a.energy-b.energy)/b.energy);
 if(a.nx!==b.nx||a.ny!==b.ny)S.countMismatch++;
 let cnt=a.nx+a.ny;S.bounces+=cnt;S.maxBounces=Math.max(S.maxBounces,cnt);if(!cnt)S.zeroBounce++;
 if(a.kind==='planar_partial'&&a.energy>1e-5){
  let n=Math.hypot(1,g.sx,g.sy),[r1,r2]=optical(Math.hypot(g.sx,g.sy)/n,g.eta),[e1,e2]=optical(1/n,g.eta);
  let scalar=((r1+r2)/2)**cnt*(1-(e1+e2)/2)*Math.exp(-g.sigma*a.length);
  let wrongTIR=(1-(e1+e2)/2)*Math.exp(-g.sigma*a.length);
  let err=Math.abs(scalar-a.energy)/a.energy,err2=Math.abs(wrongTIR-a.energy);
  if(!S.partialCounter||err>S.partialCounter.err)S.partialCounter={g,cnt,analytic:a.energy,scalar,err};
  if(!S.partialTIRCounter||err2>S.partialTIRCounter.err)S.partialTIRCounter={g,cnt,analytic:a.energy,wrongTIR,err:err2}
 }
 // FP32 position arithmetic only, quantize inputs first; compare to binary64 at same represented inputs.
 let f=Object.fromEntries(Object.entries(g).map(([k,v])=>[k,Math.fround(v)]));let p=fast(f,2**-24),r=fast(f);S.fp32.cases++;
 if(!['tir_or_no_side','planar_partial'].includes(p.kind)||!['tir_or_no_side','planar_partial'].includes(r.kind)){S.fp32.rejected++;return}
 S.fp32.accepted++;let er=Math.max(Math.abs(p.x-r.x)/f.W,Math.abs(p.y-r.y)/f.H);S.fp32.maxCoord=Math.max(S.fp32.maxCoord,er);if(p.nx!==r.nx||p.ny!==r.ny)S.fp32.parityMismatch++;if(er>p.coordBound+1e-12)S.fp32.boundViolation++;
}
for(let i=0;i<1800;i++){let W=.25+2*rnd(),H=.25+2*rnd(),eta=1.15+.65*rnd(),D=10**(-1+4*rnd());trial({x:W*(.01+.98*rnd()),y:H*(.01+.98*rnd()),W,H,D,sx:2*rnd()-1,sy:i%4===0?0:2*rnd()-1,eta,sigma:.001*rnd()})}
for(let i=0;i<100;i++){let eta=1.45+.2*rnd(),W=1,H=1,D=1000+49000*rnd(),sx=.35*(2*rnd()-1),sy=.35*(2*rnd()-1);trial({x:rnd(),y:rnd(),W,H,D,sx,sy,eta,sigma:rnd()*1e-5})}
for(let i=0;i<150;i++){let eta=1.02+.28*rnd(),sx=.6+1.5*rnd();trial({x:.05+.9*rnd(),y:.5,W:1,H:1,D:1+8*rnd(),sx,sy:0,eta,sigma:0})}
// Independent exact rational parity for dyadic coordinate arithmetic, W=1.
function rationalAxis(x,s,D,scale){let den=BigInt(scale)**2n,num=BigInt(x)*BigInt(scale)+BigInt(s)*BigInt(D);let k=num/den;if(num<0n&&num%den!==0n)k--;let f=num-k*den,odd=(k<0n?-k:k)%2n===1n;return {count:Number(k<0n?-k:k),pos:Number(odd?den-f:f)/Number(den)}}
for(let i=0;i<2500;i++){let q=1024,x=1+Math.floor(rnd()*(q-2)),s=Math.floor((rnd()*2-1)*q),D=1+Math.floor(rnd()*q*1e5);let r=rationalAxis(x,s,D,q),p=axis(x/q,1,s/q,D/q);S.exactDyadic.cases++;if(!p)continue;S.exactDyadic.accepted++;if(r.count!==p.count)S.exactDyadic.parityMismatch++;S.exactDyadic.maxCoord=Math.max(S.exactDyadic.maxCoord,Math.abs(r.pos-p.pos))}
S.adversarial=[];
for(let delta of [0,2**-42,-(2**-42),2**-24,-(2**-24),.001,-.001]){
 let x=.25+delta,D=.75,g={x,y:.37,W:1,H:1,D,sx:1,sy:0,eta:1.1,sigma:0};
 let f=Object.fromEntries(Object.entries(g).map(([k,v])=>[k,Math.fround(v)]));
 S.adversarial.push({case:'endpoint',delta,double:fast(g).kind,floatPositionGuard:fast(f,2**-24).kind});
}
let xx=Math.fround(.249),dd=Math.fround(100000.75),qExact=xx+dd,qFloat=Math.fround(xx+dd);
S.adversarial.push({case:'large-coordinate FP32 parity',qExact,qFloat,exactParity:Math.floor(qExact)%2,floatParity:Math.floor(qFloat)%2,guardRejected:axis(xx,1,1,dd,2**-24)===null});
for(let delta of [0,Number.EPSILON*2,-Number.EPSILON*2,1e-9,-1e-9]){
 let eta=Math.sqrt(1.25)+delta;let g={x:.2,y:.37,W:1,H:1,D:3,sx:.5,sy:0,eta,sigma:0};
 S.adversarial.push({case:'side critical',delta,guard:fast(g).kind});
}
console.log(JSON.stringify(S,null,2));