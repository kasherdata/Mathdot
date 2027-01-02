// Original synthetic coefficient-space offline lip-contact guard; not a face model.
const T=240,R=24, threshold=.5; // mm absolute target tolerance
const clamp=x=>Math.min(1,Math.max(0,x)); 
let result={rigs:R,frames_per_rig:T,closed_frames:0,open_frames:0,simple_mix:{pass:0,max_gap:0,mean_jaw_change:0},authored_neutral_override:{pass:0,max_gap:0,mean_jaw_change:0},calibrated_close_only:{pass:0,refused:0,max_gap:0,mean_jaw_change:0},exact_contact_by_rig_spatial_correctives:'Not simulated: strongest ordinary custom corrective shapes/keyframes can independently close multiple lip points.'};
for(let r=0;r<R;r++){
 let opening=[10+1.8*Math.sin(r),12+1.6*Math.cos(r),10+2*Math.cos(r*.6)];
 let closing=[11+1.1*Math.cos(r*.4),12+1.4*Math.sin(r*.7),11+1.9*Math.sin(r*.2)];
 let base=[.12,.08,.12];
 for(let k=0;k<T;k++){
  let t=k/T*2*Math.PI;
  let isClosed=(k%20>=6&&k%20<=10);
  if(!isClosed){result.open_frames++;continue;}
  result.closed_frames++;
  let jaw=.12+.65*(.5+.5*Math.sin(t*2+r*.2));
  let close=clamp(.28+.44*(.5+.5*Math.cos(t*3)));
  // Ordinary additive capture + jaw/close speech coefficients, saturated independently.
  let additiveJaw=clamp(jaw+.08), additiveClose=clamp(close+1);
  function gaps(j,c){return opening.map((v,i)=>base[i]+v*j-closing[i]*c)}
  function evaluate(key,j,c){let s=result[key],max=Math.max(...gaps(j,c).map(Math.abs));s.max_gap=Math.max(s.max_gap,max);s.pass+=+(max<=threshold+1e-12);s.mean_jaw_change+=Math.abs(j-jaw)}
  evaluate('simple_mix',additiveJaw,additiveClose);
  // Strong ordinary authored neutral lip-pose override for this fixture; neutral proxy already within tolerance.
  evaluate('authored_neutral_override',0,0);
  // Conserve captured jaw. Calibrated scalar close must satisfy all three signed aperture slabs.
  let lo=0,hi=1;
  for(let i=0;i<3;i++){let b=base[i]+opening[i]*jaw;lo=Math.max(lo,(b-threshold)/closing[i]);hi=Math.min(hi,(b+threshold)/closing[i])}
  if(lo>hi){result.calibrated_close_only.refused++;continue;}
  evaluate('calibrated_close_only',jaw,Math.min(hi,Math.max(lo,close)));
 }
}
for(let key of ['simple_mix','authored_neutral_override','calibrated_close_only'])result[key].mean_jaw_change/=result.closed_frames-(result[key].refused||0);
result.scope='Synthetic affine signed gaps in mm at 3 authored lip contact points across 24 numerical rig variants, no images, inference, actual topology, tongue, occlusion, physical contact, real expression or visibility claim. Open frames unchanged; refused close-only rows remain explicit and go to artist review/ordinary authored pose.';
console.log(JSON.stringify(result,null,2));
