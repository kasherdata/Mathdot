function test() {
let state=0x4abc23d1; function rand(){state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296}
const frac=x=>x-Math.floor(x);
const stripe=(x,d)=>frac(x)<d?1:0;
function F(x,d){let k=Math.floor(x),r=x-k;return k*d+Math.min(r,d)}
function H2(x,d){let r=frac(x),m=d*(1-d)/2;return (r<=d?.5*(1-d)*r*r:d*r-.5*d*d-.5*d*r*r)-m*r}
function line(c,a,d){if(a===0)return stripe(c,d);return (F(c+a/2,d)-F(c-a/2,d))/a}
function avg(c,a,b,d){if(d<=0)return 0;if(d>=1)return 1;if(b===0)return line(c,a,d);if(a===0)return line(c,b,d);return d+(H2(c+(a+b)/2,d)-H2(c+(a-b)/2,d)-H2(c+(-a+b)/2,d)+H2(c-(a+b)/2,d))/(a*b)}
function clip(poly,a,b,C,up){let out=[];for(let i=0;i<poly.length;i++){let P=poly[i],Q=poly[(i+1)%poly.length], p=(a*P[0]+b*P[1]-C)*(up?1:-1),q=(a*Q[0]+b*Q[1]-C)*(up?1:-1);if(p>=0)out.push(P);if((p>=0)!=(q>=0)){let t=p/(p-q);out.push([P[0]+t*(Q[0]-P[0]),P[1]+t*(Q[1]-P[1])])}}return out}
function polygon(c,a,b,d){let lo=c-(Math.abs(a)+Math.abs(b))/2,hi=c+(Math.abs(a)+Math.abs(b))/2,r=0;if(a===0&&b===0)return stripe(c,d);for(let k=Math.floor(lo)-1;k<=Math.floor(hi);k++){let p=clip([[-.5,-.5],[.5,-.5],[.5,.5],[-.5,.5]],a,b,k-c,true);p=clip(p,a,b,k+d-c,false);for(let j=0;j<p.length;j++){let P=p[j],Q=p[(j+1)%p.length];r+=(P[0]*Q[1]-P[1]*Q[0])/2}}return r}
function numeric(c,a,b,q,d,N){let r=0;for(let i=0;i<N;i++){let x=(i+.5)/N-.5;r+=line(c+a*x+q*x*x,b,d)}return r/N}
function grid(c,a,b,q,d,n){let r=0;for(let i=0;i<n;i++)for(let j=0;j<n;j++){let x=(i+.5)/n-.5,y=(j+.5)/n-.5;r+=stripe(c+a*x+b*y+q*x*x,d)}return r/n/n}
function guard(c,a,b,q,d,tol=.01){if(![c,a,b,q,d].every(Number.isFinite)||Math.max(Math.abs(a),Math.abs(b))>64||d<=0||d>=1||Math.abs(c)>64)return null;
// Fold phase integer only. Drop nearly constant slope into conservative residual.
let r=Math.abs(q)/4;if(Math.abs(a)<.001){r+=Math.abs(a)/2;a=0}if(Math.abs(b)<.001){r+=Math.abs(b)/2;b=0}if(r===0){let x=avg(c,a,b,d);return [x,x,1]}
if(r>=.5)return null;
// For lower duty center, shift by -r; for upper, +r. If dilated bands overlap, coverage=1.
let lo=d-2*r<=0?0:avg(c-r,a,b,d-2*r),hi=d+2*r>=1?1:avg(c+r,a,b,d+2*r);
if(hi-lo>2*tol||hi<lo-1e-8)return null;return [Math.max(0,lo),Math.min(1,hi),2]}
const groups={}, update=(g,err4,err8,errC,sel,work,interval)=>{let x=groups[g]??={n:0,selected:0,mae4:0,mae8:0,maeHybrid:0,max8:0,maxHybrid:0,wins:0,regressions:0,workProxy:0,boundViolations:0};x.n++;x.selected+=sel;x.mae4+=err4;x.mae8+=err8;x.maeHybrid+=errC;x.max8=Math.max(x.max8,err8);x.maxHybrid=Math.max(x.maxHybrid,errC);x.wins+=errC<err8-1e-9;x.regressions+=errC>err8+1e-9;x.workProxy+=work;x.boundViolations+=interval};
let worstAffine=0, maxReferenceDrift=0, exactCases=0;
for(let g of ["affine","near_axis","curvature_small","curvature_large","narrow","high_frequency"])for(let i=0;i<220;i++){
let a=(rand()*2-1)*8,b=(rand()*2-1)*8,c=rand()*2-1,d=.1+.8*rand(),q=0;
if(g==="near_axis")b=(rand()*2-1)*.0006;
if(g==="curvature_small")q=(rand()*2-1)*.08;
if(g==="curvature_large")q=(rand()*2-1)*1.5;
if(g==="narrow")d=.005+.03*rand();
if(g==="high_frequency"){a*=7;b*=7}
let ref=q===0?polygon(c,a,b,d):numeric(c,a,b,q,d,4096);
if(q===0){let v=avg(c,a,b,d);worstAffine=Math.max(worstAffine,Math.abs(v-ref));exactCases++}else{let r=numeric(c,a,b,q,d,2048);maxReferenceDrift=Math.max(maxReferenceDrift,Math.abs(ref-r))}
let b4=grid(c,a,b,q,d,4),b8=grid(c,a,b,q,d,8),v=guard(c,a,b,q,d),h=v?(v[0]+v[1])/2:b8;
let err=Math.abs(h-ref),bad=v&&(ref<v[0]-1e-5||ref>v[1]+1e-5);
update(g,Math.abs(b4-ref),Math.abs(b8-ref),err,!!v,v?4*v[2]:64,!!bad);
}
for(let x of Object.values(groups)){x.mae4/=x.n;x.mae8/=x.n;x.maeHybrid/=x.n}
let adversarial=[];for(let i=0;i<30000&&adversarial.length<5;i++){let c=rand(),a=(rand()*2-1)*3,b=(rand()*2-1)*3,q=(rand()*2-1)*.08,d=.1+.8*rand(),v=guard(c,a,b,q,d);if(!v)continue;let ref=numeric(c,a,b,q,d,4096),base=grid(c,a,b,q,d,8),hybrid=(v[0]+v[1])/2;if(Math.abs(hybrid-ref)>Math.abs(base-ref)+1e-5)adversarial.push({c,a,b,q,d,base,hybrid,reference:ref,interval:v.slice(0,2)})}
const boundaryRefusals=[guard(.49999,.00001,.00001,.08,.5),guard(0,0,0,2,.5)];
return {seed:"0x4abc23d1",adversarial,boundaryRefusals,exactCases,worstAffine,maxReferenceDrift,groups,invalid:[guard(0,65,1,0,.5),guard(NaN,1,1,0,.5),guard(0,1,1,0,0)]};
}
const actual=test(); console.log(JSON.stringify(actual,null,2));
