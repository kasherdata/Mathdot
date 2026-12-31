// Read-only Pareto analysis: existing paired PC receipts only; no quality invented.
// node pareto.mjs together-results.json light2-results.json reflection-preservation.json
const DRIVERS=["d3d12","vulkan"];
const POINTS=["left_wall","far_wall","ceiling","arches","floor"];
const TARGET=[53,37,31,60,14]; // actual reported path tracer reference, integer display codes
const GI={d3d12:{native:[48,28,34,68,13],quarter:[59,37,36,74,16],full:[59,38,36,74,16]},vulkan:{native:[60,29,35,71,25],quarter:[50,33,34,68,10],full:[50,33,34,68,10]}};
const gkeys={native:"light2-hall-1-godot-best",quarter:"light2-hall-2-new-quarter-rays",full:"light2-hall-3-new-full-rays"};
const rkeys={native:"reflections-palace-2-godot",quarter:"reflections-palace-4-traced-quarter-rays",full:"reflections-palace-3-traced"};
const hkeys=["together-1-all-off","together-2-reflections","together-3-sky","together-4-film-look","together-5-water","together-6-all-on","together-7-all-on-full-rays"];
const mean=a=>a.reduce((s,v)=>s+v,0)/a.length;
const max=a=>Math.max(...a);
function row(data,driver,key){
 const r=data[driver][key];
 if(!r||r.error_count||r.exit!==0||!Number.isFinite(r.gpu_ms))throw Error("invalid row "+key);
 return {key,median:r.gpu_ms,p95:r.gpu_ms_worst_5_percent,wall:r.frame_ms,video_memory_mb:r.video_memory_mb,size:r.size};
}
function front(rows,fields){
 return rows.filter((r,i)=>!rows.some((s,j)=>i!==j&&fields.every(k=>s[k]<=r[k])&&fields.some(k=>s[k]<r[k]))).map(r=>r.mode);
}
export function analyze(together,light2,images){
 const gi={},refl={},harbor={};
 for(const d of DRIVERS){
  gi[d]=Object.keys(gkeys).map(mode=>{
   const err=GI[d][mode].map((x,i)=>Math.abs(x-TARGET[i])),lo=err.map(x=>Math.max(0,x-1)),hi=err.map(x=>x+1);
   return{mode,...row(light2,d,gkeys[mode]),point_codes:GI[d][mode],abs_errors:err,mae:mean(err),worst:max(err),mae_rounding_interval:[mean(lo),mean(hi)],worst_rounding_interval:[max(lo),max(hi)]};
  });
  refl[d]=Object.keys(rkeys).map(mode=>{
   let img=mode==="full"?{regions:{whole:{MAE_code:0},floor:{MAE_code:0,pixels_over_10_pct:0},sphere_band:{MAE_code:0,pixels_over_10_pct:0}}}:images[d].targets[mode];
   return {mode,...row(together,d,rkeys[mode]),whole_mae_to_full:img.regions.whole.MAE_code,floor_mae_to_full:img.regions.floor.MAE_code,sphere_mae_to_full:img.regions.sphere_band.MAE_code,floor_pixels_over10:img.regions.floor.pixels_over_10_pct,sphere_pixels_over10:img.regions.sphere_band.pixels_over_10_pct};
  });
  const rows=hkeys.map((k,i)=>({mode:k,...row(together,d,k),count:i===0?0:i<=4?1:4,quality:null}));
  const base=rows[0].median,items=rows.slice(1,5).map(x=>({mode:x.mode,cost:x.median-base})).sort((a,b)=>a.cost-b.cost);
  const add=base+items.reduce((s,x)=>s+x.cost,0);
  const budgets=[4.0,4.5,4.7,5.3,5.4,6.25];
  // Equal-count greedy is deliberately NOT a utility/quality objective; only exposes nonadditive cost failures.
  const cost_only=budgets.map(b=>{
   let pred=base,subset=[];for(const item of items)if(pred+item.cost<=b){pred+=item.cost;subset.push(item.mode);}
   let feasible=rows.filter(r=>r.median<=b),p95=rows.filter(r=>r.p95<=b);
   return{budget_ms:b,greedy_count_only:{subset,predicted_cost:pred,measured:false},measured_median_feasible:feasible.map(x=>x.mode),measured_p95_feasible:p95.map(x=>x.mode),max_measured_count:feasible.length?max(feasible.map(x=>x.count)):null};
  });
  harbor[d]={rows,additive_all_on_prediction:add,measured_all_on:rows[5].median,residual:rows[5].median-add,cost_only};
 }
 const robustGI=Object.keys(gkeys).map((mode,i)=>{let r=DRIVERS.map(d=>gi[d][i]);let hi=max(r.map(x=>x.mae_rounding_interval[1])),lo=max(r.map(x=>x.mae_rounding_interval[0]));return{mode,median:max(r.map(x=>x.median)),p95:max(r.map(x=>x.p95)),wall:max(r.map(x=>x.wall)),mae:max(r.map(x=>x.mae)),worst:max(r.map(x=>x.worst)),mae_rounding_interval:[lo,hi],worst_rounding_interval:[max(r.map(x=>x.worst_rounding_interval[0])),max(r.map(x=>x.worst_rounding_interval[1]))]};});
 const robustRefl=Object.keys(rkeys).map((mode,i)=>{let r=DRIVERS.map(d=>refl[d][i]);return{mode,median:max(r.map(x=>x.median)),p95:max(r.map(x=>x.p95)),wall:max(r.map(x=>x.wall)),whole_mae_to_full:max(r.map(x=>x.whole_mae_to_full)),floor_mae_to_full:max(r.map(x=>x.floor_mae_to_full)),sphere_mae_to_full:max(r.map(x=>x.sphere_mae_to_full))};});
 const robustHarbor=hkeys.map((mode,i)=>{let r=DRIVERS.map(d=>harbor[d].rows[i]);return{mode,median:max(r.map(x=>x.median)),p95:max(r.map(x=>x.p95)),wall:max(r.map(x=>x.wall)),quality:null,count:r[0].count};});
 return {GI:{target_codes:TARGET,point_names:POINTS,by_driver:gi,observed_front:{d3d12:front(gi.d3d12,["median","mae","worst"]),vulkan:front(gi.vulkan,["median","mae","worst"]),robust:front(robustGI,["p95","mae","worst"])},robust_rows:robustGI},
 reflection_preservation:{warning:"Same-backend full-ray JPEG target, not physical truth or perceptual quality.",by_driver:refl,robust_rows:robustRefl,front:front(robustRefl,["p95","whole_mae_to_full","floor_mae_to_full","sphere_mae_to_full"])},
 harbor:{quality_unknown:true,by_driver:harbor,robust_rows:robustHarbor,robust_measured_p95_feasibility:[4,4.5,4.7,5.3,5.4,6.25].map(b=>({budget:b,rows:robustHarbor.filter(x=>x.p95<=b).map(x=>x.mode)}))}};
}
if(typeof process!=="undefined"&&process.argv[1]?.endsWith("pareto.mjs")){
 const {readFileSync}=await import("node:fs");
 if(process.argv.length!==5)throw Error("three exact input JSON files required");
 console.log(JSON.stringify(analyze(...process.argv.slice(2).map(p=>JSON.parse(readFileSync(p,"utf8")))),null,2));
}
