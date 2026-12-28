// Fixed 16x16 BC5 filter-aware research fixture; no file writes, no engine APIs.
// Run: node fixture.mjs > result.json (wall timings vary).

const PI=Math.PI, W=16,H=16,N=W*H,clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
function rng(seed){let s=seed>>>0;return ()=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return s/4294967296;};}
function normal(x,y){let z=Math.sqrt(Math.max(0,1-x*x-y*y)),norm=Math.sqrt(x*x+y*y+z*z);return [x/norm,y/norm,z/norm];}
const loss=(a,b)=>Math.max(0,1-(a[0]*b[0]+a[1]*b[1]+a[2]*b[2]));
function lossXY(x,y,b){let z=Math.sqrt(Math.max(0,1-x*x-y*y)),n=Math.sqrt(x*x+y*y+z*z);return Math.max(0,1-(x*b[0]+y*b[1]+z*b[2])/n);}
function angle(x){return Math.acos(clamp(1-x,-1,1))*180/PI;}
const signed=q=>2*q/255-1;
function source(family,seed){let r=rng(seed),a=2*PI*r(),b=2*PI*r(),rot=2*PI*r(),c=Math.cos(rot),s=Math.sin(rot),amp=.8+.2*r(),out=new Uint8Array(2*N);
 for(let y=0;y<H;y++)for(let x=0;x<W;x++){let u=x/W,v=y/H,p,q;
  if(family==="smooth"){p=.22*Math.sin(2*PI*(u+v)+a);q=.28*Math.cos(2*PI*(v-.5*u)+b);}
  else if(family==="ridge"){p=.88*Math.sin(2*PI*(3*u+v)+a);q=.10*Math.sin(2*PI*(v-u)+b);}
  else if(family==="stone"){p=.42*Math.sin(2*PI*(2*u+v)+a)+.16*Math.cos(2*PI*(7*u-3*v)+b);q=.40*Math.cos(2*PI*(u+3*v)+b)+.14*Math.sin(2*PI*(5*v+u)+a);}
  else if(family==="grazing"){let phi=a+.45*Math.sin(2*PI*u+b)+1.3*v,rr=.94+.055*Math.sin(2*PI*(2*u-v)+b);p=rr*Math.cos(phi);q=rr*Math.sin(phi);}
  else if(family==="checker"){let sign=((x+y+Math.floor(a))&1)?1:-1;p=.92*sign;q=.25*Math.sin(2*PI*u+b);}
  else if(family==="noise"){let phi=2*PI*r(),rr=Math.sqrt(r())*.99;p=rr*Math.cos(phi);q=rr*Math.sin(phi);}
  else if(family==="flat"){p=.012*Math.sin(2*PI*u+a)+.001;q=.008*Math.cos(2*PI*v+b)-.002;}
  else if(family==="seam"){let sign=(u+v<.9+.1*Math.sin(a))?1:-1;p=.79*sign+.05*Math.sin(2*PI*u+b);q=.32*Math.cos(2*PI*v+a);}
  else if(family==="horizon_spike"){amp=1;let phi=2*PI*r(),rr=.997+.0029*r();p=rr*Math.cos(phi);q=rr*Math.sin(phi);}else if(family==="block_seams"){amp=1;let phi=a+((Math.floor(x/4)+Math.floor(y/4))%2?2.3:-1.1)+.05*Math.sin(2*PI*x/4+b);p=.96*Math.cos(phi);q=.96*Math.sin(phi);}else if(family==="impulse"){amp=1;if(x%4===1&&y%4===2){let phi=2*PI*r();p=.995*Math.cos(phi);q=.995*Math.sin(phi);}else{p=.025*Math.sin(2*PI*u+a);q=.02*Math.cos(2*PI*v+b);}}else if(family==="grazing_flat"){amp=1;let phi=a+.012*Math.sin(2*PI*u+b),rr=.985+.013*Math.sin(2*PI*v+a);p=rr*Math.cos(phi);q=rr*Math.sin(phi);}else if(family==="coherent_horizon_steps"){amp=1;let phi=a+((Math.floor(x/4)+Math.floor(y/4))%2?PI:0)+.035*Math.sin(2*PI*x/4+b),rr=.9995+.0004*Math.sin(2*PI*y/4+a);p=rr*Math.cos(phi);q=rr*Math.sin(phi);}else if(family==="mixed_coherent"){amp=1;let block=Math.floor(y/4)*4+Math.floor(x/4);if(block%4===0){p=.1*Math.sin(2*PI*u+a);q=.1*Math.cos(2*PI*v+b);}else{let phi=a+block*.8+.06*Math.cos(2*PI*u+b),rr=.98+.018*Math.sin(2*PI*v+a);p=rr*Math.cos(phi);q=rr*Math.sin(phi);}}else throw Error("family");
  let xx=(c*p-s*q)*amp,yy=(s*p+c*q)*amp,norm=Math.hypot(xx,yy);if(norm>.999){xx*=.999/norm;yy*=.999/norm;}let i=2*(y*W+x);out[i]=clamp(Math.round((xx+1)*127.5),0,255);out[i+1]=clamp(Math.round((yy+1)*127.5),0,255);
 }return out;
}
function palette(a,b){let p=[a,b];if(a>b)for(let k=1;k<=6;k++)p.push(((7-k)*a+k*b)/7);else{for(let k=1;k<=4;k++)p.push(((5-k)*a+k*b)/5);p.push(0,255);}return p.map(signed);}
function betsyIndex(x,min,max){let d=max-min,bias=d<8?d-1:Math.trunc(d*.5)+2,a=x*7+bias-min*7,ind=0;if(a>=4*d){ind=4;a-=4*d;}if(a>=2*d){ind+=2;a-=2*d;}if(a>=d)ind++;ind=(-ind)&7;ind^=ind<2?1:0;return ind;}
function makeBaseline(src){
 let blocks=[],ids=new Int32Array(N),native=new Uint8Array(N),scalar=new Uint8Array(N),joint=new Uint8Array(N),normSrc=[],lossTable=[],short=[],xx=new Float64Array(N),yy=new Float64Array(N);
 for(let i=0;i<N;i++){xx[i]=signed(src[2*i]);yy[i]=signed(src[2*i+1]);normSrc[i]=normal(xx[i],yy[i]);}
 for(let by=0;by<H/4;by++)for(let bx=0;bx<W/4;bx++){
  let idx=[];for(let j=0;j<4;j++)for(let i=0;i<4;i++)idx.push((by*4+j)*W+bx*4+i);
  let lo=[255,255],hi=[0,0];for(let i of idx)for(let k=0;k<2;k++){lo[k]=Math.min(lo[k],src[2*i+k]);hi[k]=Math.max(hi[k],src[2*i+k]);}
  let px=palette(hi[0],lo[0]),py=palette(hi[1],lo[1]),colors=[];
  for(let x=0;x<8;x++)for(let y=0;y<8;y++)colors.push({x:px[x],y:py[y],normal:normal(px[x],py[y])});
  let bi=blocks.length;blocks.push({hi,lo,idx,colors,px,py});
  for(let i of idx){ids[i]=bi;native[i]=8*betsyIndex(src[2*i],lo[0],hi[0])+betsyIndex(src[2*i+1],lo[1],hi[1]);
   let x0=0,y0=0;for(let k=1;k<8;k++){if(Math.abs(px[k]-xx[i])<Math.abs(px[x0]-xx[i]))x0=k;if(Math.abs(py[k]-yy[i])<Math.abs(py[y0]-yy[i]))y0=k;}scalar[i]=8*x0+y0;
   let e=colors.map(c=>loss(c.normal,normSrc[i]));lossTable[i]=e;let order=Array.from({length:64},(_,k)=>k).sort((a,b)=>e[a]-e[b]||a-b);short[i]=order;joint[i]=order[0];if(e[joint[i]]>e[native[i]]+1e-14||e[joint[i]]>e[scalar[i]]+1e-14)throw Error("point optimum");
  }
 }
 return {src,blocks,ids,native,scalar,joint,normSrc,lossTable,short,xx,yy};
}
function pack(plan,ind){let out=new Uint8Array(plan.blocks.length*16);for(let [b,bl] of plan.blocks.entries())for(let c=0;c<2;c++){let off=b*16+c*8;out[off]=bl.hi[c];out[off+1]=bl.lo[c];let bits=0n;for(let j=0;j<16;j++){let q=ind[bl.idx[j]],v=c===0?q>>3:q&7;bits|=BigInt(v)<<(3n*BigInt(j));}for(let k=0;k<6;k++)out[off+2+k]=Number((bits>>(8n*BigInt(k)))&255n);}return out;}
function unpack(plan,bytes){if(bytes.length!==N)throw Error("BC5 size");let ind=new Uint8Array(N);
 for(let [b,bl] of plan.blocks.entries()){
  let ch=[];for(let c=0;c<2;c++){let off=16*b+8*c;if(bytes[off]!==bl.hi[c]||bytes[off+1]!==bl.lo[c])throw Error("endpoints changed");let bits=0n;for(let j=0;j<6;j++)bits|=BigInt(bytes[off+2+j])<<(8n*BigInt(j));ch[c]=bits;}
  for(let j=0;j<16;j++)ind[bl.idx[j]]=8*Number((ch[0]>>(3n*BigInt(j)))&7n)+Number((ch[1]>>(3n*BigInt(j)))&7n);
 }
 return ind;
}
function decode(plan,ind){let x=new Float64Array(N),y=new Float64Array(N);for(let i=0;i<N;i++){let c=plan.blocks[plan.ids[i]].colors[ind[i]];x[i]=c.x;y[i]=c.y;}return {x,y};}
function query(x,y,plan){let i=Math.min(W-2,Math.floor(x)),j=Math.min(H-2,Math.floor(y)),fx=x-i,fy=y-j,ids=[j*W+i,j*W+i+1,(j+1)*W+i,(j+1)*W+i+1],w=[(1-fx)*(1-fy),fx*(1-fy),(1-fx)*fy,fx*fy],sx=0,sy=0;for(let k=0;k<4;k++){sx+=w[k]*plan.xx[ids[k]];sy+=w[k]*plan.yy[ids[k]];}return {ids,w,ref:normal(sx,sy),seam:(i%4===3||j%4===3)};}
function sample(q,data){let x=0,y=0;for(let k=0;k<4;k++){x+=q.w[k]*data.x[q.ids[k]];y+=q.w[k]*data.y[q.ids[k]];}return normal(x,y);}
function training(plan){let qs=[],adj=Array.from({length:N},()=>[]);for(let j=0;j<H-1;j++)for(let i=0;i<W-1;i++)for(let fy of [.25,.75])for(let fx of [.25,.75]){let q=query(i+fx,j+fy,plan),id=qs.length;qs.push(q);for(let k=0;k<4;k++)adj[q.ids[k]].push([id,q.w[k]]);}return {qs,adj};}
function refine(plan,lambda=.25,top=8,sweeps=2){let ind=plan.joint.slice(),data=decode(plan,ind),{qs,adj}=training(plan),sx=new Float64Array(qs.length),sy=new Float64Array(qs.length);function refresh(){for(let i=0;i<qs.length;i++){let q=qs[i],x=0,y=0;for(let k=0;k<4;k++){x+=q.w[k]*data.x[q.ids[k]];y+=q.w[k]*data.y[q.ids[k]];}sx[i]=x;sy[i]=y;}}
 function objective(){refresh();let e=0;for(let i=0;i<N;i++)e+=plan.lossTable[i][ind[i]];for(let j=0;j<qs.length;j++)e+=lambda*lossXY(sx[j],sy[j],qs[j].ref);return e;}
 let trace=[objective()],changes=[],calls=0;
 for(let sweep=0;sweep<sweeps;sweep++){let changed=0;
  for(let j=0;j<N;j++){let i=sweep%2?N-1-j:j,old=ind[i],oldX=data.x[i],oldY=data.y[i],pal=plan.blocks[plan.ids[i]].colors,candidates=plan.short[i].slice(0,top);
   if(!candidates.includes(old))candidates.push(old);
   function local(code){let c=pal[code],e=plan.lossTable[i][code],dx=c.x-oldX,dy=c.y-oldY;for(let [id,w] of adj[i]){e+=lambda*lossXY(sx[id]+w*dx,sy[id]+w*dy,qs[id].ref);calls++;}return e;}
   let best=old,bestLoss=local(old);for(let code of candidates){if(code===old)continue;let e=local(code);if(e<bestLoss-1e-15){best=code;bestLoss=e;}}
   if(best!==old){let c=pal[best],dx=c.x-oldX,dy=c.y-oldY;for(let [id,w] of adj[i]){sx[id]+=w*dx;sy[id]+=w*dy;}ind[i]=best;data.x[i]=c.x;data.y[i]=c.y;changed++;}
  }
  let obj=objective();if(obj>trace.at(-1)+1e-11)throw Error("objective increase");trace.push(obj);changes.push(changed);
 }
 return {ind,trace,changes,calls};
}
function heldout(plan,seed){let r=rng(seed),qs=[],seams=[],temporal=[];
 for(let i=0;i<1024;i++)qs.push(query(r()*(W-1),r()*(H-1),plan));
 for(let i=0;i<256;i++){let c=3+4*Math.floor(r()*3),z=c+r(),other=r()*(W-1);seams.push(query(i%2?z:other,i%2?other:z,plan));}
 for(let i=0;i<256;i++){let x=.4+r()*(W-1-.8),y=.4+r()*(H-1-.8),dx=(r()-.5)*.7,dy=(r()-.5)*.7;temporal.push([query(x,y,plan),query(x+dx,y+dy,plan)]);}
 return {qs,seams,temporal};
}
function evalPlan(plan,ind,h){let packed=pack(plan,ind),un=unpack(plan,packed);if(un.some((x,i)=>x!==ind[i]))throw Error("pack decode");let data=decode(plan,un),point=[],held=[],seam=[],temporal=[];
 for(let i=0;i<N;i++)point.push(lossXY(data.x[i],data.y[i],plan.normSrc[i]));
 for(let q of h.qs)held.push(loss(sample(q,data),q.ref));
 for(let q of h.seams)seam.push(loss(sample(q,data),q.ref));
 for(let [q1,q2] of h.temporal){let a=sample(q1,data),b=sample(q2,data),e=0;for(let j=0;j<3;j++)e+=((b[j]-a[j])-(q2.ref[j]-q1.ref[j]))**2;temporal.push(e);}
 function stats(arr){let aa=arr.map(angle),sq=aa.reduce((s,x)=>s+x*x,0),sort=aa.slice().sort((x,y)=>x-y);return {sumLoss:arr.reduce((s,x)=>s+x,0),sumSqDeg:sq,n:arr.length,rmsDeg:Math.sqrt(sq/arr.length),maxDeg:sort.at(-1),p95Deg:sort[Math.floor(.95*(sort.length-1))]};}
 return {point:stats(point),held:stats(held),seam:stats(seam),temporal:{sumSq:temporal.reduce((a,b)=>a+b,0),n:temporal.length,rms:Math.sqrt(temporal.reduce((a,b)=>a+b,0)/temporal.length)}};
}
const families=["smooth","ridge","stone","grazing","checker","noise","flat","seam"];
function trial(family,seed,lambda=.25,top=8,sweeps=2){let t=Date.now(),src=source(family,seed),plan=makeBaseline(src),baselineWall=Date.now()-t,h=heldout(plan,seed^0x7f4a7c15);t=Date.now();let a=refine(plan,lambda,top,sweeps),refineWall=Date.now()-t;
 return {family,seed,lambda,top,sweeps,baselineWall,refineWall,trace:a.trace,changes:a.changes,calls:a.calls,native:evalPlan(plan,plan.native,h),scalar:evalPlan(plan,plan.scalar,h),joint:evalPlan(plan,plan.joint,h),filter:evalPlan(plan,a.ind,h)};
}
function summarize(rows){let out={n:rows.length,methods:{},comparisons:{},cost:{meanRefineMs:rows.reduce((a,b)=>a+b.refineWall,0)/rows.length,meanBaselineMs:rows.reduce((a,b)=>a+b.baselineWall,0)/rows.length,meanAffectedEval:rows.reduce((a,b)=>a+b.calls,0)/rows.length,meanChanges:rows.reduce((a,b)=>a+b.changes.reduce((x,y)=>x+y,0),0)/rows.length}};
for(let method of ["native","scalar","joint","filter"]){let m=out.methods[method]={};for(let k of ["point","held","seam"]){let z=rows.map(x=>x[method][k]);m[k]={rmsDeg:Math.sqrt(z.reduce((a,b)=>a+b.sumSqDeg,0)/z.reduce((a,b)=>a+b.n,0)),meanLoss:z.reduce((a,b)=>a+b.sumLoss,0)/z.reduce((a,b)=>a+b.n,0),maxDeg:Math.max(...z.map(x=>x.maxDeg))};}let z=rows.map(x=>x[method].temporal);m.temporalRms=Math.sqrt(z.reduce((a,b)=>a+b.sumSq,0)/z.reduce((a,b)=>a+b.n,0));}
for(let k of ["point","held","seam"]){let worsened=rows.filter(r=>r.filter[k].sumSqDeg>r.joint[k].sumSqDeg+1e-10),improved=rows.filter(r=>r.filter[k].sumSqDeg<r.joint[k].sumSqDeg-1e-10);out.comparisons[k]={improved:improved.length,worsened:worsened.length,ties:rows.length-improved.length-worsened.length,worstRelative:Math.max(...rows.map(r=>r.filter[k].rmsDeg/(r.joint[k].rmsDeg||1e-12)))};}
return out;}

