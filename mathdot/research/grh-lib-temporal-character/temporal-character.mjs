function trial(){
const p=127,P=2*p,qr=new Set(Array.from({length:p-1},(_,i)=>(i+1)*(i+1)%p)),char=i=>i%p===0?0:qr.has(i%p)?1:-1;
const leg=Array.from({length:p},(_,i)=>char(i)||1);
const makePair=a=>a.flatMap(x=>[x,-x]);
let patterns=[['alternating',makePair(Array(p).fill(1))],['unpairedLegendre',Array.from({length:P},(_,i)=>char(i)||1)],['pairedLegendre',makePair(leg)]];
for(let k=0;k<8;k++){let state=(20270101+k*977)>>>0;const h=()=>{state^=state<<13;state^=state>>>17;state^=state<<5;return(state>>>0)/4294967296};patterns.push(['pairedHash'+k,makePair(Array.from({length:p},()=>h()<.5?-1:1))])}
let correlations=[];for(let s=0;s<p;s++)correlations.push(Array.from({length:p},(_,i)=>char(i)*char(i+s)).reduce((a,b)=>a+b,0)); 
let results=[];
for(let N of [16,32,64])for(const [name,seq]of patterns){let G={all:{sum:0,n:0,max:0,lowSum:0,lowN:0,staticSq:0,staticN:0,staticMax:0},aligned:{sum:0,n:0,max:0,lowSum:0,lowN:0,staticSq:0,staticN:0,staticMax:0}};
for(let shift=0;shift<P;shift++){let d=Array.from({length:N},(_,i)=>seq[(shift+i)%P]/2);let stat=d.reduce((a,b)=>a+b,0)/N;for(const a of [G.all,...(shift%2===0?[G.aligned]:[])]){a.staticSq+=stat*stat;a.staticN++;a.staticMax=Math.max(a.staticMax,Math.abs(stat))}
for(let k=1;k<=p;k++){let re=0,im=0,w=2*Math.PI*k/P;for(let i=0;i<N;i++){re+=d[i]*Math.cos(w*i);im+=d[i]*Math.sin(w*i)}
let base=.5*stat,amp=.5*Math.hypot(re,im)/N,rms2=base*base+amp*amp/2,worst=Math.abs(base)+amp;for(const a of [G.all,...(shift%2===0?[G.aligned]:[])]){a.sum+=rms2;a.n++;a.max=Math.max(a.max,worst);if(k<=16){a.lowSum+=rms2;a.lowN++}}}}
for(let [domain,a] of Object.entries(G))results.push({N,name,domain,count:a.n,rms:Math.sqrt(a.sum/a.n),worst:a.max,lowRms:Math.sqrt(a.lowSum/a.lowN),staticRms:Math.sqrt(a.staticSq/a.staticN),staticMax:a.staticMax})
}
let hashStats=[];for(let N of [16,32,64])for(let domain of ['all','aligned']){let a=results.filter(x=>x.N===N&&x.domain===domain&&x.name.startsWith('pairedHash'));hashStats.push({N,domain,rms:Math.sqrt(a.reduce((s,x)=>s+x.rms*x.rms,0)/a.length),worst:Math.max(...a.map(x=>x.worst)),worstRange:[Math.min(...a.map(x=>x.worst)),Math.max(...a.map(x=>x.worst))],lowRms:Math.sqrt(a.reduce((s,x)=>s+x.lowRms*x.lowRms,0)/a.length),staticRms:Math.sqrt(a.reduce((s,x)=>s+x.staticRms*x.staticRms,0)/a.length),staticMax:Math.max(...a.map(x=>x.staticMax))})}
return{charCorrelation0:correlations[0],nonzeroCorrelationRange:[Math.min(...correlations.slice(1)),Math.max(...correlations.slice(1))],results,hashStats}
}
console.log(JSON.stringify(trial(),null,2));
