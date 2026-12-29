// Synthetic binary32 normalization. ECMAScript fround models individual rounded operations.
// Run with node probe.mjs. No timing or hardware assertions.
const F=Math.fround, LOW=2**(-126), HIGH=F((2-2**(-23))*2**127), ZERO=[0,0,0];
function sq(v){return F(F(F(v[0]*v[0])+F(v[1]*v[1]))+F(v[2]*v[2]));}
function legacy(v){if(!v.every(Number.isFinite))return ZERO;let l=sq(v);if(l===0)return ZERO;let n=F(Math.sqrt(l));return v.map(x=>F(x/n));}
function scaled(v){let m=Math.max(...v.map(Math.abs));if(!Number.isFinite(m)||m===0)return ZERO;let u=v.map(x=>F(x/m)), n=F(Math.sqrt(sq(u)));return u.map(x=>F(x/n));}
function hybrid(v){if(!v.every(Number.isFinite))return {mode:'invalid',out:ZERO};let l=sq(v);if(l>=LOW&&Number.isFinite(l)){let n=F(Math.sqrt(l));return {mode:'legacy',out:v.map(x=>F(x/n))};}if(v.every(x=>x===0))return {mode:'zero',out:ZERO};return {mode:'scale',out:scaled(v)};}
function widened(v){if(!v.every(Number.isFinite))return ZERO;let n=Math.sqrt(v.reduce((s,x)=>s+x*x,0));return n===0?ZERO:v.map(x=>F(x/n));}
function oracle(v){if(!v.every(Number.isFinite))return ZERO;let n=Math.hypot(...v);return n===0?ZERO:v.map(x=>x/n);}
function err(a,b){return Math.hypot(...a.map((x,i)=>x-b[i]));}
function rng(seed){return ()=>{seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return (seed>>>0)/4294967296;};}
const families=['ordinary','huge','tiny','subnormal','mixed','threshold','axes','nonfinite'];
const results=[];
for(const seed of [0xA51972,0x7AE991]){
 const r=rng(seed);
 for(const family of families){
  const stats={seed,family,n:0,legacy_bad:0,hybrid_bad:0,scaled_bad:0,widened_bad:0,hybrid_scale:0,hybrid_legacy:0,hybrid_invalid_or_zero:0,hybrid_parity_fail:0,max_legacy:0,max_hybrid:0,max_scaled:0,max_widened:0};
  for(let i=0;i<2048;i++){
   let e=0, v;
   switch(family){
    case 'ordinary': e=-20+Math.floor(r()*41);break;
    case 'huge': e=64+Math.floor(r()*64);break;
    case 'tiny': e=-125+Math.floor(r()*63);break;
    case 'subnormal': e=-149+Math.floor(r()*24);break;
    case 'mixed': v=[0,1,2].map(()=>F((r()*2-1)*2**(-149+Math.floor(r()*277))));break;
    case 'threshold': e=(r()<.5?-63:63)+(Math.floor(r()*9)-4);break;
    case 'axes': v=[0,0,0];v[i%3]=F((i%2?-1:1)*2**(-149+Math.floor(r()*277)));if(i%17===0)v=ZERO;break;
    case 'nonfinite': v=[NaN,Infinity,-Infinity,0][i%4];v=[v,1,2];break;
   }
   if(!v)v=[0,1,2].map(()=>F((r()*2-1)*2**e));
   const o=oracle(v), a=legacy(v), h=hybrid(v), s=scaled(v), w=widened(v);
   for(const [name,out] of [['legacy',a],['hybrid',h.out],['scaled',s],['widened',w]]){
    let q=err(out,o);if(!Number.isFinite(q)||q>4e-7)stats[name+'_bad']++;
    stats['max_'+name]=Math.max(stats['max_'+name],q);
   }
   if(h.mode==='scale')stats.hybrid_scale++;else if(h.mode==='legacy'){stats.hybrid_legacy++;if(!h.out.every((x,j)=>Object.is(x,a[j])))stats.hybrid_parity_fail++;}else stats.hybrid_invalid_or_zero++;
   stats.n++;
  }
  results.push(stats);
 }
}
const corners=[[HIGH,HIGH,HIGH],[2**(-149),2**(-149),0],[2**(-149),2**(-148),0],[0,0,0],[0,-0,0],[Infinity,NaN,0],[1e20,1e20,1e20],[1e-30,1e-30,1e-30],[0,2**(-63),2**(-63)],[0,2**63,2**63]].map(a=>a.map(F)).map(v=>({input:v.map(String),legacy:legacy(v),hybrid:hybrid(v),widened:widened(v),reference:oracle(v)}));
console.log(JSON.stringify({threshold:4e-7,results,corners},null,2));