const EDGES=[[0,1],[2,3],[0,2],[1,3]];
function refineGradient(plan,lambda=.5,mu=.5,top=8,sweeps=2){
 let ind=plan.joint.slice(),data=decode(plan,ind),{qs,adj}=training(plan),sx=new Float64Array(qs.length),sy=new Float64Array(qs.length),cells=Array.from({length:N},()=>[]);
 for(let i=0;i<N;i++){let m=new Map();for(let [id,w] of adj[i]){let b=id-id%4;let a=m.get(b)??[0,0,0,0];a[id%4]=w;m.set(b,a);}cells[i]=[...m.entries()];}
 function refresh(){for(let i=0;i<qs.length;i++){let q=qs[i],x=0,y=0;for(let k=0;k<4;k++){x+=q.w[k]*data.x[q.ids[k]];y+=q.w[k]*data.y[q.ids[k]];}sx[i]=x;sy[i]=y;}}
 function cellLoss(base,weights,dx,dy){let n=[],e=0;for(let t=0;t<4;t++){let q=qs[base+t],v=normal(sx[base+t]+weights[t]*dx,sy[base+t]+weights[t]*dy);n.push(v);e+=lambda*loss(v,q.ref);}
  for(let [i,j] of EDGES){let a=n[i],b=n[j],ra=qs[base+i].ref,rb=qs[base+j].ref,z=0;for(let k=0;k<3;k++){let d=(b[k]-a[k])-(rb[k]-ra[k]);z+=d*d;}e+=mu*.5*z;}return e;}
 function objective(){refresh();let e=0;for(let i=0;i<N;i++)e+=plan.lossTable[i][ind[i]];for(let b=0;b<qs.length;b+=4)e+=cellLoss(b,[0,0,0,0],0,0);return e;}
 let trace=[objective()],changes=[],calls=0;
 for(let sweep=0;sweep<sweeps;sweep++){let changed=0;for(let j=0;j<N;j++){let i=sweep%2?N-1-j:j,old=ind[i],ox=data.x[i],oy=data.y[i],pal=plan.blocks[plan.ids[i]].colors,order=plan.short[i].slice(0,top);if(!order.includes(old))order.push(old);
  function local(code){let c=pal[code],e=plan.lossTable[i][code],dx=c.x-ox,dy=c.y-oy;for(let [base,weights] of cells[i]){e+=cellLoss(base,weights,dx,dy);calls+=4;}return e;}
  let best=old,be=local(old);for(let code of order)if(code!==old){let e=local(code);if(e<be-1e-15){be=e;best=code;}}
  if(best!==old){let c=pal[best],dx=c.x-ox,dy=c.y-oy;for(let [id,w] of adj[i]){sx[id]+=w*dx;sy[id]+=w*dy;}ind[i]=best;data.x[i]=c.x;data.y[i]=c.y;changed++;}
 }let obj=objective();if(obj>trace.at(-1)+1e-11)throw Error('objective increase');trace.push(obj);changes.push(changed);}
 return {ind,trace,changes,calls};
}
function trialG(family,seed,lambda,mu,top=8,sweeps=2){let t=Date.now(),src=source(family,seed),plan=makeBaseline(src),baselineWall=Date.now()-t,h=heldout(plan,seed^0x7f4a7c15);t=Date.now();let a=refineGradient(plan,lambda,mu,top,sweeps),refineWall=Date.now()-t;
 return {family,seed,lambda,mu,top,sweeps,baselineWall,refineWall,trace:a.trace,changes:a.changes,calls:a.calls,native:evalPlan(plan,plan.native,h),scalar:evalPlan(plan,plan.scalar,h),joint:evalPlan(plan,plan.joint,h),filter:evalPlan(plan,a.ind,h)};
}

