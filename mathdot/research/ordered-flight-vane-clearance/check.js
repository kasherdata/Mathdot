// Original authored parallel feather-strip specialist. No third-party code.
const N=12,T=240,L=.26, y0=.06, W=.035, thick=.0006;
const stats={pose_count:T,feathers:N,ordinary_rigid:{collision_pairs:0,max_tip_shift_mm:0},ordinary_uniform:{collision_pairs:0,max_tip_shift_mm:0,sum_tip_shift_mm:0},candidate:{collision_pairs:0,max_tip_shift_mm:0,sum_tip_shift_mm:0,refused:0},overlapping_pairs:0,static_uniform_ramp:null};
function edges(p){
 let e=[];
 for(let i=0;i<N;i++)for(let j=i+1;j<N;j++){
  // Center x_i(y)=a_i+b_i*y; rectangular vanes truncated to [y0,L].
  const a=p[j].x-p[i].x,b=p[j].fan-p[i].fan;
  let lo=y0,hi=L;
  if(Math.abs(b)<1e-14){if(Math.abs(a)>W)continue;}
  else {let u=(-W-a)/b,v=(W-a)/b;lo=Math.max(lo,Math.min(u,v));hi=Math.min(hi,Math.max(u,v));}
  if(lo>hi)continue;
  // z_j - z_i = (root_j-root_i) + (slope_j-slope_i + lift_j-lift_i)*y.
  // Minimum permitted slope difference maximized at endpoint.
  let dz=p[j].z-p[i].z, ds=p[j].slope-p[i].slope;
  const need=Math.max((thick-dz)/lo-ds,(thick-dz)/hi-ds);
  e.push({i,j,lo,hi,dz,ds,need});
 }
 return e;
}
function pose(t){return Array.from({length:N},(_,i)=>({x:i*.026,z:i*.0008,
 fan:(i-(N-1)/2)*(.020+.022*Math.sin(t)),
 slope:.015*Math.sin(t*2+i*.36)+.012*Math.cos(t*3-i*.52)}));}
let poses=Array.from({length:T},(_,k)=>edges(pose(2*Math.PI*k/T)));
const globalRamp=Math.max(0,...poses.flatMap(e=>e.map(q=>q.need/(q.j-q.i))));
stats.static_uniform_ramp=globalRamp;
function check(e,a){let bad=0;for(let q of e){if(Math.min(q.dz+(q.ds+a[q.j]-a[q.i])*q.lo,q.dz+(q.ds+a[q.j]-a[q.i])*q.hi)<thick-1e-12)bad++;}return bad;}
let prevU=null,prevA=null,firstU=null,firstA=null;
let union=Array(N).fill(0);for(let j=0;j<N;j++)for(let e of poses)for(let q of e)if(q.j===j)union[j]=Math.max(union[j],union[q.i]+q.need);
stats.ordinary_static_per_feather={collision_pairs:poses.reduce((s,e)=>s+check(e,union),0),max_tip_shift_mm:Math.max(...union)*L*1000,mean_tip_shift_mm:union.reduce((x,y)=>x+y,0)/N*L*1000};
for(let e of poses){
 stats.overlapping_pairs+=e.length;
 let z=Array(N).fill(0);
 stats.ordinary_rigid.collision_pairs+=check(e,z);
 // Strong ordinary authored all-pose monotone layer fan: minimal uniform slope step in each pose.
 const ramp=Math.max(0,...e.map(q=>q.need/(q.j-q.i)));
 let u=Array.from({length:N},(_,i)=>i*ramp);
 let a=Array(N).fill(0);
 for(let j=0;j<N;j++)for(let q of e)if(q.j===j)a[j]=Math.max(a[j],a[q.i]+q.need);
 for(let [key,arr,prev] of [['ordinary_uniform',u,prevU],['candidate',a,prevA]]){
  let s=stats[key];s.max_correction_step_mm=Math.max(s.max_correction_step_mm||0,...arr.map((x,i)=>prev?Math.abs(x-prev[i])*L*1000:0));s.collision_pairs+=check(e,arr);
  s.max_tip_shift_mm=Math.max(s.max_tip_shift_mm,...arr.map(x=>x*L*1000));
  s.sum_tip_shift_mm+=arr.reduce((x,y)=>x+y,0)*L*1000;
 }
 if(!firstU){firstU=u;firstA=a;}prevU=u;prevA=a;
}
for(let [key,first,last] of [['ordinary_uniform',firstU,prevU],['candidate',firstA,prevA]])stats[key].max_correction_step_mm=Math.max(stats[key].max_correction_step_mm,...first.map((x,i)=>Math.abs(x-last[i])*L*1000));
for(let key of ['ordinary_uniform','candidate']){
 stats[key].mean_tip_shift_mm=stats[key].sum_tip_shift_mm/(T*N);
 delete stats[key].sum_tip_shift_mm;
}
stats.static_max_tip_shift_mm=globalRamp*(N-1)*L*1000;
stats.projected_px_per_mm_1080p_vfov60=Object.fromEntries([1,5,14].map(d=>[d,540/Math.tan(Math.PI/6)/d/1000]));
stats.scope='Exact endpoint clearance only for ordered parallel authored straight strips with shared chord coordinate and positive overlap start. No feather thickness volume, root/shaft twist, 3D collisions, anatomy, motion shading, or runtime claim.';
console.log(JSON.stringify(stats,null,2));
