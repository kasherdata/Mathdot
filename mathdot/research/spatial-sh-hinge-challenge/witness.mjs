
function run(){
const W=56,H=72,F=13, pi=Math.PI;
const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,k)=>a.map(x=>x*k),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>mul(a,1/Math.hypot(...a)),mix=(a,b,t)=>add(mul(a,1-t),mul(b,t)),rot=(p,t)=>[Math.cos(t)*p[0]-Math.sin(t)*p[1],Math.sin(t)*p[0]+Math.cos(t)*p[1],p[2]],clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
const basisY=([x,y,z])=>[.2820947918,.4886025119*y,.4886025119*z,.4886025119*x,1.092548431* x*y,1.092548431*y*z,.3153915653*(3*z*z-1),1.092548431*x*z,.5462742153*(x*x-y*y)];
const phi=([x,y,z])=>[.886227,1.023327*y,1.023327*z,1.023327*x,.858086*x*y,.858086*y*z,.247708*(3*z*z-1),.858086*x*z,.429043*(x*x-y*y)];
const zeros=()=>Array(27).fill(0);const evalSH=(c,n)=>{let b=phi(n);return [0,1,2].map(k=>Math.max(0,b.reduce((s,x,i)=>s+x*c[3*i+k],0)))};
const lamps=[{p:[-1.8,-.3,2.1],c:[.16,.30,1.0],power:2.2},{p:[1.5,1.8,1.8],c:[1,.48,.12],power:4.5},{p:[-.8,-1.65,.8],c:[.7,.25,.1],power:1.8},{p:[1.2,.4,-2.2],c:[.18,.65,.3],power:2.0}];
function field(p){let c=zeros();for(let lamp of lamps)for(let j=0;j<3;j++)for(let k=0;k<3;k++){let q=add(lamp.p,[(j-1)*.26,(k-1)*.26,0]),d=sub(q,p),d2=dot(d,d),dir=norm(d),b=basisY(dir);for(let i=0;i<9;i++)for(let ch=0;ch<3;ch++)c[i*3+ch]+=lamp.c[ch]*lamp.power/(9*(d2+.35))*b[i];}return c}
function bary(t,p){const [a,b,c,d]=t,v0=sub(b,a),v1=sub(c,a),v2=sub(d,a),v=sub(p,a),det=dot(v0,cross(v1,v2));let x=dot(v,cross(v1,v2))/det,y=dot(v0,cross(v,v2))/det,z=dot(v0,cross(v1,v))/det;return [1-x-y-z,x,y,z]}
function affine(t,c,p){let b=bary(t,p);return c.reduce((z,q,i)=>add(z,mul(q,b[i])),zeros());}
function group(t,values,normal,origin,plusP){let neg=t[0],pos=t[1],cn=values[0],cp=values[1];const d=p=>dot(normal,sub(p,origin));const fA=p=>affine(neg,cn,p),fB=p=>affine(pos,cp,p),k=mul(sub(fB(plusP),fA(plusP)),1/d(plusP));return {d,k,A:fA,B:fB,ref:p=>d(p)>0?fB(p):fA(p),hinge:p=>add(fA(p),mul(k,Math.max(0,d(p))))}}
function bounds(center,half,a){return Array.from({length:8},(_,i)=>add(center,rot(half.map((h,j)=>h*((i>>j)&1?1:-1)),a)))}
function guard(t,g,box){let sides=[[],[]];for(let p of box){let d=g.d(p);if(d<=1e-12)sides[0].push(p);if(d>=-1e-12)sides[1].push(p)}
 for(let i=0;i<8;i++)for(let j=0;j<3;j++){let k=i^(1<<j);if(k<i)continue;let a=box[i],b=box[k],da=g.d(a),db=g.d(b);if(da*db<0){let q=mix(a,b,da/(da-db));sides[0].push(q);sides[1].push(q)}}
 // This is a tolerance-based F64 geometric witness, not an outward native BSP certificate.
 return sides.every((s,i)=>s.every(p=>bary(t[i],p).every(z=>z>=-1e-10&&z<=1+1e-10)));
}
const ellips=[{p:[0,.50,0],r:[.20,.25,.18],al:[.62,.38,.25]},{p:[0,-.02,0],r:[.32,.51,.22],al:[.25,.36,.48]},{p:[-.31,-.05,0],r:[.12,.43,.13],al:[.53,.32,.22]},{p:[.31,-.05,0],r:[.12,.43,.13],al:[.53,.32,.22]},{p:[-.14,-.55,0],r:[.15,.34,.15],al:[.23,.20,.17]},{p:[.14,-.55,0],r:[.15,.34,.15],al:[.23,.20,.17]}];
function pixel(u,v,center,a,scale){let q=rot(sub([u,v,0],[center[0],center[1],0]),-a);q=q.map((x,i)=>x/scale[i]);let hit=null;for(let e of ellips){let x=(q[0]-e.p[0])/e.r[0],y=(q[1]-e.p[1])/e.r[1],r=x*x+y*y;if(r>1)continue;let z=e.r[2]*Math.sqrt(1-r)+e.p[2];if(hit&&z<=hit.z)continue;let local=[q[0],q[1],z],n=norm(rot([x/e.r[0]/scale[0],y/e.r[1]/scale[1],Math.sqrt(1-r)/e.r[2]/scale[2]],a));hit={z,p:add(center,rot(local.map((x,i)=>x*scale[i]),a)),n,al:e.al,part:add(center,rot(e.p.map((x,i)=>x*scale[i]),a))}}
 return hit}