function runBroad(){
 let extended=[...families,"horizon_spike","block_seams","impulse","grazing_flat"],rows=[],selectedCount={native:0,joint:0,gradient:0,filter:0};
 for(let f of extended)for(let i=0;i<(families.includes(f)?5:4);i++){
  let seed=(0x84c329ad+54321*i+extended.indexOf(f)*321123)>>>0,src=source(f,seed),t=Date.now(),p=makeBaseline(src),baselineWall=Date.now()-t;
  t=Date.now();let g=refineGradient(p,.5,1,8,2),standard=refine(p,.5,8,2),refineWall=Date.now()-t;
  let valid=heldout(p,seed^0x5b8e0137),final=heldout(p,seed^0xe917d5b3),modes={native:p.native,joint:p.joint,gradient:g.ind,filter:standard.ind},v=Object.fromEntries(Object.entries(modes).map(([k,ind])=>[k,evalPlan(p,ind,valid)]));
  function acceptable(k){let q=v[k],b=v.native;return q.point.sumSqDeg<=b.point.sumSqDeg+1e-10&&q.point.maxDeg<=b.point.maxDeg+1e-9&&q.held.sumSqDeg<=b.held.sumSqDeg+1e-10&&q.seam.sumSqDeg<=b.seam.sumSqDeg+1e-10&&q.temporal.sumSq<=b.temporal.sumSq+1e-12;}
  let select=["native","joint","gradient","filter"].filter(acceptable).sort((a,b)=>v[a].held.sumSqDeg-v[b].held.sumSqDeg||v[a].temporal.sumSq-v[b].temporal.sumSq)[0];selectedCount[select]++;
  let metrics=Object.fromEntries(Object.entries(modes).map(([k,ind])=>[k,evalPlan(p,ind,final)]));rows.push({family:f,seed,selected:select,validation:v,baselineWall,refineWall,trace:g.trace,changes:g.changes,calls:g.calls+standard.calls,...metrics,scalar:evalPlan(p,p.scalar,final),selectedMetrics:metrics[select]});
 }
 function agg(r){let data={n:r.length,methods:{},worsened:{},selection:Object.fromEntries(Object.keys(selectedCount).map(k=>[k,r.filter(x=>x.selected===k).length]))};
  for(let method of ["native","scalar","joint","filter","gradient","selectedMetrics"]){let m=data.methods[method]={};for(let k of ["point","held","seam"]){let z=r.map(x=>x[method][k]);m[k]={rmsDeg:Math.sqrt(z.reduce((a,b)=>a+b.sumSqDeg,0)/z.reduce((a,b)=>a+b.n,0)),maxDeg:Math.max(...z.map(x=>x.maxDeg)),meanLoss:z.reduce((a,b)=>a+b.sumLoss,0)/z.reduce((a,b)=>a+b.n,0)};}let z=r.map(x=>x[method].temporal);m.temporalRms=Math.sqrt(z.reduce((a,b)=>a+b.sumSq,0)/z.reduce((a,b)=>a+b.n,0));}
  for(let method of ["joint","filter","gradient","selectedMetrics"]){let m=data.worsened[method]={};for(let k of ["point","held","seam"])m[k]=r.filter(x=>x[method][k].sumSqDeg>x.native[k].sumSqDeg+1e-10).length;m.temporal=r.filter(x=>x[method].temporal.sumSq>x.native.temporal.sumSq+1e-12).length;}
  return data;
 }
 const result={all:agg(rows),ordinary:agg(rows.filter(r=>families.includes(r.family))),adversarial:agg(rows.filter(r=>!families.includes(r.family))),perFamily:Object.fromEntries(extended.map(f=>[f,agg(rows.filter(r=>r.family===f))])),selectedCount};
 result.rows=rows.map(r=>({family:r.family,seed:r.seed,selected:r.selected,baselineWall:r.baselineWall,refineWall:r.refineWall,trace:r.trace,changes:r.changes,calls:r.calls,metrics:Object.fromEntries(["native","scalar","joint","filter","gradient","selectedMetrics"].map(k=>[k,condense(r[k])])),validation:Object.fromEntries(Object.entries(r.validation).map(([k,v])=>[k,condense(v)]))}));
 return result;
}
function condense(m){return {point:[m.point.rmsDeg,m.point.maxDeg,m.point.sumSqDeg],held:[m.held.rmsDeg,m.held.maxDeg,m.held.sumSqDeg],seam:[m.seam.rmsDeg,m.seam.maxDeg,m.seam.sumSqDeg],temporal:[m.temporal.rms,m.temporal.sumSq]};}

