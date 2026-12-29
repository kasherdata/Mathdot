// node fluorescence_depth_rank.js. Nonnegative, one-generation fluorescence in homogeneous slab.
const H=s=>s===0?1:-Math.expm1(-s)/s;
function fact(n){let x=1;for(let i=2;i<=n;i++)x*=i;return x}
const C=n=>fact(n)**4/((2*n+1)*fact(2*n)**3);
const rules={1:[[.5,1]],2:[[.5-Math.sqrt(1/12),.5],[.5+Math.sqrt(1/12),.5]],3:[[.5-Math.sqrt(3/5)/2,5/18],[.5,4/9],[.5+Math.sqrt(3/5)/2,5/18]],4:[[.5-.4305681557970263,.1739274225687269],[.5-.1699905217924281,.3260725774312731],[.5+.1699905217924281,.3260725774312731],[.5+.4305681557970263,.1739274225687269]]};
const EPS=.001;
function bound(n,S){return C(n)*S**(2*n)/H(S)}
let thresholds={};for(let n=1;n<=4;n++){let a=0,b=30;for(let i=0;i<60;i++){let m=(a+b)/2;if(bound(n,m)<=EPS)a=m;else b=m}thresholds[n]=a*.999999}
function prepare(g){
 let {li,lo,A,B,L,f,e,ci,co,Q}=g;
 if(!(Q>=0&&Q<=1&&li.length===A.length&&li.length===L.length&&li.length===f.length&&li.length===ci.length&&lo.length===B.length&&lo.length===e.length&&lo.length===co.length&&Math.max(...li)<Math.min(...lo)))return null;
 if(![...li,...lo,...A,...B,...L,...f,...e,...ci,...co].every(v=>Number.isFinite(v)&&v>=0)||f.some(x=>x>1)||e.reduce((a,b)=>a+b,0)>1+1e-12)return null;
 let X=li.map((v,i)=>L[i]*v*f[i]*A[i]*Math.exp(-ci[i])),Y=lo.map((v,j)=>Q*e[j]/v*Math.exp(-co[j]));
 return {X,Y,S:Math.max(...A)+Math.max(...B)};
}
function direct(g,p){return p.Y.map((v,j)=>v*p.X.reduce((s,x,i)=>s+x*H(g.A[i]+g.B[j]),0))}
function rank(g,p,n){let out=p.Y.map(()=>0);for(let [t,w] of rules[n]){let m=p.X.reduce((s,x,i)=>s+x*Math.exp(-t*g.A[i]),0);for(let j=0;j<out.length;j++)out[j]+=p.Y[j]*m*w*Math.exp(-t*g.B[j])}return out}
function choose(p){for(let n=1;n<=4;n++)if(p.S<=thresholds[n])return n;return 0}
const halfThreshold={};for(let n=1;n<=4;n++){let a=0,b=30;for(let i=0;i<60;i++){let m=(a+b)/2;if(bound(n,m)<=EPS/2)a=m;else b=m}halfThreshold[n]=a*.999999}
function hybridPlan(g,p){let maxRank=Math.floor(g.li.length*g.lo.length/(g.li.length+g.lo.length));let smin=Math.min(...g.A)+Math.min(...g.B),T=smin===0?1:Math.min(1,Math.log(1/((EPS/2)*(-Math.expm1(-smin))))/smin),trunc=T<1,th=trunc?halfThreshold:thresholds,best=null;for(let n=1;n<=4;n++){let panels=Math.max(1,Math.ceil(p.S*T/th[n])),count=n*panels;if(count<=maxRank&&(!best||count<best.count))best={n,panels,count,T,trunc,limit:(trunc?EPS/2:EPS)};}return best}
function hybridRank(g,p,plan){let out=p.Y.map(()=>0),h=plan.T/plan.panels;for(let k=0;k<plan.panels;k++)for(let [t,w] of rules[plan.n]){let u=h*(k+t),m=p.X.reduce((s,x,i)=>s+x*Math.exp(-u*g.A[i]),0);for(let j=0;j<out.length;j++)out[j]+=p.Y[j]*m*w*h*Math.exp(-u*g.B[j]);}return out}
function noReabsorption(g,p){let m=p.X.reduce((s,x,i)=>s+x*H(g.A[i]),0);return p.Y.map(y=>m*y)}
function directSimpson(g,p,N=128){return p.Y.map((y,j)=>{let v=0;for(let k=0;k<=N;k++){let t=k/N,s=p.X.reduce((a,x,i)=>a+x*Math.exp(-t*g.A[i]),0)*Math.exp(-t*g.B[j]);v+=(k===0||k===N?1:k%2?4:2)*s}return y*v/(3*N)})}
const sum=a=>a.reduce((a,b)=>a+b,0);
function err(a,b){return sum(a.map((x,i)=>Math.abs(x-b[i])))/Math.max(1e-100,sum(b))}
let seed=333219;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return(seed+.5)/4294967296}
const shape=(x,m,s)=>Math.exp(-(((x-m)/s)**2));
const li=Array.from({length:16},(_,i)=>320+5*i),lo=Array.from({length:32},(_,i)=>420+8*i);
function generate(scale,angular=true){
 let muI=angular?.08+.92*rand():1,muO=angular?.08+.92*rand():1,m1=320+75*rand(),m2=420+120*rand(),m3=320+75*rand(),m4=420+240*rand(),s1=7+35*rand(),s2=8+65*rand();
 let A=li.map(x=>scale*(.05+shape(x,m1,s1))/muI),B=lo.map(x=>scale*(.05+1.4*shape(x,m4,10+40*rand()))/muO);
 let L=li.map(x=>.04+shape(x,m3,5+40*rand())),e=lo.map(x=>shape(x,m2,s2)),f=li.map(x=>.05+.85*shape(x,m1,s1));
 let den=sum(L);L=L.map(x=>x/den);den=sum(e);e=e.map(x=>x/den);
 let ci=li.map(x=>.1*scale*shape(x,m3,30)/muI),co=lo.map(x=>.1*scale*shape(x,m4,50)/muO);
 return {li,lo,A,B,L,f,e,ci,co,Q:.15+.8*rand(),muI,muO};
}
let S={cases:0,eligible:0,refused:0,orders:{1:0,2:0,3:0,4:0},thresholds,maxRel:0,maxChannelRel:0,maxBoundExcess:0,violations:0,passivityViolations:0,maxSimpsonDelta:0,simpsonCases:0,rank1AcceptedMax:0,noReabsorptionMax:0,meanDirectKernel:0,meanRankFactors:0,refusedCounter:null,refusedSignificant:null,hybrid:{eligible:0,refused:0,extra:0,truncated:0,worstRel:0,worstChannel:0,violations:0,passivityViolations:0,meanRankFactors:0,thickEligible:0,thickCases:0}};
function trial(g,idx){let p=prepare(g),ref=direct(g,p),n=choose(p),m=sum(ref);S.cases++;let h=hybridPlan(g,p);if(idx>=1600)S.hybrid.thickCases++;if(h){S.hybrid.eligible++;if(!n)S.hybrid.extra++;if(h.trunc)S.hybrid.truncated++;if(idx>=1600)S.hybrid.thickEligible++;let v=hybridRank(g,p,h),eh=err(v,ref),ch=Math.max(...v.map((x,j)=>Math.abs(x-ref[j])/Math.max(1e-100,ref[j])));S.hybrid.worstRel=Math.max(S.hybrid.worstRel,eh);S.hybrid.worstChannel=Math.max(S.hybrid.worstChannel,ch);if(eh>EPS+1e-12||ch>EPS+1e-12)S.hybrid.violations++;if(sum(v)>sum(g.L)+1e-12)S.hybrid.passivityViolations++;S.hybrid.meanRankFactors+=h.count*(g.li.length+g.lo.length);}else S.hybrid.refused++;if(m>sum(g.L)+1e-12)S.passivityViolations++;
 if(idx%40===0&&p.S<25){let sim=directSimpson(g,p,1024);S.simpsonCases++;S.maxSimpsonDelta=Math.max(S.maxSimpsonDelta,err(sim,ref))}
 if(!n){S.refused++;let out=rank(g,p,4),e=err(out,ref);if(!S.refusedCounter||e>S.refusedCounter.err)S.refusedCounter={S:p.S,reference:m,unguarded:sum(out),err:e};if(m>.01&&(!S.refusedSignificant||e>S.refusedSignificant.err))S.refusedSignificant={S:p.S,reference:m,unguarded:sum(out),err:e};return}
 S.eligible++;S.orders[n]++;let out=rank(g,p,n),e=err(out,ref),b=bound(n,p.S);S.maxRel=Math.max(S.maxRel,e);S.maxChannelRel=Math.max(S.maxChannelRel,...out.map((x,j)=>Math.abs(x-ref[j])/Math.max(1e-100,ref[j])));S.maxBoundExcess=Math.max(S.maxBoundExcess,e-b);if(e>EPS+1e-12||e>b+1e-12)S.violations++;
 if(sum(out)>sum(g.L)+1e-12)S.passivityViolations++;
 S.rank1AcceptedMax=Math.max(S.rank1AcceptedMax,err(rank(g,p,1),ref));S.noReabsorptionMax=Math.max(S.noReabsorptionMax,err(noReabsorption(g,p),ref));S.meanDirectKernel+=g.li.length*g.lo.length;S.meanRankFactors+=n*(g.li.length+g.lo.length)
}
for(let i=0;i<1600;i++){let scale=10**(-3+4.4*rand());trial(generate(scale),i)}
for(let i=0;i<120;i++){let g=generate(1,false),sc=5+95*rand();g.A=g.A.map(()=>sc*(.9+.2*rand()));g.B=g.B.map(()=>sc*(.9+.2*rand()));trial(g,1600+i)}
S.hybrid.meanRankFactors/=S.hybrid.eligible;S.meanDirectKernel/=S.eligible;S.meanRankFactors/=S.eligible;
// Same visible RGB illuminant (not part of UV excitation spectrum), zero vs unit UV source.
let g=generate(.25,false),p=prepare(g),bright=sum(direct(g,p));let dark={...g,L:g.L.map(()=>0)},darkOut=sum(direct(dark,prepare(dark)));S.metamerControl={sameVisibleRGB:[.7,.7,.7],UV1:1,UV0:0,unitUVEscape:bright,zeroUVEscape:darkOut};
S.badStokesRefused=prepare({...g,lo:g.lo.map((x,i)=>i===0?350:x)})===null;
console.log(JSON.stringify(S,null,2));