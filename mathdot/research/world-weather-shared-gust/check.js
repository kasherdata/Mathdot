// Deterministic input synchronization and rain shelter arithmetic.
// Run node check.js > result.json. No engine/CFD/GPU/output visualization.
const users=[{name:"tree",x:0,gain:1,hz:60},{name:"near_cloak",x:3,gain:.45,hz:30},
 {name:"smoke",x:6,gain:1.2,hz:10},{name:"grass",x:9,gain:.65,hz:12},
 {name:"snow",x:12,gain:.6,hz:4},{name:"banner",x:15,gain:1,hz:30}];
const speed=6,sigma=1.5,time0=1,base=.6,amp=1.5;
const gauss=(x,t)=>Math.exp(-.5*((x-speed*(t-time0))/sigma)**2);
const truth=(u,t,A=amp)=>u.gain*(base+A*gauss(u.x,t));
const N=1440,dt=1/240;
const methods=["same_global_pulse","shared_local_last_hold","shared_local_linear_authored","exact_local_clock"];
let stats={};
for(const mode of methods) stats[mode]={};
for(const u of users){
 let maxTruth=0,maxStrong=0,overCap=0,truthOn=null;
 for(const m of methods){let sum=0,max=0,on=null,last=null,jump=0;
  for(let k=0;k<N;k++){
   const t=k*dt,ref=truth(u,t);
   const at=Math.floor(t*u.hz+1e-9)/u.hz;
   const fraction=(t-at)*u.hz;
   let pred;
   if(m==="same_global_pulse") pred=u.gain*(base+amp*gauss(0,t));
   else if(m==="shared_local_last_hold") pred=truth(u,at);
   else if(m==="shared_local_linear_authored") pred=truth(u,at)*(1-fraction)+truth(u,at+1/u.hz)*fraction;
   else pred=truth(u,t);
   const error=Math.abs(ref-pred);sum+=error*error;max=Math.max(max,error);
   const threshold=u.gain*(base+.5*amp);
   if(ref>=threshold&&truthOn===null)truthOn=t;
   if(pred>=threshold&&on===null)on=t;
   if(last!==null)jump=Math.max(jump,Math.abs(last-pred));last=pred;
   if(m==="exact_local_clock"){maxTruth=Math.max(maxTruth,ref);const strong=truth(u,t,5);maxStrong=Math.max(maxStrong,strong);if(strong>2.5)overCap++;}
  }
  stats[m][u.name]={rms_wind_input_mps:Math.sqrt(sum/N),max_wind_error_mps:max,onset_error_s:on===null||truthOn===null?null:on-truthOn,max_sample_jump_mps:jump};
 }
 stats.exact_local_clock[u.name].reference_onset_s=truthOn;
 stats.exact_local_clock[u.name].weak_peak_mps=maxTruth;
 stats.exact_local_clock[u.name].strong_peak_mps=maxStrong;
 stats.exact_local_clock[u.name].strong_samples_over_living_air_component_cap=overCap;
}
// Concrete rain roof witness: vertical line vs slanted trajectories, not
// a simulation or proposed rain change. Height3m and horizontal wind 0..8,
// vertical fall speed10m/s. Roof interval [0,4] extends indefinitely in z.
let roof=[];
for(let wx of [0,2,4,6,8]){
 let n=0,falseWet=0,falseDry=0;
 const shift=3*wx/10;
 for(let k=0;k<4000;k++){
  const ground=-3+(k+.5)*10/4000;
  const vertical=ground>=0&&ground<=4;
  const upwind=ground-shift,real=upwind>=0&&upwind<=4;
  n++;if(!vertical&&real)falseWet++;if(vertical&&!real)falseDry++;
 }
 roof.push({horizontal_mps:wx,fall_mps:10,roof_height_m:3,
  drift_m:shift,trajectory_tilt_deg:Math.atan2(wx,10)*180/Math.PI,
  queries:n,vertical_false_exposed:falseWet,vertical_false_sheltered:falseDry});
}
console.log(JSON.stringify({scope:"calculated authored gust forcing and analytic planar roof test, no visual, sensor, dynamics or CFD",users,stats,roof},null,2));