let results={},strip=[],viol=0;
for(let kind of ["horizontal","oblique","outside","bad_bsp"]){
 const angle=kind==="oblique"?.55:0,normal=rot([0,1,0],angle),origin=[0,0,0],face=[[-3,0,-2.5],[3,0,-2.5],[0,0,3]].map(p=>rot(p,angle)),op=[rot([0,-2.8,0],angle),rot([0,2.8,0],angle)],t=[face.concat([op[0]]),face.concat([op[1]])],values=t.map(a=>a.map(field)),g=group(t,values,normal,origin,op[1]);
 let prevCenter=null,prior=null,stats={},eligibleFrames=[],eligible=0,rejected=0,crossing=0,spatialCount=0,guardSamples=0,guardViol=0,acceptedStats={};
 for(let frame=0;frame<F;frame++){
  let c=[kind==="outside"?2.4:.1, -.72+1.44*frame/(F-1),.08],angleBody=.22*Math.sin(frame*.8),scale=[1+.12*Math.sin(frame),1,.85+.14*Math.cos(frame)],half=[.44*scale[0],.90*scale[1],.24*scale[2]],box=bounds(c,half,angleBody);
  let bspOffset=kind==="bad_bsp"?.13:0;const tap=p=>{let side=g.d(p)>bspOffset?1:0, b=bary(t[side],p).map(x=>clamp(x));return values[side].reduce((q,z,i)=>add(q,mul(z,b[i])),zeros())};let geo=guard(t,g,box),bspOK=bspOffset===0,ok=geo&&bspOK;if(ok){eligible++;eligibleFrames.push(frame)}else rejected++;
  const span=box.map(g.d);if(Math.min(...span)<0&&Math.max(...span)>0)crossing++;
  let cc=tap(c);if(!prevCenter)prevCenter=cc;else prevCenter=mix(prevCenter,cc,.18);
  // Strong vertical 3-tap interpolation: endpoints at bottom and top, plus center, exact scalar field along that line.
  const lo=Math.min(...box.map(p=>p[1])),hi=Math.max(...box.map(p=>p[1])),bot=tap([c[0],lo,c[2]]),top=tap([c[0],hi,c[2]]);
  const vertical=p=>p[1]<=c[1]?mix(bot,cc,(p[1]-lo)/(c[1]-lo)):mix(cc,top,(p[1]-c[1])/(hi-c[1]));
  let rows={ref:[],center:[],smooth:[],vertical:[],segmented:[],oneAffine:[],hinge:[],hingeSmoothAnchor:[],field:[]},mask=[];
  for(let y=0;y<H;y++)for(let x=0;x<W;x++){
   let u=(x-(W-1)/2)*.048+(kind==="outside"?2.4:0),v=((H-1)/2-y)*.048,p=pixel(u,v,c,angleBody,scale);
   if(!p){mask.push(false);for(let k of Object.keys(rows))rows[k].push([0,0,0]);continue}mask.push(true);spatialCount++;
   const local=rot(sub(p.p,c),-angleBody);if(local.some((z,i)=>Math.abs(z)>half[i]+1e-10))guardViol++;
   if(ok&&bary(t[g.d(p.p)>0?1:0],p.p).some(z=>z < -1e-9))guardViol++;guardSamples++;
   let N=norm(add(p.n,[.07*Math.sin(p.p[1]*23),.03*Math.cos(p.p[0]*34),0]));const pre=tap(p.p);
   // Actual target field is the shared affine probe interpolation; physical probe evaluation is independent.
   const coeff={ref:pre,center:cc,smooth:prevCenter,vertical:vertical(p.p),segmented:tap(p.part),oneAffine:g.d(c)>0?g.B(p.p):g.A(p.p),hinge:ok?g.hinge(p.p):cc,hingeSmoothAnchor:ok?add(g.hinge(p.p),sub(prevCenter,cc)):prevCenter,field:field(p.p)};
   let err=Math.max(...sub(g.hinge(p.p),pre).map(Math.abs));if(ok&&err>1e-10)viol++;
   for(let [k,z] of Object.entries(coeff))rows[k].push(evalSH(z,N).map((x,i)=>x*p.al[i]+.012));
  }
  for(let k of Object.keys(rows)){let s=stats[k]??={n:0,err:0,temporal:0,tn:0,peak:0,physical:0};for(let i=0;i<mask.length;i++)if(mask[i])for(let ch=0;ch<3;ch++){let d=rows[k][i][ch]-rows.ref[i][ch];if(ok){let a=acceptedStats[k]??={sq:0,n:0,peak:0};a.sq+=d*d;a.n++;a.peak=Math.max(a.peak,Math.abs(d))}let e=rows[k][i][ch]-rows.field[i][ch];s.err+=d*d;s.physical+=e*e;s.peak=Math.max(s.peak,Math.abs(d));s.n++;if(prior&&prior.mask[i]){let v=d-(prior.rows[k][i][ch]-prior.rows.ref[i][ch]);s.temporal+=v*v;s.tn++;}}}
  prior={rows,mask};
  if(kind==="oblique"&&ok&&strip.length===0){let tone=x=>Math.round(255*Math.sqrt(x/(1+x)));strip=["ref","center","smooth","vertical","segmented","oneAffine","hinge","hingeSmoothAnchor","field"].map(k=>rows[k].map((v,i)=>mask[i]?v.map(tone):[24,26,32]));}
 }
 results[kind]={eligible,eligibleFrames,rejected,crossing,spatialCount,guardSamples,guardViol,eligibleMetrics:Object.fromEntries(Object.entries(acceptedStats).map(([k,v])=>[k,{rmse:Math.sqrt(v.sq/v.n),n:v.n,peak:v.peak}])),metrics:Object.fromEntries(Object.entries(stats).map(([k,s])=>[k,{rmse:Math.sqrt(s.err/s.n),temporal:Math.sqrt(s.temporal/s.tn),physicalRMSE:Math.sqrt(s.physical/s.n),peak:s.peak}]))};
}
// Challenge naive all-original-corners union test on a nonconvex pair.
let seed=1717;const rnd=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
let rejectedExample=null,naiveFalse=0,naivePass=0;
const face=[[-1,0,-1],[1,0,-1],[0,0,1]], tt=[face.concat([[2,-1.5,0]]),face.concat([[2,1.5,0]])], gg={d:p=>p[1]};
for(let i=0;i<50000;i++){let center=[.3+1.6*rnd(),-.3+.6*rnd(),-.6+1.2*rnd()],half=[.04+.27*rnd(),.2+.58*rnd(),.04+.27*rnd()],theta=1.8*rnd()-.9,box=bounds(center,half,theta);
let naive=box.every(p=>bary(tt[gg.d(p)>0?1:0],p).every(z=>z>=0&&z<=1));
if(!naive)continue;naivePass++;
if(!guard(tt,gg,box)){naiveFalse++; if(!rejectedExample)rejectedExample={center,half,theta,box};}}
return {width:W,height:H,frames:F,results,violations:viol,naivePass,naiveFalse,rejectedExample,strip};
}
const result=run(),{strip,...metrics}=result;
console.log(JSON.stringify(metrics,null,2));
if(process.argv.includes("--filmstrip")){
 const fs=await import("node:fs");
 const labels=["Native probe target","Center","Smoothed center","Vertical 3 taps","Segmented centers","Single affine","Guarded hinge","Hinge + smoothed anchor","Independent emitter field"];
 const W=result.width,H=result.height;let out='<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="1300" viewBox="0 0 240 264"><rect width="240" height="264" fill="#16191f"/>';
 for(let j=0;j<strip.length;j++){
  let ox=(j%3)*80+12,oy=Math.floor(j/3)*88+11;
  out+='<text x="'+ox+'" y="'+(oy-3)+'" font-family="monospace" font-size="3.4" fill="white">'+labels[j]+'</text><g shape-rendering="crispEdges" transform="translate('+ox+' '+oy+')">';
  const paths=new Map();for(let i=0;i<strip[j].length;i++){const color=strip[j][i].map(z=>z.toString(16).padStart(2,"0")).join("");const d="M"+(i%W)+","+Math.floor(i/W)+"h1v1h-1z";paths.set(color,(paths.get(color)||"")+d)}for(let [col,d] of paths)out+='<path fill="#'+col+'" d="'+d+'"/>';out+='</g>';
 }
 out+='</svg>';fs.writeFileSync("filmstrip.svg",out);
}
