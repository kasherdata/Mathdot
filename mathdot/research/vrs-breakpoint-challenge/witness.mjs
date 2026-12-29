
function run(){
const rates=[[1,1],[2,1],[1,2],[2,2],[4,2],[2,4],[4,4]],C=[16,8,8,4,2,2,1],W=32,H=18,T=8,F=4;
const arr=(n,f)=>Array.from({length:n},(_,i)=>f(i)),clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),lum=c=>.2126*c[0]+.7152*c[1]+.0722*c[2];
let seed=913245;const rnd=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
function opt(tiles,p){return tiles.map(t=>{let j=0;for(let k=1;k<t.E.length;k++)if(t.E[k]+p*C[k]<t.E[j]+p*C[j] || (t.E[k]+p*C[k]===t.E[j]+p*C[j]&&C[k]<C[j]))j=k;return j})}
function value(tiles,sel){let obj=0,cost=0;sel.forEach((k,i)=>{obj+=tiles[i].E[k];cost+=C[k]});return {obj,cost}}
function dual(tiles,p,B){return tiles.reduce((s,t)=>s+Math.min(...t.E.map((e,k)=>e+p*C[k])),0)-p*B}
function hull(t){
 let p=[];for(let c of [1,2,4,8,16]){let best=-1;for(let k=0;k<t.E.length;k++)if(C[k]===c&&(best<0||t.E[k]<t.E[best]))best=k;
  if(best>=0&&(p.length===0||t.E[best]<p[p.length-1].e))p.push({c,e:t.E[best],k:best});}
 let h=[];for(let q of p){while(h.length>1){let a=h[h.length-2],b=h[h.length-1];if((b.e-a.e)*(q.c-b.c)>=(q.e-b.e)*(b.c-a.c))h.pop();else break;}h.push(q)}
 let events=[];for(let j=h.length-1;j>0;j--){let a=h[j],b=h[j-1];events.push({p:(b.e-a.e)/(a.c-b.c),save:a.c-b.c,from:a.k,to:b.k});}
 return {start:h[h.length-1].k,events};
}
function exact(tiles,B){let hs=tiles.map(hull),sel=hs.map(h=>h.start),c=value(tiles,sel).cost,ev=hs.flatMap((h,i)=>h.events.map(e=>({...e,i}))).sort((a,b)=>a.p-b.p||a.i-b.i);
 let p=0,n=0;for(let e of ev){if(c<=B)break;sel[e.i]=e.to;c-=e.save;p=e.p;n++;}
 const v=value(tiles,sel),L=dual(tiles,p,B);return {sel,p,...v,L,gap:v.obj-L,events:ev.length,selectedEvents:n};
}
function hist(tiles,B,binsPerOct=8,refine=true){
 let hs=tiles.map(hull),sel0=hs.map(h=>h.start),c0=value(tiles,sel0).cost,events=hs.flatMap((h,i)=>h.events.map(e=>({...e,i})));
 if(c0<=B)return {sel:sel0,p:0,...value(tiles,sel0),L:dual(tiles,0,B),gap:0,events:events.length,refined:0};
 const hist=new Map();for(let e of events){let bin=Math.floor(Math.log2(e.p)*binsPerOct);hist.set(bin,(hist.get(bin)||0)+e.save)}
 let before=c0,which=null;for(let [bin,save] of Array.from(hist.entries()).sort((a,b)=>a[0]-b[0])){if(before-save<=B){which=bin;break;}before-=save;}
 let p=2**((which+1)/binsPerOct),selection=opt(tiles,p);
 if(!refine){let v=value(tiles,selection),L=dual(tiles,p,B);return {sel:selection,p,...v,L,gap:v.obj-L,events:events.length,refined:0}}
 // A bounded second-stage sort of just the crossing bucket, while all earlier buckets are selected.
 let c=c0,sel=sel0.slice(),bucket=[];
 for(let e of events){let bin=Math.floor(Math.log2(e.p)*binsPerOct);if(bin<which){sel[e.i]=e.to;c-=e.save}else if(bin===which)bucket.push(e)}
 bucket.sort((a,b)=>a.p-b.p||a.i-b.i);
 for(let e of bucket){if(c<=B)break;sel[e.i]=e.to;c-=e.save;p=e.p}
 let v=value(tiles,sel),L=dual(tiles,p,B);return {sel,p,...v,L,gap:v.obj-L,events:events.length,refined:bucket.length};
}
function dp(tiles,B){let z=arr(B+1,()=>Infinity);z[0]=0;for(let t of tiles){let n=arr(B+1,()=>Infinity);for(let c=0;c<=B;c++)if(Number.isFinite(z[c]))for(let k=0;k<t.E.length;k++)if(c+C[k]<=B)n[c+C[k]]=Math.min(n[c+C[k]],z[c]+t.E[k]);z=n;}return Math.min(...z)}
let cert={cases:0,viol:0,feasible:0,histMiss:0,maxSlack:0,maxRatio:0,maxRefined:0,maxGap:0};
for(let rep=0;rep<1500;rep++){let N=4+Math.floor(16*rnd()),tiles=arr(N,i=>({E:rnd()<.18?[0]:arr(7,k=>k===0?0:Math.floor(rnd()*50)/20)})),lo=tiles.reduce((s,t)=>s+Math.min(...C.slice(0,t.E.length)),0),B=lo+Math.floor(rnd()*(16*N-lo+1)),a=exact(tiles,B),h=hist(tiles,B),g=hist(tiles,B,8,false),best=dp(tiles,B);cert.cases++;
 if(a.cost>B||h.cost>B||g.cost>B)cert.feasible++;
 if(a.L>best+1e-10||h.L>best+1e-10||g.L>best+1e-10||a.obj-best>a.gap+1e-10||h.obj-best>h.gap+1e-10||g.obj-best>g.gap+1e-10)cert.viol++;
 if(a.cost!==h.cost||Math.abs(a.obj-h.obj)>1e-10)cert.histMiss++;
 cert.maxSlack=Math.max(cert.maxSlack,B-a.cost);cert.maxRefined=Math.max(cert.maxRefined,h.events?h.refined/h.events:0);cert.maxGap=Math.max(cert.maxGap,a.obj-best);
}
// scene-wide original image proxy, no independent tile seams: moving textured floor, masonry, foliage,
// reflective armoured character silhouette and narrow light sweep. No actual shading or reconstruction.
function scene(mode,f){const w=W*T,h=H*T;let rgb=[],id=[],newLight=[];
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){
  let u=x/w,v=y/h,xx=x+(mode==="static"?0:f*.62),yy=y+(mode==="static"?0:f*.25),brick=(Math.floor(xx/23)+Math.floor(yy/13))%2,edge=(xx%23<1.1||yy%13<1.1),a=v>.53?.16+.09*Math.sin(xx*(.11+.7*v)+yy*.65):.23+.025*brick+.04*Math.sin(xx*.024+yy*.043),c=v>.53?[a*1.05,a*.86,a*.66]:[a*1.06,a*.95,a*.83];let cls=0,novel=false;
  if(v<.53&&edge)c=mul(c,.62);
  // soft broad shadow moves, thin metallic glint in held-out novel-light scene.
  let sh=1-.36*Math.exp(-((u-.65-.025*f)**2/.011+(v-.71)**2/.017));c=mul(c,sh);
  if(u>.06&&u<.26&&v>.13&&v<.43){let a=.17+.05*Math.sin(2.1*xx+1.7*yy)+.06*Math.sin(xx*.14);c=[.11+.07*a,.26+a,.15+.4*a];cls=1}
  let cx=.46+(mode==="static"?0:.027*f),cy=.49;let dx=(u-cx)/.105,dy=(v-cy)/.29,head=((u-cx)/.054)**2+((v-(cy-.29))/.078)**2;
  if(dx*dx+dy*dy<1||head<1){let l=.25+.14*Math.sqrt(Math.max(0,1-dx*dx-Math.min(1,dy*dy))),stripe=.07*Math.sin(xx*.95+yy*.68);c=head<1?[.57,.37,.21]:[l+stripe,l*.98+stripe*.35,l*.78];cls=2}
  if(mode==="novel"&&f>=2&&u>.72&&u<.88&&v>.22&&v<.47){let z=.55*Math.exp(-((x-w*(.77+.02*f))**2)/.75);c=add(c,[z,z*.6,z*.15]);novel=true}
  if(u>.78&&u<.95&&v>.76&&v<.90){let t=.06*Math.sin(xx*1.4+yy*.32);c=[.30+t,.30-.2126/.7152*t,.24];cls=4}
  if(v<.04||v>.965){c=[.025,.03,.03];cls=5}
  rgb.push(c.map(v=>clamp(v)));id.push(cls);newLight.push(novel);
 }return {rgb,id,newLight,w,h};
}
function add(a,b){return a.map((x,i)=>x+b[i])}function mul(a,k){return a.map(x=>x*k)}
function tileStats(im,tx,ty){let pix=[],rgb=[0,0],luma=[0,0],mean=0,n=0,mask=new Set(),novel=false;
 for(let y=0;y<T;y++)for(let x=0;x<T;x++){let ix=tx*T+x,iy=ty*T+y,p=im.rgb[iy*im.w+ix];pix.push(p);mask.add(im.id[iy*im.w+ix]);novel=novel||im.newLight[iy*im.w+ix];if(x%2===y%2){let b=lum(p);mean+=b;n++;for(let j=0;j<2;j++){let q=im.rgb[Math.min(im.h-1,iy+(j===1?1:0))*im.w+Math.min(im.w-1,ix+(j===0?1:0))];luma[j]+=(lum(q)-b)**2;rgb[j]+=Math.max(...q.map((v,k)=>(v-p[k])**2));}}}
 let scale=mean/n+.02;
 function errors(sx,sy){let M=0,WI=0,phase=arr(sx*sy,()=>0),phasePeak=arr(sx*sy,()=>0);for(let y=0;y<T;y+=sy)for(let x=0;x<T;x+=sx){let b=[];for(let yy=0;yy<sy;yy++)for(let xx=0;xx<sx;xx++)b.push(pix[(y+yy)*T+x+xx]);let a=[0,1,2].map(k=>b.reduce((s,p)=>s+p[k],0)/b.length);let variance=b.reduce((s,p)=>s+p.reduce((q,z,k)=>q+(z-a[k])**2,0),0);M+=variance;let wi=0;for(let j=0;j<b.length;j++){let e=variance+b.length*b[j].reduce((s,z,k)=>s+(z-a[k])**2,0);phase[j]+=e;wi=Math.max(wi,e);phasePeak[j]=Math.max(phasePeak[j],...b.flatMap(p=>p.map((v,k)=>Math.abs(v-b[j][k]))));}WI+=wi;}
  let den=T*T*3*scale*scale;return {avg:M/den,expected:phase.reduce((s,v)=>s+v,0)/phase.length/den,worst:Math.max(...phase)/den,worstIndependent:WI/den,phase:phase.map(v=>v/den),peak:Math.max(...phasePeak)};
 }
 let errs=rates.map(([x,y])=>errors(x,y));
 return {contrast:luma.map(v=>Math.sqrt(v/n)/scale),rgb:rgb.map(v=>Math.sqrt(v/n)/scale),errs,mask,novel};
}
function maxNear(tiles,x,y,fn){let a=null;for(let j=-1;j<=1;j++)for(let i=-1;i<=1;i++){let v=fn(tiles[clamp(y+j,0,H-1)*W+clamp(x+i,0,W-1)]);a=a===null?v.slice():a.map((z,k)=>Math.max(z,v[k]));}return a}
function ratesRGB(t,p,key){if(t.protect)return 0;let c=t[key],r=c.map(v=>+(v*.5<=p)+ +(v*1.12<=p)),x=Math.min(r[0],r[1]+1),y=Math.min(r[1],r[0]+1);return rates.findIndex(q=>q[0]===2**x&&q[1]===2**y)}
function threshold(tiles,B,key){let lo=0,hi=100,sel;for(let i=0;i<50;i++){let p=(lo+hi)/2,cur=tiles.map(t=>key==="cap"?t.E.reduce((k,e,j)=>e<=p&&C[j]<C[k]?j:k,0):ratesRGB(t,p,key));if(value(tiles,cur).cost<=B){sel=cur;hi=p}else lo=p;}return sel}
let sceneResults=[];
for(let mode of ["static","motion","novel"])for(let f=1;f<=F;f++){
 let prior=scene(mode,f-1),current=scene(mode,f),p=arr(W*H,i=>tileStats(prior,i%W,Math.floor(i/W))),q=arr(W*H,i=>tileStats(current,i%W,Math.floor(i/W)));
 let tiles=p.map((t,i)=>{let x=i%W,y=Math.floor(i/W),now=q[i],refresh=(3*x+5*y+f)%8===0;
 // protect known hero, UI and geometry-ID transitions; do not magically detect new lighting inside same material.
 let protectedTile=refresh||t.mask.has(2)||now.mask.has(2)||t.mask.has(5)||now.mask.has(5)||t.mask.size>1||now.mask.size>1;
 let Eavg=maxNear(p,x,y,t=>t.errs.map(e=>e.avg)),Epoint=maxNear(p,x,y,t=>t.errs.map(e=>e.worst)),Eind=maxNear(p,x,y,t=>t.errs.map(e=>e.worstIndependent)),contrastMax=maxNear(p,x,y,t=>t.contrast),rgbMax=maxNear(p,x,y,t=>t.rgb);
 return {protect:protectedTile,E:protectedTile?[0]:Epoint,Eavg:protectedTile?[0]:Eavg,Eind:protectedTile?[0]:Eind,contrastMax,rgbMax,p:t,q:now}});
 let minCost=tiles.reduce((s,t)=>s+(t.protect?16:1),0);
 for(let frac of [.60,.75,.90]){
 let B=Math.floor(tiles.length*16*frac);if(B<minCost)continue;
 let base=threshold(tiles,B,"rgbMax"),nat=threshold(tiles,B,"contrastMax"),cap=threshold(tiles,B,"cap"),h=hist(tiles,B),coarse=hist(tiles,B,8,false),ex=exact(tiles,B),av=exact(tiles.map(t=>({...t,E:t.Eavg})),B),ind=exact(tiles.map(t=>({...t,E:t.Eind})),B);
 let all={native:nat,rgb:base,cap,dual:ex.sel,hist:h.sel,histCoarse:coarse.sel,dualAvg:av.sel,dualIndependent:ind.sel},summary={};
 for(let [name,sel] of Object.entries(all)){
  let cost=0,obj=0,worst=0,worstIndependent=0,random=0,peak=0,mean=0,wrongNovel=0;
  sel.forEach((k,i)=>{let t=tiles[i],e=t.q.errs[k];cost+=C[k];obj+=t.E[k];worst+=e.worst;worstIndependent+=e.worstIndependent;random+=e.phase[(i+7*f)%e.phase.length];peak=Math.max(peak,e.peak);mean+=e.expected;if(mode==="novel"&&t.q.novel)wrongNovel+=e.worst});
  summary[name]={cost,obj:obj/tiles.length,worst:worst/tiles.length,worstIndependent:worstIndependent/tiles.length,random:random/tiles.length,expected:mean/tiles.length,peak,wrongNovel};
 }
 sceneResults.push({mode,f,frac,B,minCost,summary,exact:{events:ex.events,gap:ex.gap,slack:B-ex.cost},hist:{events:h.events,refined:h.refined,gap:h.gap,slack:B-h.cost,same:h.cost===ex.cost&&Math.abs(h.obj-ex.obj)<1e-10},histCoarse:{slack:B-coarse.cost,gap:coarse.gap}});
 }
}
return {rates,C,cert,sceneResults};
}
const result=run();if(result.cert.viol||result.cert.feasible||result.cert.histMiss||result.sceneResults.some(s=>!s.hist.same))throw Error("unexpected certificate or histogram mismatch");console.log(JSON.stringify(result,null,2));