function runTrain(){let tuning={};for(let lambda of [.25,.5,1,2]){let rows=[];for(let f of families)for(let i=0;i<3;i++)rows.push(trial(f,0x135790a0+12345*i+families.indexOf(f)*100000,lambda,8,2));tuning["filter"+lambda]=summarize(rows);}
 for(let mu of [.25,.5,1,2]){let rows=[];for(let f of families)for(let i=0;i<3;i++)rows.push(trialG(f,0x135790a0+12345*i+families.indexOf(f)*100000,.5,mu,8,2));tuning["gradient"+mu]=summarize(rows);}return tuning;
}
function runInitial(){
function eligible(src){let good=0;for(let by=0;by<4;by++)for(let bx=0;bx<4;bx++){let x=0,y=0,z=0;for(let j=0;j<4;j++)for(let i=0;i<4;i++){let t=2*((by*4+j)*W+bx*4+i),n=normal(signed(src[t]),signed(src[t+1]));x+=n[0]/16;y+=n[1]/16;z+=n[2]/16;}if(z<.65&&Math.hypot(x,y,z)>.95)good++;}return {pass:good>=12,good};}
const fs=[...families,"horizon_spike","block_seams","impulse","grazing_flat","coherent_horizon_steps","mixed_coherent"],rows=[];
for(let family of fs)for(let i=0;i<4;i++){
 let seed=(0xc562bf1d+92339*i+fs.indexOf(family)*734231)>>>0,src=source(family,seed),t=Date.now(),gate=eligible(src),gateMs=Date.now()-t,p=makeBaseline(src),valid=heldout(p,seed^0x81967f23),final=heldout(p,seed^0x27849ca1),modes={native:p.native},refineMs=0;
 if(gate.pass){t=Date.now();modes.joint=p.joint;modes.filter=refine(p,.5,8,2).ind;modes.gradient=refineGradient(p,.5,1,8,2).ind;refineMs=Date.now()-t;}
 let m=Object.fromEntries(Object.entries(modes).map(([k,ind])=>[k,evalPlan(p,ind,valid)])),b=m.native;
 function accept(k){if(k==="native")return true;let a=m[k];return a.point.sumSqDeg<=b.point.sumSqDeg+1e-10&&a.point.maxDeg<=b.point.maxDeg+1e-9&&a.held.sumSqDeg<=.975*b.held.sumSqDeg&&a.seam.sumSqDeg<=.975*b.seam.sumSqDeg&&a.temporal.sumSq<=.975*b.temporal.sumSq;}
 let select=Object.keys(m).filter(accept).sort((a,b)=>m[a].held.sumSqDeg-m[b].held.sumSqDeg||m[a].temporal.sumSq-m[b].temporal.sumSq)[0],native=evalPlan(p,p.native,final),chosen=evalPlan(p,modes[select],final);
 rows.push({family,seed,gate,gateMs,refineMs,select,native,chosen});
}
function agg(rr){let o={n:rr.length,gatePass:rr.filter(r=>r.gate.pass).length,chosen:rr.filter(r=>r.select!=="native").length};for(let k of ["point","held","seam","temporal"]){let key=k==="temporal"?"sumSq":"sumSqDeg",n=rr.reduce((a,b)=>a+b.native[k].n,0),s=rr.reduce((a,b)=>a+b.native[k][key],0),t=rr.reduce((a,b)=>a+b.chosen[k][key],0);o[k]={nativeRms:Math.sqrt(s/n),chosenRms:Math.sqrt(t/n),worsened:rr.filter(r=>r.chosen[k][key]>r.native[k][key]+1e-10).length};}return o;}
return {all:agg(rows),eligible:agg(rows.filter(r=>r.gate.pass)),accepted:agg(rows.filter(r=>r.select!=="native")),perFamily:Object.fromEntries(fs.map(f=>[f,agg(rows.filter(r=>r.family===f))])),rows};}
function runLocked(){
function eligible(src){let good=0;for(let by=0;by<4;by++)for(let bx=0;bx<4;bx++){let x=0,y=0,z=0;for(let j=0;j<4;j++)for(let i=0;i<4;i++){let t=2*((by*4+j)*W+bx*4+i),n=normal(signed(src[t]),signed(src[t+1]));x+=n[0]/16;y+=n[1]/16;z+=n[2]/16;}if(z<.65&&Math.hypot(x,y,z)>.95)good++;}return {pass:good>=12,good};}
const fs=[...families,"horizon_spike","block_seams","impulse","grazing_flat","coherent_horizon_steps","mixed_coherent"],rows=[];
for(let family of fs)for(let i=0;i<4;i++){
 let seed=(0x6a7c93d1+117877*i+fs.indexOf(family)*1837193)>>>0,src=source(family,seed),t=Date.now(),gate=eligible(src),gateMs=Date.now()-t,p=makeBaseline(src),valid=heldout(p,seed^0x2663d9f1),final=heldout(p,seed^0x803c247b),modes={native:p.native},refineMs=0;
 if(gate.pass){t=Date.now();modes.joint=p.joint;modes.gradient=refineGradient(p,.5,1,8,2).ind;refineMs=Date.now()-t;}
 let m=Object.fromEntries(Object.entries(modes).map(([k,ind])=>[k,evalPlan(p,ind,valid)])),b=m.native;
 function accept(k){if(k==="native")return true;let a=m[k];return a.point.sumSqDeg<=b.point.sumSqDeg+1e-10&&a.point.maxDeg<=b.point.maxDeg+1e-9&&a.held.sumSqDeg<=.975*b.held.sumSqDeg&&a.seam.sumSqDeg<=.975*b.seam.sumSqDeg&&a.temporal.sumSq<=.95*b.temporal.sumSq;}
 let select=Object.keys(m).filter(accept).sort((a,b)=>m[a].held.sumSqDeg-m[b].held.sumSqDeg||m[a].temporal.sumSq-m[b].temporal.sumSq)[0],native=evalPlan(p,p.native,final),chosen=evalPlan(p,modes[select],final);
 rows.push({family,seed,gate,gateMs,refineMs,select,native,chosen});
}
function agg(rr){let o={n:rr.length,gatePass:rr.filter(r=>r.gate.pass).length,chosen:rr.filter(r=>r.select!=="native").length};for(let k of ["point","held","seam","temporal"]){let key=k==="temporal"?"sumSq":"sumSqDeg",n=rr.reduce((a,b)=>a+b.native[k].n,0),s=rr.reduce((a,b)=>a+b.native[k][key],0),t=rr.reduce((a,b)=>a+b.chosen[k][key],0);o[k]={nativeRms:Math.sqrt(s/n),chosenRms:Math.sqrt(t/n),worsened:rr.filter(r=>r.chosen[k][key]>r.native[k][key]+1e-10).length};}return o;}
return {all:agg(rows),eligible:agg(rows.filter(r=>r.gate.pass)),accepted:agg(rows.filter(r=>r.select!=="native")),perFamily:Object.fromEntries(fs.map(f=>[f,agg(rows.filter(r=>r.family===f))])),rows};}
const train=runTrain(),broad=runBroad(),exploratory=runInitial(),lockedResult=runLocked();
if(broad.all.n!==56||broad.all.worsened.joint.held!==15||broad.all.worsened.selectedMetrics.temporal!==7)throw Error("broad deterministic negative controls");
if(exploratory.all.n!==56||exploratory.all.gatePass!==20||exploratory.all.chosen!==14||exploratory.all.temporal.worsened!==3)throw Error("exploratory screen controls");
if(lockedResult.all.n!==56||lockedResult.all.gatePass!==20||lockedResult.all.chosen!==12||["point","held","seam","temporal"].some(k=>lockedResult.all[k].worsened!==0))throw Error("locked cohort gate");
const results={schema:1,train,broad,exploratory,locked:lockedResult};
console.log(JSON.stringify(results,null,2));
