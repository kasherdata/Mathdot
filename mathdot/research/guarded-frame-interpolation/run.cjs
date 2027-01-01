/* Research-only synthetic V8 guard; not a game renderer or GPU test. */
const run = ()=>{
const R=seed=>{let x=seed|0;return()=>{x^=x<<13;x^=x>>>17;x^=x<<5;return(x>>>0)/4294967296}};
const F=['smooth_translation','affine_deform','double_occlusion','highfreq','unknown_swept','unknown_none','dynamic_material','offscreen'],W=64,H=48,EPS=1/255,MARGIN=1e-9,PI2=2*Math.PI, N=W*H;
let proxy=null;
function build(fam,seed){let r=R(seed+6203*(F.indexOf(fam)+1)),tri=[];
function tex(scale=1,mid=undefined){return{base:mid??(.28+.40*r()),terms:[[.15,scale*(.4+1.6*r()),scale*(.4+1.6*r()),PI2*r()],[.08,scale*(.5+2*r()),-scale*(.4+1.7*r()),PI2*r()]]}}
function add(p,d,z,{known=true,anim=0,nonlinear=0,envelope=true,scale=1,base}={}){let t={id:tri.length+1,p,d,z,known,anim,nonlinear,tex:tex(scale,base),box:null};if(!known&&envelope){let xs=p.flatMap(([x,y],i)=>[x,x+d[i][0]]),ys=p.flatMap(([x,y],i)=>[y,y+d[i][1]]);t.box=[Math.min(...xs)+Math.min(0,nonlinear),Math.max(...xs)+Math.max(0,nonlinear),Math.min(...ys),Math.max(...ys)]}tri.push(t)}
const move=(x,y)=>[[x,y],[x,y],[x,y]],bgmove=fam==='highfreq'?move(.7,.9):move(0,0);
add([[-80,-60],[240,-60],[-80,180]],bgmove,100,{scale:fam==='highfreq'?25:4,base:.42});
function fg(cx,cy,s,dx,dy,z,opt={}){let p=[[cx-s,cy-s*.65],[cx+s,cy-s*.65],[cx,cy+s]],d=move(dx,dy);if(opt.deform){d=d.map(([a,b])=>[a+(r()-.5)*s*.6,b+(r()-.5)*s*.6])}add(p,d,z,opt)}
if(fam==='double_occlusion'){fg(32,24,17,-50,0,5,{base:.72});fg(82,24,17,-50,0,4,{base:.25});fg(32,24,11,0,0,30,{base:.55})}
else if(fam==='unknown_swept'||fam==='unknown_none'){fg(11,24,12,17,-5,15,{base:.65});fg(-22,24,14,0,0,2,{known:false,nonlinear:54,envelope:fam==='unknown_swept',base:.73})}
else if(fam==='offscreen'){fg(-18,20,20,55,0,5,{scale:1.1});fg(76,29,18,-44,-2,10,{scale:1});fg(34,12,10,0,14,16,{scale:.8})}
else {for(let i=0;i<3;i++){let x=16+15*i+5*(r()-.5),y=14+9*i+5*(r()-.5),s=11+7*r(),dx=(2*r()-1)*16+.37,dy=(2*r()-1)*12+.23;fg(x,y,s,dx,dy,6+8*i,{deform:fam==='affine_deform',scale:fam==='highfreq'?8:1,anim:fam==='dynamic_material'&&i!==2?.16:0})}}
return tri}
function at(tr,t,actual){return tr.p.map(([x,y],i)=>[x+t*tr.d[i][0]+(actual?tr.nonlinear*Math.sin(Math.PI*t):0),y+t*tr.d[i][1]])}
function prep(tr,t,actual){let q=at(tr,t,actual),[a,b,c]=q,bx=b[0]-a[0],by=b[1]-a[1],cx=c[0]-a[0],cy=c[1]-a[1],det=bx*cy-by*cx;return{tr,q,a,bx,by,cx,cy,det,ux:cy/det,uy:-cx/det,vx:-by/det,vy:bx/det}}
function bary(g,x,y){let dx=x-g.a[0],dy=y-g.a[1],u=g.ux*dx+g.uy*dy,v=g.vx*dx+g.vy*dy;return[u,v,1-u-v]}
function vis(gs,x,y){let hit=null;for(let g of gs){if(proxy)proxy.visibilityTests++;if(!Number.isFinite(g.det)||Math.abs(g.det)<1e-10)continue;let b=bary(g,x,y);if(b[0]>=0&&b[1]>=0&&b[2]>=0&&(!hit||g.tr.z<hit.g.tr.z))hit={g,b}}return hit}
function color(tr,b,t){let v=tr.tex.base;for(let [a,k,l,ph]of tr.tex.terms)v+=a*Math.sin(PI2*(k*b[0]+l*b[1])+ph);v+=tr.anim*Math.sin(Math.PI*t);return Math.max(0,Math.min(1,v))}
function render(trs,t){let gs=trs.map(tr=>prep(tr,t,true)),ids=new Int32Array(N),c=new Float64Array(N);for(let y=0;y<H;y++)for(let x=0;x<W;x++){let i=y*W+x,h=vis(gs,x+.5,y+.5);if(h){ids[i]=h.g.tr.id;c[i]=color(h.g.tr,h.b,t)}}return{ids,c,gs}}
function pos(g,b){return[g.a[0]+g.bx*b[0]+g.cx*b[1],g.a[1]+g.by*b[0]+g.cy*b[1]]}
function source(frame,g,b,id){if(proxy)proxy.sourceCalls++;if(!Number.isFinite(g.det)||Math.abs(g.det)<1e-10)return null;let [xx,yy]=pos(g,b),x=xx-.5,y=yy-.5,ix=Math.floor(x),iy=Math.floor(y),fx=x-ix,fy=y-iy,val=0,valid=true;for(let j=0;j<2;j++)for(let i=0;i<2;i++){let w=(i?fx:1-fx)*(j?fy:1-fy);if(w===0)continue;let X=ix+i,Y=iy+j;if(X<0||X>=W||Y<0||Y>=H)return null;let k=Y*W+X;if(proxy)proxy.sourceTaps++;val+=w*frame.c[k];if(frame.ids[k]!==id)valid=false}
let hx=0,hy=0;for(let [a,k,l]of g.tr.tex.terms){if(proxy)proxy.derivativeTerms++;hx+=Math.abs(a)*(PI2*(k*g.ux+l*g.vx))**2;hy+=Math.abs(a)*(PI2*(k*g.uy+l*g.vy))**2}
return{val,valid,rad:.5*(hx*fx*(1-fx)+hy*fy*(1-fy))}}
function pull(hit,f0,f1){if(!hit)return[null,null];let id=hit.g.tr.id;return[source(f0,f0.gs[id-1],hit.b,id),source(f1,f1.gs[id-1],hit.b,id)]}
function mean(xs,defaultV){let q=xs.filter(x=>x!==null);return q.length?q.reduce((s,x)=>s+x.val,0)/q.length:defaultV}
function guarded(hit,known,unknown,x,y,f0,f1){if(!hit)return{reason:'geometry'};if(known.some(g=>{if(proxy)proxy.determinantChecks++;return !Number.isFinite(g.det)||Math.abs(g.det)<1e-10}))return{reason:'degenerate'};let{tr}=hit.g;
for(let g of known)if(g.tr.z<=tr.z){if(proxy)proxy.edgeTests++;let b=bary(g,x,y);if(Math.min(...b)<MARGIN&&Math.min(...b)>=-MARGIN)return{reason:'edge'}}
for(let tr2 of unknown)if(tr2.z<=tr.z){if(proxy)proxy.unknownTests++;let b=tr2.box;if(!b||(x>=b[0]-MARGIN&&x<=b[1]+MARGIN&&y>=b[2]-MARGIN&&y<=b[3]+MARGIN))return{reason:'unknown_visibility'}}
if(tr.anim!==0)return{reason:'dynamic_material'};let amp=tr.tex.terms.reduce((s,x)=>s+Math.abs(x[0]),0);if(tr.tex.base-amp<0||tr.tex.base+amp>1)return{reason:'clipped_material'};
let raw=pull(hit,f0,f1),srcs=raw.filter(s=>s&&s.valid);if(!srcs.length)return{reason:raw.every(s=>s!==null)?'both_hidden':'missing_offscreen'};let lo=0,hi=1,best=Infinity;for(let s of srcs){if(proxy)proxy.intervalSources++;lo=Math.max(lo,s.val-s.rad-1e-12);hi=Math.min(hi,s.val+s.rad+1e-12);best=Math.min(best,s.rad)}if(lo>hi)return{reason:'inconsistent'};let mid=.5*(lo+hi),rad=.5*(hi-lo);if(rad>EPS)return{reason:'spatial_bound',srcCount:srcs.length};return{mid,rad,srcCount:srcs.length,best}}
let rows={},violations=0,wrongKnownID=0,maxExcess=0;
for(let fam of F){let m={pixels:0,accepted:0,oneSource:0,twoSource:0,intersectionOnly:0,absGuard:0,maxGuard:0,maxRadius:0,blendAbs:0,blindAbs:0,idAbs:0,blendBad:0,blindBad:0,idBad:0,idAvailable:0,idAvailableBad:0,blendOnAccepted:0,blindOnAccepted:0,idOnAccepted:0,blendOnRefused:0,blindOnRefused:0,idOnRefused:0,reasons:{},work:{visibilityTests:0,determinantChecks:0,edgeTests:0,unknownTests:0,sourceCalls:0,sourceTaps:0,derivativeTerms:0,intervalSources:0}};
for(let seed=1;seed<=20;seed++){let trs=build(fam,seed),f0=render(trs,0),f1=render(trs,1),gt=render(trs,.5),known=trs.filter(t=>t.known).map(t=>prep(t,.5,false)),unknown=trs.filter(t=>!t.known),assumed=trs.map(t=>prep(t,.5,false));for(let y=0;y<H;y++)for(let x=0;x<W;x++){let i=y*W+x,X=x+.5,Y=y+.5,v=gt.c[i],bl=.5*(f0.c[i]+f1.c[i]),hn=vis(assumed,X,Y),ss=pull(hn,f0,f1),blind=mean(ss,bl),valid=ss.filter(s=>s&&s.valid),id=mean(valid,bl),eg=[Math.abs(bl-v),Math.abs(blind-v),Math.abs(id-v)];m.pixels++;m.blendAbs+=eg[0];m.blindAbs+=eg[1];m.idAbs+=eg[2];m.blendBad+=eg[0]>EPS;m.blindBad+=eg[1]>EPS;m.idBad+=eg[2]>EPS;if(valid.length){m.idAvailable++;m.idAvailableBad+=eg[2]>EPS}
proxy=m.work;let h=vis(known,X,Y),q=guarded(h,known,unknown,X,Y,f0,f1);proxy=null;if(q.reason){m.reasons[q.reason]=(m.reasons[q.reason]||0)+1;m.blendOnRefused+=eg[0];m.blindOnRefused+=eg[1];m.idOnRefused+=eg[2];continue}
m.accepted++;m.oneSource+=q.srcCount===1;m.twoSource+=q.srcCount===2;m.intersectionOnly+=q.best>EPS;m.blendOnAccepted+=eg[0];m.blindOnAccepted+=eg[1];m.idOnAccepted+=eg[2];let e=Math.abs(q.mid-v);m.absGuard+=e;m.maxGuard=Math.max(m.maxGuard,e);m.maxRadius=Math.max(m.maxRadius,q.rad);maxExcess=Math.max(maxExcess,e-q.rad);if(h.g.tr.id!==gt.ids[i])wrongKnownID++;if(e>q.rad+1e-10||e>EPS+1e-10)violations++;
}}
let refuse=m.pixels-m.accepted;rows[fam]={...m,coverage:m.accepted/m.pixels,guardMean:m.absGuard/m.accepted,blendMean:m.blendAbs/m.pixels,blindMean:m.blindAbs/m.pixels,idMean:m.idAbs/m.pixels,blendAcceptedMean:m.blendOnAccepted/m.accepted,blindAcceptedMean:m.blindOnAccepted/m.accepted,idAcceptedMean:m.idOnAccepted/m.accepted,blendRefusedMean:m.blendOnRefused/refuse,blindRefusedMean:m.blindOnRefused/refuse,idRefusedMean:m.idOnRefused/refuse}}
let hidden=build('unknown_swept',1),absent=hidden.filter(t=>t.known),a0=render(hidden,0),a1=render(hidden,1),b0=render(absent,0),b1=render(absent,1),art=render(hidden,.5),brt=render(absent,.5),endpointImageDifference=0,endpointIDDifference=0,midMaxDifference=0,midChangedPixels=0;for(let i=0;i<N;i++){endpointImageDifference=Math.max(endpointImageDifference,Math.abs(a0.c[i]-b0.c[i]),Math.abs(a1.c[i]-b1.c[i]));endpointIDDifference+=(a0.ids[i]!==b0.ids[i])+(a1.ids[i]!==b1.ids[i]);midMaxDifference=Math.max(midMaxDifference,Math.abs(art.c[i]-brt.c[i]));midChangedPixels+=art.ids[i]!==brt.ids[i]}
let deg=build('smooth_translation',1);let z=deg[1];z.d=z.p.map((p,i)=>{let target=z.p[i===1?2:i===2?1:0];return[target[0]-p[0],target[1]-p[1]]});let kg=deg.map(t=>prep(t,.5,false)),degReason=guarded(vis(kg,2.5,2.5),kg,[],2.5,2.5,render(deg,0),render(deg,1)).reason;
let clipped=build('double_occlusion',1);clipped[0].tex.base=.01;let cg=clipped.map(t=>prep(t,.5,false)),clipReason=guarded(vis(cg,2.5,2.5),cg,[],2.5,2.5,render(clipped,0),render(clipped,1)).reason;
return{summary:{violations,wrongKnownID,maxExcess,eps:EPS,hiddenWorlds:{endpointImageDifference,endpointIDDifference,midChangedPixels,midMaxDifference},degenerateRefused:degReason==='degenerate',clippingRefused:clipReason==='clipped_material'},rows}
};
const report = run();
console.log(JSON.stringify(report,null,2));
if(report.summary.violations || report.summary.wrongKnownID || !report.summary.degenerateRefused || !report.summary.clippingRefused) process.exitCode=1;
