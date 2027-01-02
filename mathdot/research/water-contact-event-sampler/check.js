// Deterministic water contact timing on analytic synthetic foot paths and waves.
// Run node check.js > result.json. No actual water renderer, physics, or splash model.
const T=4, cases=[];
for(let i=0;i<96;i++){
 const phase=(i*0.61803398875%1)*2*Math.PI;
 const v=1.5+(i%5)*.5,lambda=.35+(i%7)*.3,k=2*Math.PI/lambda;
 const omega=Math.sqrt(9.81*k), w=k*v-omega;
 const A=.025+.015*(i%5);
 if(i<64)cases.push({name:"walking",A,w,phase,trend:-.08-(i%4)*.04,B:.065+.025*(i%3),freq:2*Math.PI*(1.5+(i%5)*.35),bp:phase*.3,bias:.18+(i%3)*.04});
 else cases.push({name:"near_surface",A,w,phase,trend:0,B:0,freq:0,bp:0,bias:A*(.8+(i%8)*.035)});
}
const evalF=(p,t,flat=false)=>p.bias+p.trend*t+p.B*Math.sin(p.freq*t+p.bp)-(flat?0:p.A*Math.sin(p.w*t+p.phase));
const slope=(p,t)=>p.trend+p.B*p.freq*Math.cos(p.freq*t+p.bp)-p.A*p.w*Math.cos(p.w*t+p.phase);
function direct(p,hz,flat=false){
 const ev=[];let t=0,a=evalF(p,0,flat),calls=1;
 for(let j=1;j<=T*hz;j++){
  let u=j/hz,b=evalF(p,u,flat);calls++;
  if(a>0&&b<=0)ev.push(t+(u-t)*a/(a-b));
  t=u;a=b;
 }
 return {ev,calls,uncertain:0};
}
function refined(p,hz){
 const ev=[],L=Math.abs(p.trend)+Math.abs(p.B*p.freq)+Math.abs(p.A*p.w);
 let calls=1,uncertain=0;const f=t=>{calls++;return evalF(p,t)};
 function rec(a,b,fa,fb,depth){
  // Every t in interval lies within half the interval width of one endpoint.
  // Same-sign endpoints with sufficient distance certify no zero.
  if(fa>0&&fb>0&&Math.min(fa,fb)>L*(b-a)/2)return;
  if(fa<0&&fb<0&&Math.min(-fa,-fb)>L*(b-a)/2)return;
  if(depth===0){
   if(fa>0&&fb<=0)ev.push(a+(b-a)*fa/(fa-fb));
   else if((fa>0&&fb>0)||(fa<0&&fb<0))uncertain++;
   return;
  }
  let m=(a+b)/2, fm=f(m);rec(a,m,fa,fm,depth-1);rec(m,b,fm,fb,depth-1);
 }
 let a=0,fa=evalF(p,0);
 for(let j=1;j<=T*hz;j++){const b=j/hz,fb=f(b);rec(a,b,fa,fb,7);a=b;fa=fb;}
 return {ev,calls,uncertain};
}
function compare(ref,ev){
 let j=0,miss=0,extra=0,max=0,sum=0,matched=0;
 for(let r of ref){
   while(j<ev.length&&ev[j]<r-.025){extra++;j++;}
   if(j===ev.length||ev[j]>r+.025){miss++;continue;}
   const e=Math.abs(ev[j++]-r);matched++;sum+=e*e;max=Math.max(max,e);
 }
 extra+=ev.length-j;return {miss,extra,max,sum,matched};
}
const rows={};
for(let p of cases){
 let oracle=direct(p,8192);
 for(let hz of [30,60,120])for(let method of ["ordinary_flat_endpoints","ordinary_actual_wave_endpoints","bounded_subdivision"]){
   let out=method==="bounded_subdivision"?refined(p,hz):direct(p,hz,method==="ordinary_flat_endpoints");
   const v=compare(oracle.ev,out.ev),key=p.name+"/"+hz+"/"+method;
   let r=rows[key]??={cases:0,ref_events:0,found:0,miss:0,extra:0,matched:0,rms_time_sum:0,max_matched_ms:0,calls:0,unresolved_intervals:0};
   r.cases++;r.ref_events+=oracle.ev.length;r.found+=out.ev.length;r.miss+=v.miss;r.extra+=v.extra;r.matched+=v.matched;r.rms_time_sum+=v.sum;r.max_matched_ms=Math.max(r.max_matched_ms,v.max*1000);r.calls+=out.calls;r.unresolved_intervals+=out.uncertain;
 }
}
for(let r of Object.values(rows)){r.rms_matched_ms=Math.sqrt(r.rms_time_sum/Math.max(1,r.matched))*1000;delete r.rms_time_sum;r.mean_height_queries_per_case=r.calls/r.cases;}
const sizing=[];
for(let r of [.035,.08,.15,.25])for(let v of [.5,1,2,4]){
 // Illustrative incoming normal kinetic/volume scale only, not measured
 // water splash mass. Full sphere radius, arbitrary wetted cross section.
 const area=Math.PI*r*r;
 sizing.push({radius_m:r,incoming_relative_normal_speed_mps:v,
   illustrative_cross_section_m2:area,displaced_flux_proxy_l_per_s:1000*area*v,
   dynamic_pressure_proxy_Pa:.5*1000*v*v});
}
console.log(JSON.stringify({scope:"calculated synthetic analytic wave/foot crossing; dense sampled oracle not universal root proof; unresolved intervals counted; no motion/splash output", cases:cases.length,rows,sizing},null,2));
