// Read-only analysis of existing PC receipt JSON. No engine or GPU run.
// node summarize.mjs together-results.json light2-results.json > summary.json
export function summarize(together,light2){
 const out={};
 const pairs=[["traced_vs_native","reflections-palace-2-godot","reflections-palace-3-traced"],["quarter_vs_native","reflections-palace-2-godot","reflections-palace-4-traced-quarter-rays"],["water_1440","water-sea-5-plain-1440p","water-sea-6-new-1440p"],["film_night","look-night-1-godot-auto-exposure","look-night-2-film"],["harbor_combined","together-1-all-off","together-6-all-on"]];
 const lpairs=[["GI_full_vs_native","light2-hall-1-godot-best","light2-hall-3-new-full-rays"],["GI_quarter_vs_native","light2-hall-1-godot-best","light2-hall-2-new-quarter-rays"],["GI_full_vs_quarter","light2-hall-2-new-quarter-rays","light2-hall-3-new-full-rays"],["harbor_five","light2-harbor-1-all-off","light2-harbor-2-all-five-quarter-rays"]];
 for(const [name,data,ps] of [["together",together,pairs],["light2",light2,lpairs]]){
  out[name]={};
  for(const driver of ["d3d12","vulkan"]){
   const rows=data[driver];if(!rows)throw Error("missing driver");
   const max={};let valid=0;
   for(const [key,r] of Object.entries(rows)){
    if(r.error_count||r.exit!==0||!Number.isFinite(r.gpu_ms))continue;
    valid++;
    for(const [p,v] of Object.entries(r.passes))if(v>0&&(!max[p]||max[p].pass_mean_ms<v))max[p]={row:key,pass_mean_ms:v,frame_median_ms:r.gpu_ms,size:r.size};
   }
   const comparisons=ps.map(([label,a,b])=>{const A=rows[a],B=rows[b];if(!A||!B||A.error_count||B.error_count||A.exit!==0||B.exit!==0||String(A.size)!==String(B.size))throw Error(label+" invalid pair");return{label,off:a,on:b,size:A.size,off_ms:A.gpu_ms,on_ms:B.gpu_ms,delta_ms:B.gpu_ms-A.gpu_ms,frame_time_percent:100*(B.gpu_ms/A.gpu_ms-1),fps_percent:100*(A.gpu_ms/B.gpu_ms-1)}});
   out[name][driver]={valid_rows:valid,max_labels:Object.entries(max).map(([label,detail])=>({label,...detail})).sort((a,b)=>b.pass_mean_ms-a.pass_mean_ms),comparisons};
  }
 }
 out.target_savings=[6.25,9.8,16.1,19.86].map(ms=>({frame_ms:ms,starting_fps:1000/ms,target_10pct_fps_gain_ms:ms-ms/1.1,target_20pct_fps_gain_ms:ms-ms/1.2}));
 return out;
}
if(typeof process!=="undefined"&&process.argv[1]?.endsWith("summarize.mjs")){
 const {readFileSync}=await import("node:fs");
 if(process.argv.length!==4)throw Error("two exact receipt JSON files required");
 console.log(JSON.stringify(summarize(JSON.parse(readFileSync(process.argv[2],"utf8")),JSON.parse(readFileSync(process.argv[3],"utf8"))),null,2));
}
