function run(mode) {
let s=987654321; const random=()=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return s/2**32};
let T=1000/60, reserve=1.4, scales=[1,1.25,1.5,2], level=0, stable=0, hold=0, estimate=11, residual=.2, prevArea=.16, switches=0, misses=0, addedMisses=0, baselineMisses=0, sum=0, focal=0, cuts=0, cutViolations=0, hist=[], stages=[0,0,0,0], spikeMisses=0;
for(let t=0;t<3600;t++){
let phase=t%900, visible=phase<720, cut=phase===0||phase===350, area=visible?(phase<180?.12:phase<350?.25:phase<520?.48:.18):0;
area+=visible?.01*Math.sin(t/17):0; let base=phase<180?8.5:phase<350?11:phase<520?12.8:phase<720?9:13.2;
base+=.45*Math.sin(t/21)+.3*(2*random()-1);
let spike=random()<.018; if(spike)base+=3.7;
let extra=k=>k===0?0:.2+6.8*area*(scales[k]**2-1);
let prior=level, changed=visible&&Math.abs(area-prevArea)>.12;
if(mode==='controller'){
 if(cut||changed||!visible){hold=8;level=0;stable=0;}
 else if(hold>0){hold--;level=0;stable=0;}
 else{
  let budget=T-reserve-estimate-2*residual;
  let permissible=0;for(let k=1;k<4;k++)if(extra(k)*1.15<=budget)permissible=k;
  if(permissible<level||hist.at(-1)>T){level=Math.max(0,Math.min(permissible,level-(hist.at(-1)>T?1:0)));stable=0;}
  else if(permissible>level&&extra(level+1)*1.15+.6<=budget){if(++stable>=12){level++;stable=0;}}
  else stable=0;
 }
} else if(mode==='max')level=visible?3:0;
else if(mode==='instant'){level=0;if(visible)for(let k=1;k<4;k++)if(estimate+extra(k)<=T)level=k;}
if(cut){cuts++;if(level!==0)cutViolations++;}
if(level!==prior)switches++;
let total=base+extra(level)*(0.9+.2*random());
if(base>T)baselineMisses++;
if(total>T){misses++;if(base<=T)addedMisses++;if(spike)spikeMisses++;}
if(visible){focal++;sum+=scales[level];stages[level]++;}
hist.push(total);prevArea=area;
residual=.9*residual+.1*Math.abs(base-estimate);estimate=.85*estimate+.15*base;
}
hist.sort((a,b)=>a-b);
return {mode,misses,baselineMisses,addedMisses,spikeMisses,switches,avgVisibleScale:sum/focal,visibleFrames:focal,stages,cuts,cutViolations,p95:hist[Math.floor(.95*hist.length)],p99:hist[Math.floor(.99*hist.length)]};}
console.log(JSON.stringify(['baseline','max','instant','controller'].map(run),null,2));
