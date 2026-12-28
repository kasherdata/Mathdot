"use strict";
let seed=928371;const rng=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32};
const N=16,NPIX=N*N,T=96,TILE=4,TILES=16,alphas=[.05,.15,.35,.65,1];
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
function quant(v,p){let a=Array.from(v).sort((a,b)=>a-b),x=(a.length-1)*p,i=Math.floor(x);return a[i]*(1-(x-i))+a[Math.min(i+1,a.length-1)]*(x-i)}
function mean(a){return a.reduce((s,x)=>s+x,0)/a.length}
function stats(a){let tiles=Array.from({length:TILES},()=>[]);for(let i=0;i<NPIX;i++){let x=i%N,y=Math.floor(i/N);tiles[Math.floor(y/TILE)*TILE+Math.floor(x/TILE)].push(a[i])}return {avg:mean(a),med:quant(a,.5),tiles:tiles.map(a=>quant(a,.5))}}
function make(f,k){let base=Float64Array.from({length:NPIX},(_,i)=>{let x=i%N,y=Math.floor(i/N);return -1.5+1.1*Math.sin(x*.23+k)+.7*Math.cos(y*.31+k*.7)+.5*(rng()-.5)+.15*x}),
 chroma=Array.from({length:NPIX},()=>{let c=[.04+2*rng(),.04+2*rng(),.04+2*rng()],lum=.2126*c[0]+.7152*c[1]+.0722*c[2];return c.map(x=>x/lum)}),
 g0=(rng()-.5)*2,amp=.45+1.6*rng(),ph=rng()*6.28,loc=Math.floor(rng()*N),other=Float64Array.from(base,(_,i)=>{let x=i%N,y=Math.floor(i/N);return 1.4+.6*Math.sin(y*.45+ph)-.08*x+.4*(rng()-.5)}),frames=[];
 for(let t=0;t<T;t++){
  let g=g0+(f===0?amp*Math.sin(t*.07+ph)-amp*Math.sin(ph):f===1?amp*(+(t>=32)-+(t>=66)) :f===2?amp*.25*(Math.sin(t*.04+ph)-Math.sin(ph)):f===3?amp*.4*(Math.sin(t*.09+ph)-Math.sin(ph)):f===4?amp*.3*(Math.sin(t*.08+ph)-Math.sin(ph)):amp*.5*(Math.sin(t*.045+ph)-Math.sin(ph)));
  let pix=Float64Array.from(base,(b,i)=>{let x=i%N,y=Math.floor(i/N),v=b,dist=Math.abs(x-((loc+Math.floor(t/4))%N));
   if(f===2&&t>0&&dist<2&&y<7)v+=5.5; // narrow moving bright effect, <half tiles.
   if(f===3&&t>=30&&t<65&&x<11)v+=3.1; // broad composition shift (nonidentifiable).
   if(f===4&&t>0){let xx=(x+Math.floor(t/7))%N;v=base[y*N+xx]} // moving camera/scene shift, invalid anchor.
   if(f===5&&t>=40)v=other[i];
   if(f===6&&t>0){v+=.9*(rng()-.5);if(dist<2&&y<7)v+=3.2;} // hard cut without anchor metadata.
   return v+g});
  frames.push({g,pix,stats:stats(pix),chroma})
 }
 return frames}
