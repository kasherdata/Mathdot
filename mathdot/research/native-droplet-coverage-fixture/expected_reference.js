// node expected_reference.js. Independent CPU projected union from direct ray-sphere tests.
const cases=[["flat_wide",0.8,0.93,2.1,0.2],["flat_foreshortened_safe",0.98,0.3,0.82,0.4],["partial_clear",0.4,0.55,5,0.3],["full_disc",-0.95,0.5,5.5,0.1],["partial_grazing_sparse",0,0.25,9,0.2],["overlap_below_saturation",0,0.25,3,0.2],["overlap_clamped",-0.5,0.25,3,0.2],["overlap_close_centers",0,0.65,1.8,0.6],["partial_small_cap",0.75,0.4,4.5,0.7],["threshold_flat",0.6,0.8,4,0.15],["near_separation_guard",0,0.5,4,0.3],["high_contact_partial",-0.6,0.8,3.2,0.5]];
const clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
function seg(q){return Math.acos(clamp(q,-1,1))-q*Math.sqrt(Math.max(0,1-q*q))}
function analytic(c,mu){let s=Math.sqrt(1-mu*mu),r2=1-c*c;if(c>=s)return Math.PI*r2*mu;if(c<=-s)return Math.PI;let q=c/s,t=c*mu/(s*Math.sqrt(r2));return seg(q)+mu*r2*seg(clamp(-t,-1,1))}
function gate(c,mu,p){let s=Math.sqrt(1-mu*mu),d=c>=0?Math.sqrt(1-c*c):1,margin=1e-4*Math.max(1,d,p);if(!(p>2*d+margin))return false;if(c>s+1e-5)return true;return mu*p>2*d+margin}
function ray(c,mu,p,phi,n){let vt=Math.sqrt(1-mu*mu),vx=vt*Math.cos(phi),vy=vt*Math.sin(phi),k=Math.ceil((1+(1-c)*vt/mu)/p)+2;let hits=0,overlap=0;
 for(let i=0;i<n;i++)for(let j=0;j<n;j++){
   let x=(i+.5)*p/n-p/2,y=(j+.5)*p/n-p/2,h=0;
   for(let a=-k;a<=k;a++)for(let b=-k;b<=k;b++){let dx=x-a*p,dy=y-b*p,B=dx*vx+dy*vy+c*mu,C=dx*dx+dy*dy+c*c-1,disc=B*B-C;if(disc>=0&&-B+Math.sqrt(disc)>=0)h++}
   if(h>0)hits++;if(h>1)overlap++;
 }return {hits,overlap,coverage:hits/(n*n)}
}
let out=cases.map(([id,c,mu,p,phi])=>{let accepted=gate(c,mu,p),analyticCoverage=analytic(c,mu)/(mu*p*p);return {id,c,mu,p,phi,accepted,analyticCoverage,grid128:ray(c,mu,p,phi,128),grid512:ray(c,mu,p,phi,512)}});
console.log(JSON.stringify({size:128,cases:out},null,2));