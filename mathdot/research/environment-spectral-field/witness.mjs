// Pure synthetic numerical witness; no files, engine, or external dependencies.
function experiment(){
 let seed=0x93428e21;const r=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
 const L=256, eps=.05, tau=2*Math.PI, n=32, qPer=100;
 let result={domain_m:L,tolerance_C:eps,seed:"0x93428e21",cases:{}};
 for(const family of ["smooth","dense","slow-diffusion","invalid-flow"]){
 let s={fields:120,queries:0,selected:0,refused:0,full_modes:0,used_modes:0,max_error:0,max_bound_violation:0,fixed4_fail:0,range_fail:0,precompute_terms:0};
 for(let i=0;i<s.fields;i++){
 const D=family==="slow-diffusion"?.005:.3+2*r(),t=10+100*r(),wx=6*r()-3,wy=6*r()-3;
 let a=[];
 for(let k=0;k<n;k++){
 let nx=1+Math.floor(12*r()),ny=1+Math.floor(12*r()),phi=tau*r();
 let amp=(family==="smooth"?2/(k+1)**1.6:.18)*(r()+.5);
 let decay=Math.exp(-D*(tau/L)**2*(nx*nx+ny*ny)*t);
 a.push({nx,ny,phi,b:amp*decay});
 }
 // Sort once per field time, independent of query count.
 let ordered=a.slice().sort((u,v)=>v.b-u.b);
 let tail=Array(n+1).fill(0);
 for(let k=n-1;k>=0;k--)tail[k]=tail[k+1]+ordered[k].b;
 let count=0;while(count<n&&tail[count]>eps-1e-10)count++;
 const allowed=family!=="invalid-flow"&&count<=n/2;
 s.precompute_terms+=n;s[allowed?"selected":"refused"]++;
 const evalField=(m,x,y)=>m.reduce((z,o)=>z+o.b*Math.cos(tau/L*(o.nx*(x-wx*t)+o.ny*(y-wy*t))+o.phi),20);
 for(let j=0;j<qPer;j++){
 const x=L*r(),y=L*r(),ref=evalField(a,x,y),v=evalField(allowed?ordered.slice(0,count):a,x,y),err=Math.abs(v-ref);
 s.queries++;s.full_modes+=n;s.used_modes+=allowed?count:n;s.max_error=Math.max(err,s.max_error);
 s.max_bound_violation=Math.max(s.max_bound_violation,err-(allowed?tail[count]:0));
 if(Math.abs(evalField(ordered.slice(0,4),x,y)-ref)>eps)s.fixed4_fail++;
 if(v<20-tail[0]-1e-10||v>20+tail[0]+1e-10)s.range_fail++;
 }
 }
 result.cases[family]=s;
 }
 return result;
}

console.log(JSON.stringify(experiment(),null,2));
