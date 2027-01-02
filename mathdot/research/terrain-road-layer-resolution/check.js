// Original deterministic terrain road profile, calculated geometry only.
// Run: node check.js > result.json
// No engine, GPU, asset, or image claim.
const L=Math.sqrt(10), depth=.035, sigma=.035;
const center=z=>.25*Math.sin(2*Math.PI*z/L);
const ground=(x,z)=>.025*Math.sin(2*Math.PI*x/L)+.04*Math.cos(2*Math.PI*z/L);
const cross=(x,z)=>x-center(z);
const rut=(x,z)=>-depth*(Math.exp(-.5*((cross(x,z)-.28)/sigma)**2)+Math.exp(-.5*((cross(x,z)+.28)/sigma)**2));
const h=(x,z)=>ground(x,z)+rut(x,z);
const smooth=t=>{t=Math.max(0,Math.min(1,t));return t*t*(3-2*t)};
const grass=(x,z)=>smooth((Math.abs(cross(x,z))-.58)/.10);
function tri(fn,x,z,s,ox,oz){
 const i=Math.floor((x-ox)/s),j=Math.floor((z-oz)/s);
 const X=ox+i*s,Z=oz+j*s,u=(x-X)/s,v=(z-Z)/s;
 const a=fn(X,Z),b=fn(X+s,Z),c=fn(X,Z+s),d=fn(X+s,Z+s);
 return u+v<=1?a+u*(b-a)+v*(c-a):d+(1-u)*(c-d)+(1-v)*(b-d);
}
const M=160, phases=[0,.125,.25,.375,.5,.625,.75,.875];
const rows=[];
for(const s of [.25,.1,.05,.025,.0125]){
 let sum=0,max=0,miss=0,grassErr=0,leak=0,n=0,shoulder=0,depthLoss=0,maxDepthLoss=0,centerCount=0;
 for(let phase=0;phase<phases.length;phase++){
   const ox=phases[phase]*s,oz=phases[(phase*3)%phases.length]*s;
   for(let iz=0;iz<M;iz++){
     const z=(iz+.5)/M*L;
     for(let ix=0;ix<M;ix++){
       const x=(ix+.5)/M*L-L/2;
       const y=h(x,z),yhat=tri(h,x,z,s,ox,oz),err=Math.abs(y-yhat);
       sum+=err*err;max=Math.max(max,err);if(err>.005)miss++;n++;
       const ga=grass(x,z),gb=tri(grass,x,z,s,ox,oz);
       grassErr+=(ga-gb)**2;
       if(ga<1e-12){shoulder++;if(gb>.1)leak++;}
     }
     for(const sign of [-1,1]){
       const x=center(z)+sign*.28;
       // Compare macro-subtracted reconstructed rut with exact depth, no
       // per-pose tuning; coarse->fine ordinary support geometry.
       const exact=-rut(x,z),actual=tri(ground,x,z,s,ox,oz)-tri(h,x,z,s,ox,oz);
       const loss=Math.max(0,exact-actual);
       depthLoss+=loss;maxDepthLoss=Math.max(maxDepthLoss,loss);centerCount++;
     }
   }
 }
 rows.push({grid_spacing_m:s,samples:n,center_samples:centerCount,
 height_rms_mm:Math.sqrt(sum/n)*1000,height_max_mm:max*1000,
 fraction_height_error_over_5mm:miss/n,mean_rut_depth_loss_mm:depthLoss/centerCount*1000,
 worst_rut_depth_loss_mm:maxDepthLoss*1000,grass_mask_rms:Math.sqrt(grassErr/n),
 false_grass_fraction_in_road:leak/shoulder,
 whole_patch_triangle_count_illustrative:2*Math.ceil(L/s)**2});
}
const f=1080/(2*Math.tan(40*Math.PI/360));
const scale=[14,2].map(d=>({range_m:d,pixels_per_5cm_transverse:f*.05/d,pixels_per_35mm_height_transverse:f*.035/d,pixels_per_2cm_transverse:f*.02/d}));
console.log(JSON.stringify({scope:"calculated original curved two-rut profile and shared grass mask, no actual renderer/collision/texture quality",patch_m2:10,rows,projection:scale},null,2));
