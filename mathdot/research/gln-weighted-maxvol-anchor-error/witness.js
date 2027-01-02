// Calculated synthetic calibration-only witness, no engine/API/network.
const seed0=0x0762b395;let state=seed0>>>0;
const rnd=()=>{state^=state<<13;state^=state>>>17;state^=state<<5;return (state>>>0)/4294967296;};
const signed=()=>2*rnd()-1;
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const mul=(a,x)=>a.map(y=>y*x), sub=(a,b)=>a.map((x,i)=>x-b[i]);
const det=(a,b,c)=>dot(a,cross(b,c));
const comb=[];for(let i=0;i<12;i++)for(let j=i+1;j<12;j++)for(let k=j+1;k<12;k++)comb.push([i,j,k]);
function amp(p,w,idx){const [a,b,c]=idx.map(i=>p[i]);const D=det(a,b,c);if(!Number.isFinite(D)||Math.abs(D)<1e-12)return {amp:Infinity};const rows=[cross(b,c),cross(c,a),cross(a,b)].map(r=>mul(r,1/D));let best=-1,target=0,coefBest=null,maxEntry=0;
 for(let t=0;t<p.length;t++){const coef=rows.map(r=>dot(r,p[t]));const z=w[t]*coef.reduce((s,v,j)=>s+Math.abs(v)/w[idx[j]],0);maxEntry=Math.max(maxEntry,...coef.map((v,j)=>Math.abs(v)*w[t]/w[idx[j]]));if(z>best){best=z;target=t;coefBest=coef;}}
 const witness=w[target]*coefBest.reduce((s,v,j)=>s+v*Math.sign(v)/w[idx[j]],0);
 if(Math.abs(witness-best)>1e-9)throw Error("signed extremizer");
 return {amp:best,maxEntry,target,idx};}
function qr(p,w){const rows=p.map((a,i)=>mul(a,w[i]));const idx=[],orth=[];for(let k=0;k<3;k++){let im=-1,rr=null,sz=-1;for(let i=0;i<rows.length;i++){if(idx.includes(i))continue;let r=rows[i].slice();for(const u of orth)r=sub(r,mul(u,dot(r,u)));const n=dot(r,r);if(n>sz){sz=n;im=i;rr=r;}}if(sz<=1e-24)throw Error("rank");idx.push(im);orth.push(mul(rr,1/Math.sqrt(sz)));}return idx;}
function choose(p,w){let ud=-1,wd=-1,ui=null,wi=null,mi=null,ma=Infinity;for(const ids of comb){const D=Math.abs(det(...ids.map(i=>p[i])));if(D<1e-12)continue;const W=D*ids.reduce((s,i)=>s*w[i],1);if(D>ud){ud=D;ui=ids;}if(W>wd){wd=W;wi=ids;}const A=amp(p,w,ids).amp;if(A<ma){ma=A;mi=ids;}}
 return {unweighted:amp(p,w,ui),weighted:amp(p,w,wi),weightedQR:amp(p,w,qr(p,w)),minimax:amp(p,w,mi)};}
let results=[],names=["unweighted","weighted","weightedQR","minimax"],summary={},violations=0,totChecks=0,maxCoeff=0;
for(let regime=0;regime<3;regime++){let r=[];for(let run=0;run<80;run++){const p=[],w=[];for(let i=0;i<12;i++){let a=[signed(),signed(),signed()];if(regime===1)a[2]*=.001;if(regime===2&&i<8){a[0]=.7+.3*rnd();a[1]*=.08;a[2]*=.08;}p.push(a);w.push(Math.pow(16,rnd())*(regime===2&&i<8?2:.5));}const out=choose(p,w);for(const n of names)if(!Number.isFinite(out[n].amp))throw Error("rank refusal");if(out.weighted.maxEntry>1+1e-9||out.weighted.amp>3+1e-9)violations++;maxCoeff=Math.max(maxCoeff,out.weighted.maxEntry);if(out.minimax.amp>Math.min(out.weighted.amp,out.unweighted.amp,out.weightedQR.amp)+1e-9)throw Error("minimax ordering");totChecks+=12*3;r.push(out);results.push(out);}
 summary[["isotropic","near-planar(.001)","clustered-weighted"][regime]]=summarize(r);}
function summarize(rs){const o={cases:rs.length};for(const n of names){const vals=rs.map(r=>r[n].amp).sort((a,b)=>a-b);o[n]={mean:vals.reduce((a,b)=>a+b,0)/vals.length,p95:vals[Math.ceil(.95*vals.length)-1],worst:vals.at(-1),above3:vals.filter(v=>v>3+1e-9).length};}o.weighted_better_than_unweighted=rs.filter(r=>r.weighted.amp<r.unweighted.amp-1e-9).length;o.minimax_better_than_weighted=rs.filter(r=>r.minimax.amp<r.weighted.amp-1e-9).length;o.weightedQR_better_than_weighted=rs.filter(r=>r.weightedQR.amp<r.weighted.amp-1e-9).length;return o;}
console.log(JSON.stringify({scope:"calculated rank-3 authored linear response only; no geometry render, timing or proof validation",seed:seed0,cases:results.length,targetsPerCase:12,triplesPerCase:comb.length,weightedCoefficientChecks:totChecks,weightedCoefficientMax:maxCoeff,violations,all:summarize(results),regimes:summary,nonlinearCounterexample:{anchors:[[1,0,0],[0,1,0],[0,0,1]],anchorWeights:[2,2,2],target:[1,1,0],targetWeight:1,response:"f(a)=a.x*a.y",anchorValues:[0,0,0],weightedMaxvolBasisObjective:8,otherBasisMax:4,prediction:0,trueResponse:1}},null,2));
