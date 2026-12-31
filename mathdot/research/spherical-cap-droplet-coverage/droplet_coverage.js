// node droplet_coverage.js; sphere radius one, substrate z=0, contact angle cos c.
const clip=(x,a,b)=>Math.min(b,Math.max(a,x));
const seg=x=>Math.acos(clip(x,-1,1))-x*Math.sqrt(Math.max(0,1-x*x));
function analytic(c,mu){
 if(!(c>=-1&&c<1&&mu>=0&&mu<=1))return null;
 let s=Math.sqrt(Math.max(0,1-mu*mu)),r2=(1-c)*(1+c);
 if(mu===0)return {A:seg(c),kind:'side'};
 if(c>=s)return {A:Math.PI*r2*mu,kind:'flat'};
 if(c<=-s)return {A:Math.PI,kind:'disk'};
 let x=clip(c/s,-1,1),t=clip(c*mu/(s*Math.sqrt(r2)),-1,1);
 return {A:seg(x)+mu*r2*seg(-t),kind:'partial'};
}
function reference(c,mu){
 let s=Math.sqrt(1-mu*mu);
 function f(z){let a=mu*z,b=s*Math.sqrt(Math.max(0,1-z*z));if(a>=b)return 2*Math.PI*a;if(a<=-b)return 0;let p=Math.acos(-a/b);return 2*(a*p+b*Math.sin(p))}
 function sim(a,b){let m=(a+b)/2;return (b-a)*(f(a)+4*f(m)+f(b))/6}
 function rec(a,b,old,eps,k){let m=(a+b)/2,l=sim(a,m),r=sim(m,b),d=l+r-old;return k<=0||Math.abs(d)<15*eps?l+r+d/15:rec(a,m,l,eps/2,k-1)+rec(m,b,r,eps/2,k-1)}
 let breaks=[c,...[-s,s].filter(z=>z>c&&z<1),1].sort((a,b)=>a-b);let v=0;
 for(let i=0;i<breaks.length-1;i++){let a=breaks[i],b=breaks[i+1];if(b>a)v+=rec(a,b,sim(a,b),1e-12,24)}
 return v;
}
// One sphere cap per periodic square cell, spacing p; explicit authored shape+separation.
function guarded(c,mu,p){
 let a=analytic(c,mu);if(!a||!(mu>=.05&&p>0&&Number.isFinite(p)))return null;
 // Geometrically disjoint cap footprints and disjoint projections (strict inequality avoids uncertain tangency).
 let d=c>=0?Math.sqrt((1-c)*(1+c)):1;
 if(!(p>2*d+1e-9))return null;
 if(a.kind!=='flat'&&!(mu*p>2*d+1e-9))return null;
 return {coverage:a.A/(mu*p*p),kind:a.kind};
}
// independent ray intersection against periodic array of truncated spheres.
// Substrate-space sample rays start at z=0, v.z>0, so intersection t>=0 automatically lies above plane.
function union(c,mu,p,phi,n){
 const s=Math.sqrt(1-mu*mu),vx=s*Math.cos(phi),vy=s*Math.sin(phi);
 const k=Math.ceil(((1-c)*s/mu+1)/p)+1;let total=0,multiple=0;
 for(let i=0;i<n;i++)for(let j=0;j<n;j++){
 let x=(i+.5)/n*p-p/2,y=(j+.5)/n*p-p/2,hits=0;
 for(let a=-k;a<=k;a++)for(let b=-k;b<=k;b++){
 let dx=x-a*p,dy=y-b*p,dz=c;
 let B=dx*vx+dy*vy+dz*mu,C=dx*dx+dy*dy+dz*dz-1,dis=B*B-C;
 if(dis>=0&&-B+Math.sqrt(dis)>=0)hits++;
 }
 if(hits)total++;if(hits>1)multiple++;
 }
 return {coverage:total/(n*n),multiple:multiple/(n*n),k};
}
let seed=42215;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
let stats={areaCases:0,kinds:{flat:0,partial:0,disk:0,side:0},maxAreaAbs:0,maxAreaRel:0,flatBaselineWorstRel:0,failures:0,guardAccepted:0,guardRejected:0,unionChecks:0,unionGridDelta:0,acceptedMaxCoverageDelta:0,acceptedMaxOverlap:0,acceptedFlatBaselineMaxDelta:0,unguardedWorst:null,unguardedBelowOneWorst:null};
function trial(c,mu){let a=analytic(c,mu),r=reference(c,mu),err=Math.abs(a.A-r);stats.areaCases++;stats.kinds[a.kind]++;stats.maxAreaAbs=Math.max(stats.maxAreaAbs,err);stats.maxAreaRel=Math.max(stats.maxAreaRel,err/Math.max(1e-12,r));stats.flatBaselineWorstRel=Math.max(stats.flatBaselineWorstRel,Math.abs(Math.PI*(1-c*c)*mu-r)/Math.max(1e-12,r));if(err>1e-8)stats.failures++;}
for(let i=0;i<2048;i++)trial(2*rand()-1,rand());for(let c of [-.999999,-.95,-.5,0,.5,.95,.999999])for(let mu of [0,1e-4,.05,.25,.5,Math.sqrt(1-c*c),.99,1])trial(c,mu);
let cases=[];
for(let i=0;i<48;i++){let c=2*rand()-1,mu=.15+.8*rand(),p=2.05+12*rand(),phi=rand()*Math.PI/2;cases.push([c,mu,p,phi]);}
for(let c of [-.5,0,.42,.8])for(let mu of [.25,.5,.8])for(let p of [2.05,3])cases.push([c,mu,p,.2]);
for(let [c,mu,p,phi] of cases){let g=guarded(c,mu,p),a=analytic(c,mu).A/(mu*p*p),r=union(c,mu,p,phi,100),r2=union(c,mu,p,phi,200);stats.unionChecks++;stats.unionGridDelta=Math.max(stats.unionGridDelta,Math.abs(r.coverage-r2.coverage));
 if(g){stats.guardAccepted++;stats.acceptedMaxCoverageDelta=Math.max(stats.acceptedMaxCoverageDelta,Math.abs(g.coverage-r2.coverage));stats.acceptedMaxOverlap=Math.max(stats.acceptedMaxOverlap,r2.multiple);stats.acceptedFlatBaselineMaxDelta=Math.max(stats.acceptedFlatBaselineMaxDelta,Math.abs(Math.PI*(1-c*c)/(p*p)-r2.coverage));}
 else{stats.guardRejected++;let err=Math.abs(Math.min(1,a)-r2.coverage);if(!stats.unguardedWorst||err>stats.unguardedWorst.err)stats.unguardedWorst={c,mu,p,phi,clampedSum:Math.min(1,a),rayUnion:r2.coverage,multiple:r2.multiple,err};if(a<1&&(!stats.unguardedBelowOneWorst||err>stats.unguardedBelowOneWorst.err))stats.unguardedBelowOneWorst={c,mu,p,phi,sum:a,rayUnion:r2.coverage,multiple:r2.multiple,err};}
}
console.log(JSON.stringify(stats,null,2));