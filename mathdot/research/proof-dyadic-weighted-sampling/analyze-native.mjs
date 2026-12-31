// node analyze.mjs <captured actual --test log>, refuses incomplete groups.
import {readFileSync} from 'node:fs';
const log=readFileSync(process.argv[2],'utf8');
const rows=[];
for(const l of log.split(/\r?\n/)){
 if(!l.includes('MATHDOT_WEIGHTED_BENCH '))continue;
 const pairs=Object.fromEntries([...l.matchAll(/([a-z_]+)=([0-9]+)/g)].map(x=>[x[1],x[2]]));
 const keys=['n','family','rep','count','legacy_ns','cached_ns','prepared_ns','cached_setup_ns','prepared_setup_ns','hash'];
 if(keys.some(k=>!(k in pairs)))throw Error('malformed benchmark row');
 rows.push(Object.fromEntries(keys.map(k=>[k,k==='hash'?pairs[k]:Number(pairs[k])])));
}
if(rows.length!==60)throw Error('expected 60 rows, got '+rows.length);
const median=a=>a.slice().sort((x,y)=>x-y)[Math.floor(a.length/2)];
const result=[];
for(let n of [16,64,512,4096])for(let family=0;family<3;family++){
 const r=rows.filter(x=>x.n===n&&x.family===family);
 if(r.length!==5||new Set(r.map(x=>x.rep)).size!==5||r.some(x=>x.count!==8192||x.legacy_ns<=0||x.cached_ns<=0||x.prepared_ns<=0))throw Error('incomplete or invalid group');
 const p=median(r.map(x=>x.prepared_ns/x.count)),c=median(r.map(x=>x.cached_ns/x.count)),b=median(r.map(x=>x.legacy_ns/x.count)),ps=median(r.map(x=>x.prepared_setup_ns)),cs=median(r.map(x=>x.cached_setup_ns));
 const crossing=(setupDiff,querySavings)=>querySavings>0?Math.max(0,Math.ceil(setupDiff/querySavings)):null;
 result.push({n,family,legacy_ns_per_draw:b,cached_ns_per_draw:c,prepared_ns_per_draw:p,prepared_setup_ns:ps,cached_setup_ns:cs,cached_speed_ratio:c/p,legacy_speed_ratio:b/p,break_even_versus_cached_draws:crossing(ps-cs,c-p),break_even_vs_legacy_draws:crossing(ps,b-p),prepared_amortized_at:[1,16,256,8192].map(draws=>({draws,ns_per_draw:p+ps/draws})),note:family===2?'fallback; should preserve mapping, no speed benefit expected':'accepted dyadic'});
}
console.log(JSON.stringify({warning:'Medians from actual isolated test microbenchmark, not game FPS. Check native parity test exit and build options separately.',rows:result},null,2));
