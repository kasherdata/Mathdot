// node dispersive_edge_prism.js. Fused silica Sellmeier, 2D unpolarized first transmitted path.
const LO=380,HI=780,PI=Math.PI,deg=x=>x*PI/180;
function index(w){let l=w*.001,x=l*l;return Math.sqrt(1+.6961663*x/(x-.0684043**2)+.4079426*x/(x-.1162414**2)+.8974794*x/(x-9.896161**2))}
function powR(c,d,n1,n2){let s=(n1*c-n2*d)/(n1*c+n2*d),p=(n2*c-n1*d)/(n2*c+n1*d);return [s*s,p*p]}
const cmfL=[[[.362,442,.0624,.0374],[1.056,599.8,.0264,.0323],[-.065,501.1,.049,.0382]],[[.821,568.8,.0213,.0247],[.286,530.9,.0613,.0322]],[[1.217,437,.0845,.0278],[.681,459,.0385,.0725]]];
function cmf(w){return cmfL.map(ls=>ls.reduce((a,[k,m,l,r])=>a+k*Math.exp(-.5*((w-m)*(w<m?l:r))**2),0))}
function spectrum(b,w){return b.reduce((s,[amp,m,k])=>s+amp*Math.exp(-.5*((w-m)*k)**2),0)}
function erf(x){let sign=x<0?-1:1,z=Math.abs(x),t=1/(1+.3275911*z);return sign*(1-((((1.061405429*t-1.453152027)*t+1.421413741)*t-.284496736)*t+.254829592)*t*Math.exp(-z*z))}
const erfErr=1.5e-7;
function gaussInt(a,b,amp,m,inv){let f=amp*Math.sqrt(PI/2)/inv;let v=f*(erf((b-m)*inv/Math.sqrt(2))-erf((a-m)*inv/Math.sqrt(2)));return {v,e:2*erfErr*Math.abs(f)}}
function weights(band,a,b){
 let v=[0,0,0],upper=[0,0,0],e=[0,0,0];for(let j=0;j<3;j++)for(let [amp,m,l,r] of cmfL[j])for(let [ba,bm,bk] of band){
  for(let [x,y,inv] of [[a,Math.min(b,m),l],[Math.max(a,m),b,r]])if(y>x){
   let q=inv*inv+bk*bk,mu=(inv*inv*m+bk*bk*bm)/q,coef=amp*ba*Math.exp(-.5*(inv*inv*bk*bk/q)*(m-bm)**2),z=gaussInt(x,y,coef,mu,Math.sqrt(q));
   v[j]+=z.v;e[j]+=z.e;upper[j]+=Math.abs(z.v)+z.e;
  }
 }return {v,upper,e};
}
const normY=weights([[1,0,0]],LO,HI).v[1];
function W(w,g){let n=index(w),sa=Math.sin(g.alpha);return sa*Math.cos(g.A)-Math.sqrt(n*n-sa*sa)*Math.sin(g.A)}
function ray(w,g){let n=index(w),b=Math.asin(Math.sin(g.alpha)/n),gamma=b-g.A,u=n*Math.sin(gamma);if(Math.abs(u)>=1||Math.cos(gamma)<=0)return null;let delta=Math.asin(u),r1=powR(Math.cos(g.alpha),Math.cos(b),1,n),r2=powR(Math.cos(gamma),Math.cos(delta),n,1);return {theta:g.A+delta,T:.5*((1-r1[0])*(1-r2[0])+(1-r1[1])*(1-r2[1]))}}
function bandAt(g,theta){let j=0;while(j<g.edges.length&&theta>=g.edges[j])j++;return g.bands[j]}
function squareRange(a,b){let m=a*b<=0?0:Math.min(a*a,b*b);return[m,Math.max(a*a,b*b)]}
function ampRange(x0,x1,y0,y1){return [(x0-y1)/(x0+y1),(x1-y0)/(x1+y0)]}
function refl(x0,x1,y0,y1){return squareRange(...ampRange(x0,x1,y0,y1))}
function cosRange(a,b){return [Math.min(Math.cos(a),Math.cos(b)),a<=0&&b>=0?1:Math.max(Math.cos(a),Math.cos(b))]}
function Tb(a,b,g){
 let nl=index(b),nh=index(a),sa=Math.sin(g.alpha),br=[Math.asin(sa/nl),Math.asin(sa/nh)].sort((x,y)=>x-y),cb=cosRange(...br),cg=cosRange(br[0]-g.A,br[1]-g.A),w0=Math.max(-1,W(a,g)),w1=Math.min(1,W(b,g));
 if(w0>w1||cg[0]<=0)return [0,1];
 let cd=[Math.sqrt(Math.max(0,1-Math.max(w0*w0,w1*w1))),w0<=0&&w1>=0?1:Math.sqrt(Math.max(0,1-Math.min(w0*w0,w1*w1)))],c=Math.cos(g.alpha);
 let rs1=refl(c,c,nl*cb[0],nh*cb[1]),rp1=refl(nl*c,nh*c,cb[0],cb[1]);
 let rs2=refl(nl*cg[0],nh*cg[1],cd[0],cd[1]),rp2=refl(cg[0],cg[1],nl*cd[0],nh*cd[1]);
 let lo=.5*((1-rs1[1])*(1-rs2[1])+(1-rp1[1])*(1-rp2[1])),hi=.5*((1-rs1[0])*(1-rs2[0])+(1-rp1[0])*(1-rp2[0]));return [Math.max(0,lo),Math.min(1,hi)];
}
function root(fn,target,a,b){for(let i=0;i<48;i++){let m=(a+b)/2;if(fn(m)<target)a=m;else b=m}return(a+b)/2}
function cuts(g,algebraic=true){
 let fn=algebraic?w=>W(w,g):w=>{let n=index(w);return n*Math.sin(Math.asin(Math.sin(g.alpha)/n)-g.A)};
 let a=LO,b=HI;if(fn(b)<=-1||fn(a)>=1)return [];
 if(fn(a)<-1)a=root(fn,-1,a,b);
 if(fn(b)>1)b=root(fn,1,a,b);
 let out=[a,b];
 for(let e of g.edges){let d=e-g.A;if(d<=-PI/2||d>=PI/2)continue;let q=Math.sin(d);if(q>fn(a)&&q<fn(b))out.push(root(fn,q,a,b))}
 return out.sort((a,b)=>a-b);
}
const nodes=[-.9602898564975363,-.7966664774136267,-.525532409916329,-.1834346424956498,.1834346424956498,.525532409916329,.7966664774136267,.9602898564975363],gw=[.1012285362903763,.2223810344533745,.3137066458778873,.362683783378362,.362683783378362,.3137066458778873,.2223810344533745,.1012285362903763];
const add=(a,b)=>a.map((x,i)=>x+b[i]),scale=(a,s)=>a.map(x=>x*s);
function reference(g,h=.5){let c=cuts(g,false),out=[0,0,0];for(let i=0;i<c.length-1;i++){let a=c[i],b=c[i+1],p=Math.ceil((b-a)/h);for(let j=0;j<p;j++){let x=a+(b-a)*j/p,y=a+(b-a)*(j+1)/p,m=(x+y)/2,r=(y-x)/2;for(let k=0;k<8;k++){let w=m+r*nodes[k],ray0=ray(w,g);if(ray0){let L=spectrum(bandAt(g,ray0.theta),w);out=add(out,scale(cmf(w),L*ray0.T*r*gw[k]))}}}}return scale(out,1/normY)}
function baseline(g,N){let out=[0,0,0];for(let i=0;i<N;i++){let a=LO+(HI-LO)*i/N,b=LO+(HI-LO)*(i+1)/N,w=(a+b)/2,r=ray(w,g);if(r)out=add(out,scale(weights(bandAt(g,r.theta),a,b).v,r.T))}return scale(out,1/normY)}
function candidate(g,tol=.0005,max=512){
 if(!(g.A>0&&g.A<PI/2&&Math.abs(g.alpha)<PI/2&&g.bands.length===g.edges.length+1&&g.edges.every((x,i)=>Number.isFinite(x)&&(i===0||x>g.edges[i-1]))&&g.bands.every(b=>b.every(c=>c.length===3&&c.every(Number.isFinite)&&c[0]>=0&&c[2]>=0))))return {kind:'domain'};
 let br=[Math.asin(Math.sin(g.alpha)/index(LO)),Math.asin(Math.sin(g.alpha)/index(HI))].sort((a,b)=>a-b);if(cosRange(br[0]-g.A,br[1]-g.A)[0]<=1e-10)return {kind:'domain'};
 let c=cuts(g),leaves=[],evals=0;if(c.length-1>max)return {kind:'budget',v:[0,0,0],e:[Infinity,Infinity,Infinity],evals:0,roots:0};
 function make(a,b,band){let T=Tb(a,b,g),z=weights(band,a,b),mid=(T[0]+T[1])/2,e=T[1]-mid;evals++;return {a,b,band,v:scale(z.v,mid),err:z.upper.map((x,i)=>e*x+Math.abs(mid)*z.e[i])}}
 for(let j=0;j<c.length-1;j++){let a=c[j],b=c[j+1],r=ray((a+b)/2,g);if(r)leaves.push(make(a,b,bandAt(g,r.theta)))}
 function sums(){let v=[0,0,0],e=[0,0,0];for(let q of leaves){v=add(v,q.v);e=add(e,q.err)}return {v:scale(v,1/normY),e:scale(e,1/normY)}}
 let res=sums();while(Math.max(...res.e)>tol&&evals+2<=max&&leaves.length){let ix=0;for(let j=1;j<leaves.length;j++)if(Math.max(...leaves[j].err)>Math.max(...leaves[ix].err))ix=j;let q=leaves[ix],m=(q.a+q.b)/2;leaves.splice(ix,1,make(q.a,m,q.band),make(m,q.b,q.band));res=sums()}
 return {...res,kind:Math.max(...res.e)<=tol?'ok':'budget',evals,edges:Math.max(0,c.length-2),roots:c.length===0?0:Math.max(0,c.length-2)+(c[0]>LO?1:0)+(c[c.length-1]<HI?1:0)};
}
let seed=998712;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return(seed+.5)/4294967296}
const bands=[[[1,0,0]],[[.15,0,0],[.85,610,.025]],[[.1,0,0],[.9,455,.027]],[[.12,0,0],[.88,540,.04]],[[.01,0,0],[.99,470,.18]],[[.01,0,0],[.99,630,.11]],[[.02,0,0]]];
const maxerr=(a,b)=>Math.max(...a.map((x,i)=>Math.abs(x-b[i]))),sumerr=(a,b)=>a.reduce((s,x,i)=>s+(x-b[i])**2,0)/3;
let S={cases:0,ok:0,budget:0,allTIR:0,referenceConvergence:0,maxCandidate:0,candidateSq:0,roots:0,partialTIR:0,boundViolations:0,maxBudgetError:0,meanEvals:0,maxEvals:0,baseline:{},counter:null,temporal:{}};
for(let n of [3,8,16,32,64,128,512])S.baseline[n]={sq:0,max:0};
let examples=[];
for(let i=0;i<260;i++){
 let g={alpha:deg(-15+85*rand()),A:deg(5+55*rand()),edges:[],bands:[]};if(i>=220){g.alpha=deg(5+45*rand());let w=430+250*rand(),n=index(w);g.A=Math.asin(Math.sin(g.alpha)/n)+Math.asin(1/n);}let r=cuts(g,false);
 if(r.length){let a=ray(r[0]+1e-6,g),b=ray(r[r.length-1]-1e-6,g);if(a&&b){let n=Math.floor(rand()*6);for(let j=0;j<n;j++)g.edges.push(a.theta+(b.theta-a.theta)*rand());g.edges.sort((x,y)=>x-y);}}
 for(let j=0;j<=g.edges.length;j++)g.bands.push(bands[Math.floor(rand()*bands.length)]);
 let ref=reference(g,.5),q=reference(g,.25),p=candidate(g);S.cases++;if(!r.length)S.allTIR++;else if(r[0]>LO)S.partialTIR++;S.roots+=p.roots;S.candidateSq+=sumerr(p.v,q);S.referenceConvergence=Math.max(S.referenceConvergence,maxerr(ref,q));
 let e=maxerr(p.v,q);S.meanEvals+=p.evals;S.maxEvals=Math.max(S.maxEvals,p.evals);
 if(p.kind==='ok'){S.ok++;S.maxCandidate=Math.max(S.maxCandidate,e);if(p.v.some((x,j)=>Math.abs(x-q[j])>p.e[j]+3e-7))S.boundViolations++}else{S.budget++;S.maxBudgetError=Math.max(S.maxBudgetError,e)}
 for(let n of [3,8,16,32,64,128,512]){let v=baseline(g,n),e0=maxerr(v,q);S.baseline[n].sq+=sumerr(v,q);S.baseline[n].max=Math.max(S.baseline[n].max,e0);if(n===32&&(!S.counter||e0>S.counter.error))S.counter={g,ref:q,baseline:v,candidate:p.v,error:e0,kind:p.kind}}
 if(r.length&&g.edges.length&&examples.length<8)examples.push(g);
}
S.meanEvals/=S.cases;S.meanRoots=S.roots/S.cases;S.candidateRMSE=Math.sqrt(S.candidateSq/S.cases);for(let n in S.baseline)S.baseline[n].rmse=Math.sqrt(S.baseline[n].sq/S.cases);
let M={refChange:0,base32ChangeError:0,base128ChangeError:0,candidateChangeError:0,candidateBudget:0,frames:0};
for(let g of examples){let cut=cuts(g),a=ray(cut[0]+1e-6,g),b=ray(cut[cut.length-1]-1e-6,g);if(!a||!b)continue;let prev=null;for(let i=0;i<24;i++){let h={...g,edges:[a.theta+(b.theta-a.theta)*i/23],bands:[bands[0],bands[6]]},r=reference(h,.5),p=candidate(h),b32=baseline(h,32),b128=baseline(h,128);if(prev){let d=add(r,scale(prev.r,-1));M.refChange=Math.max(M.refChange,maxerr(d,[0,0,0]));M.base32ChangeError=Math.max(M.base32ChangeError,maxerr(add(b32,scale(prev.b32,-1)),d));M.base128ChangeError=Math.max(M.base128ChangeError,maxerr(add(b128,scale(prev.b128,-1)),d));M.candidateChangeError=Math.max(M.candidateChangeError,maxerr(add(p.v,scale(prev.p,-1)),d));}if(p.kind!=='ok')M.candidateBudget++;prev={r,p:p.v,b32,b128};M.frames++}}
S.temporal=M;let forced=candidate(S.counter.g,.0000001,8);S.forcedBudget={kind:forced.kind,estError:Math.max(...forced.e),evals:forced.evals};
console.log(JSON.stringify(S,null,2));