function tone(x){let l=Math.exp(clamp(x,-80,80));return l/(1+l)}
function paint(L,c){let scale=1;for(let v of c)if(v>1)scale=Math.min(scale,(1/L-1)/(v-1));scale=clamp(scale,0,1);return c.map(v=>L*(1+scale*(v-1)))}
function bench(train,choice){
 seed=train?88711:274917;let out=[];
 for(let f=0;f<7;f++){
  let methods=Object.fromEntries([...alphas.map(a=>"avg"+a),...alphas.map(a=>"median"+a),...alphas.map(a=>"tile"+a),"tile_adaptive","tile_innovation","hybrid","tagged_static"].map(k=>[k,{expSq:0,renderSq:0,temporal:0,pixN:0,n:0,nTemporal:0,max:0}]));
  let violations=0,groupRoutes=0;
  for(let k=0;k<(train?20:40);k++){
   let frames=make(f,k),anchor=frames[0].stats,prev={},ep={};for(let v of Object.keys(methods))ep[v]=0;
   for(let t=0;t<T;t++){
    let frame=frames[t],sf=frame.stats,truth=frame.g-frames[0].g,shift=sf.tiles.map((x,i)=>x-anchor.tiles[i]),tile=quant(shift,.5),spread=quant(shift,.75)-quant(shift,.25),avg=sf.avg-anchor.avg,med=sf.med-anchor.med;
    let q=spread<.18&&Math.abs(tile-med)<.35;groupRoutes+=q;
    for(let a of alphas){ep["avg"+a]+=a*(avg-ep["avg"+a]);ep["median"+a]+=a*(med-ep["median"+a]);ep["tile"+a]+=a*(tile-ep["tile"+a])}
    // Authored reference route only; adaptive follows coherent global changes, slower when tile disagreement.
    let rate=spread<.18?.85:.25;ep.tile_adaptive+=rate*(tile-ep.tile_adaptive);
    // Explicit stable-reference tag for first three families, fallback global median otherwise.
    // NOT an automatic classifier; also show unguarded tile failures.
    let innovation=Math.abs(tile-ep.tile_innovation),fast=innovation>.08?.9:.18;ep.tile_innovation+=fast*(tile-ep.tile_innovation);
    let tagged=f<3||f===6;
    ep.hybrid=tagged?ep.tile_innovation:ep["median"+(choice?.median??.35)];
    ep.tagged_static=tagged?ep["tile"+(choice?.stableTile??.35)]:ep[choice?.fallback??"median0.35"];
    const probes=[0,17,51,88,119,153,204,255];
    for(let v of Object.keys(methods)){
      let s=methods[v],e=ep[v]-truth;s.expSq+=e*e;s.max=Math.max(s.max,Math.abs(e));s.n++;let errs=[];
      for(let i of probes){let ref=tone(frame.pix[i]-truth),pred=tone(frame.pix[i]-ep[v]),er=pred-ref;s.renderSq+=er*er;s.pixN++;if(prev[v]){let diff=er-prev[v][errs.length];s.temporal+=diff*diff;s.nTemporal++}errs.push(er)}
      prev[v]=errs
    }
    // Monotonic achromatic curve and gamut valid hue-order preserving compression.
    let last=-1;for(let i=0;i<32;i++){let L=tone(-12+i*.8-ep.hybrid);if(L<last)violations++;last=L;
      let c=frame.chroma[i],rgb=paint(L,c),Y=.2126*rgb[0]+.7152*rgb[1]+.0722*rgb[2];if(rgb.some(x=>x< -1e-10||x>1+1e-10)||Math.abs(Y-L)>1e-10)violations++;for(let j=0;j<3;j++)for(let k=0;k<3;k++)if((c[j]-c[k])*(rgb[j]-rgb[k])< -1e-10)violations++}
   }
  }
  for(let s of Object.values(methods)){s.exposureRMSE=Math.sqrt(s.expSq/s.n);s.luminanceRMSE=Math.sqrt(s.renderSq/s.pixN);s.temporalRMSE=Math.sqrt(s.temporal/s.nTemporal)}
  out.push({family:f,methods,violations,groupRoutes})
 }
 return out
}
const training=bench(true),pick=(stem,stable=false)=>alphas.reduce((best,a)=>training.filter(r=>!stable||r.family<3||r.family===6).reduce((s,r)=>s+r.methods[stem+a].expSq,0)<training.filter(r=>!stable||r.family<3||r.family===6).reduce((s,r)=>s+r.methods[stem+best].expSq,0)?a:best,alphas[0]),choice={avg:pick("avg"),median:pick("median"),tile:pick("tile"),stableTile:pick("tile",true),stableMedian:pick("median",true),stableAvg:pick("avg",true)};const fallbackNames=[...alphas.map(a=>"avg"+a),...alphas.map(a=>"median"+a)];choice.fallback=fallbackNames.reduce((best,k)=>training.filter(r=>r.family>=3&&r.family!==6).reduce((s,r)=>s+r.methods[k].expSq,0)<training.filter(r=>r.family>=3&&r.family!==6).reduce((s,r)=>s+r.methods[best].expSq,0)?k:best,fallbackNames[0]);const holdout=bench(false,choice);
console.log(JSON.stringify({choice,training,holdout},null,2));
