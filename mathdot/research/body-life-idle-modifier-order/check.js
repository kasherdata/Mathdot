// Calculated neutral planar two-link pose proxy; never runs a game.
const N=10,F=60*60,dt=1/60,upper=.44,lower=.43,hipHalfWidth=.16;
const clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
let z=0x8acb09d3;function rng(){z=(Math.imul(z,1664525)+1013904223)>>>0;return z/4294967296}
// hips x on a horizontal pelvis; planted foot x below outward at +/-0.15.
let phases=Array.from({length:N},()=>rng()*2*Math.PI), rates=Array.from({length:N},()=>.18+.09*rng());
let out={actors:N,frames:F,feet:2*N*F,ordinary_post_plant:{max_drift_mm:0,rms_drift_mm:0},ordinary_pre_plant:{eligible:0,refused:0,max_reconstruction_error_mm:0},strict_extension_control:{eligible:0,refused:0},coherence:{identical:0,independent_phase_same_rate:0,stratified_same_rate:0,phase_rate_varied:0},breathing:{naive_absolute_rate_change:0,integrated_rate_change:0},scope:'Pure numerical 2D feet/hip geometry and phase scheduling, no mesh/animation/equilibrium/physiology/rendering.'};
for(let k=0;k<F;k++){
 let t=k*dt;
 for(let [label,mode] of [['identical',0],['independent_phase_same_rate',1],['phase_rate_varied',2],['stratified_same_rate',3]]){let x=0,y=0;for(let i=0;i<N;i++){let p=(mode===3?2*Math.PI*i/N:mode?phases[i]:0)+2*Math.PI*(mode===2?rates[i]:.22)*t;x+=Math.cos(p);y+=Math.sin(p)}out.coherence[label]+=Math.hypot(x,y)/N/F}
 for(let i=0;i<N;i++){
  let p=phases[i]+2*Math.PI*rates[i]*t,sway=.035*Math.sin(p),rise=.008*Math.sin(2*p);
  // Applying visual pelvis translation after a planted pose retains unchanged bone rotations,
  // therefore translates both foot targets by exactly the added vector.
  let drift=Math.hypot(sway,rise)*1000;out.ordinary_post_plant.max_drift_mm=Math.max(out.ordinary_post_plant.max_drift_mm,drift);out.ordinary_post_plant.rms_drift_mm+=2*drift*drift;
  for(let sign of [-1,1]){
   for(let [name,height] of [['ordinary_pre_plant',.81],['strict_extension_control',.866]]){
    let hipx=sign*hipHalfWidth+sway,hipy=height+rise,fx=sign*.15,fy=0;
    let dx=fx-hipx,dy=fy-hipy,d=Math.hypot(dx,dy),a=out[name];
    // Standard two-link reach, preserve 2mm margin from singular straight/kinked extremes.
    if(d>upper+lower-.002||d<Math.abs(upper-lower)+.002){a.refused++;continue}
    a.eligible++;
    if(name==='ordinary_pre_plant'){
     let q=(upper*upper-lower*lower+d*d)/(2*d),h=Math.sqrt(Math.max(0,upper*upper-q*q));
     let ux=dx/d,uy=dy/d,kx=hipx+q*ux-h*uy,ky=hipy+q*uy+h*ux;
     let vx=fx-kx,vy=fy-ky,m=Math.hypot(vx,vy),rx=kx+lower*vx/m,ry=ky+lower*vy/m;
     a.max_reconstruction_error_mm=Math.max(a.max_reconstruction_error_mm,Math.hypot(rx-fx,ry-fy)*1000);
    }
   }
  }
 }
}
out.ordinary_post_plant.rms_drift_mm=Math.sqrt(out.ordinary_post_plant.rms_drift_mm/out.feet);
// At combat rate change, ordinary accumulated phase or authored time-scale continuously changes pitch
// rather than evaluating changed rate times entire elapsed session. Off-cycle 12.37s witness.
let t0=12.37,dt60=1/60,f0=.22,f1=.62;let before=Math.sin(2*Math.PI*f0*t0);
out.breathing.naive_absolute_rate_change=Math.abs(Math.sin(2*Math.PI*f1*(t0+dt60))-before);
out.breathing.integrated_rate_change=Math.abs(Math.sin(2*Math.PI*(f0*t0+f1*dt60))-before);
out.breathing.analytic_integrated_step_bound=2*Math.sin(Math.PI*f1*dt60);
let maxNaive=0,maxIntegrated=0;
for(let k=0;k<4096;k++){let t=60*k/4096,b=Math.sin(2*Math.PI*f0*t);maxNaive=Math.max(maxNaive,Math.abs(Math.sin(2*Math.PI*f1*(t+dt60))-b));maxIntegrated=Math.max(maxIntegrated,Math.abs(Math.sin(2*Math.PI*(f0*t+f1*dt60))-b));}
out.breathing.sweep4096_max_naive=maxNaive;out.breathing.sweep4096_max_integrated=maxIntegrated;
console.log(JSON.stringify(out,null,2));
