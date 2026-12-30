// Independent numerical model, run node gamut_probe.mjs.
const results=(()=>{

const W=[.2126,.7152,.0722], dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0), clamp=(v)=>Math.max(0,Math.min(1,v)), clip=x=>x.map(clamp), max=Math.max,min=Math.min;
const M=[[.544814746488245,.373787398372697,.0813978551390581],[.140416948464053,.754137554567394,.105445496968552],[.0888104196149096,.178871756420858,.732317823964232]], N=[[1.96488741169489,-.855988495690215,-.108898916004672],[-.299313364904742,1.32639796461980,-.0270845997150571],[-.164352742528393,-.238183969428088,1.40253671195648]];
const mat=(m,v)=>m.map(row=>dot(row,v));
function agx(x,white=2,ct=1.25){let c=.18,p=c**ct,A=(1/c-1)*p,sl=ct*c**(ct-1)*A/(p+A)**2,w=(white-c)**2/(1-c)*sl;return mat(N,mat(M,x.map(v=>max(0,v))).map(x=>min(1,x<c?x**ct/(x**ct+A):c+sl*(x-c)*(1+(x-c)/w)/(1+sl*(x-c)/(1-c)))));}
const LM=[[.4122214708,.5363325363,.0514459929],[.2119034982,.6806995451,.1073969566],[.0883024619,.2817188376,.6299787005]], OK=[[.2104542553,.7936177850,-.0040720468],[1.9779984951,-2.4285922050,.4505937099],[.0259040371,.7827717662,-.8086757660]], LI=[[1,.3963377774,.2158037573],[1,-.1055613458,-.0638541728],[1,-.0894841775,-1.2914855480]], RI=[[4.0767416621,-3.3077115913,.2309699292],[-1.2684380046,2.6097574011,-.3413193965],[-.0041960863,-.7034186147,1.7076147010]];
const lab=x=>mat(OK,mat(LM,x).map(Math.cbrt)), rgb=l=>mat(RI,mat(LI,l).map(x=>x*x*x)), inside=x=>x.every(v=>v>=-1e-10&&v<=1+1e-10);
function rayLuma(x,soft=false){let y=dot(x,W);if(y<0||y>1)return clip(x);let c=x.map(v=>v-y),q=max(0,...c.map(v=>v>0?v/(1-y||1e-100):-v/(y||1e-100)));if(q<=0)return x;let k=.9,qq=soft&&q>k?k+(1-k)*(q-k)/(q-k+1-k):min(q,1);return c.map(v=>y+v*(qq/q));}
function polynomial(l){let [L,a,b]=l,d=mat(LI,[0,a,b]);return RI.map(row=>[dot(row,[L**3,L**3,L**3]),dot(row,d.map(x=>3*L*L*x)),dot(row,d.map(x=>3*L*x*x)),dot(row,d.map(x=>x*x*x))])}
const evalp=(p,t)=>((p[3]*t+p[2])*t+p[1])*t+p[0];
function pSafe(ps,t){return ps.every(([a,b,c,d])=>[a,a+b*t/3,a+(2*b*t+c*t*t)/3,((d*t+c)*t+b)*t+a].every(v=>v>=0&&v<=1));}
function exactFirst(ps){let tstar=1;for(let p of ps){let [a,b,c,d]=p;let roots=[];const A=3*d,B=2*c,C=b,di=B*B-4*A*C;if(Math.abs(A)<1e-18){if(Math.abs(B)>1e-18)roots.push(-C/B)}else if(di>=0){let s=Math.sqrt(di);roots.push((-B-s)/(2*A),(-B+s)/(2*A));}let pts=[0,...roots.filter(t=>t>0&&t<1).sort((a,b)=>a-b),1];for(let j=1;j<pts.length;j++){let left=pts[j-1],right=pts[j],v=evalp(p,right);if(v>=0&&v<=1)continue;let bound=v<0?0:1;for(let i=0;i<48;i++){let m=(left+right)/2,z=evalp(p,m);if((bound===0&&z>=0)||(bound===1&&z<=1))left=m;else right=m;}tstar=min(tstar,left);break;}}return tstar;}
function binary(p,bern=false,steps=12){let lo=0,hi=1;for(let i=0;i<steps;i++){let t=(lo+hi)/2;let ok=bern?pSafe(p,t):p.every(a=>{let v=evalp(a,t);return v>=0&&v<=1});if(ok)lo=t;else hi=t;}return lo;}
function arc(a,b){let z=Math.hypot(a[1],a[2])*Math.hypot(b[1],b[2]);return z>1e-9?Math.acos(max(-1,min(1,(a[1]*b[1]+a[2]*b[2])/z)))*180/Math.PI:0}
function stats(){return {n:0,meanH:0,meanL:0,meanE:0,maxH:0,viol:0}}
function m(s,old,v){let a=lab(v),h=arc(old,a),e=Math.hypot(...a.map((v,i)=>v-old[i]));s.n++;s.meanH+=h;s.meanL+=Math.abs(old[0]-a[0]);s.meanE+=e;s.maxH=max(s.maxH,h);s.viol+=!inside(v)}
let seed=251863,rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
let out={};for(let white of [2,4,8,16]){let ss={clip:stats(),rgb:stats(),okExact:stats(),okBern:stats()},counts={total:0,oog:0,refused:0,bernDiff:0,maxBernLoss:0,binaryOver:0,rayEwin:0,rayHwin:0,bernViol:0},palette=[[1,.15,.07],[.9,.55,.36],[.2,.6,.1],[.03,.3,1],[.9,.01,.3],[.8,.8,.03],[.2,.03,1],[1,.015,.002]],cases=[];for(let i=0;i<50000;i++){let u=i<16000?palette[i%palette.length].map(v=>v*(.8+.4*rand())):Array.from({length:3},()=>rand()**(i%2?4:1));let exp=2**(-8+14*rand()),x=agx(u.map(v=>v*exp),white);counts.total++;if(inside(x))continue;counts.oog++;let l=lab(x);if(l[0]<=0||l[0]>=1){counts.refused++;continue}let p=polynomial(l),t=exactFirst(p),tb=binary(p,true),tn=binary(p,false),c=p.map(z=>evalp(z,t)),b=p.map(z=>evalp(z,tb)),r=rayLuma(x),q=clip(x);m(ss.clip,l,q);m(ss.rgb,l,r);m(ss.okExact,l,c);m(ss.okBern,l,b);counts.bernDiff+=t-tb>.001;counts.maxBernLoss=max(counts.maxBernLoss,t-tb);counts.binaryOver+=tn>t+1e-9;counts.bernViol+=tb>t+1e-9;counts.rayHwin+=arc(l,lab(r))<arc(l,lab(q));counts.rayEwin+=Math.hypot(...lab(r).map((v,i)=>v-l[i]))<Math.hypot(...lab(q).map((v,i)=>v-l[i]));}
for(let s of Object.values(ss))for(let k of ["meanH","meanL","meanE"])s[k]/=s.n||1;out[white]={counts,ss};}

return out;

})();
const adversarial=(()=>{

const W=[.2126,.7152,.0722], dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0), clamp=(v)=>Math.max(0,Math.min(1,v)), clip=x=>x.map(clamp), max=Math.max,min=Math.min;
const M=[[.544814746488245,.373787398372697,.0813978551390581],[.140416948464053,.754137554567394,.105445496968552],[.0888104196149096,.178871756420858,.732317823964232]], N=[[1.96488741169489,-.855988495690215,-.108898916004672],[-.299313364904742,1.32639796461980,-.0270845997150571],[-.164352742528393,-.238183969428088,1.40253671195648]];
const mat=(m,v)=>m.map(row=>dot(row,v));
function agx(x,white=2,ct=1.25){let c=.18,p=c**ct,A=(1/c-1)*p,sl=ct*c**(ct-1)*A/(p+A)**2,w=(white-c)**2/(1-c)*sl;return mat(N,mat(M,x.map(v=>max(0,v))).map(x=>min(1,x<c?x**ct/(x**ct+A):c+sl*(x-c)*(1+(x-c)/w)/(1+sl*(x-c)/(1-c)))));}
const LM=[[.4122214708,.5363325363,.0514459929],[.2119034982,.6806995451,.1073969566],[.0883024619,.2817188376,.6299787005]], OK=[[.2104542553,.7936177850,-.0040720468],[1.9779984951,-2.4285922050,.4505937099],[.0259040371,.7827717662,-.8086757660]], LI=[[1,.3963377774,.2158037573],[1,-.1055613458,-.0638541728],[1,-.0894841775,-1.2914855480]], RI=[[4.0767416621,-3.3077115913,.2309699292],[-1.2684380046,2.6097574011,-.3413193965],[-.0041960863,-.7034186147,1.7076147010]];
const lab=x=>mat(OK,mat(LM,x).map(Math.cbrt)), rgb=l=>mat(RI,mat(LI,l).map(x=>x*x*x)), inside=x=>x.every(v=>v>=-1e-10&&v<=1+1e-10);
function rayLuma(x,soft=false){let y=dot(x,W);if(y<0||y>1)return clip(x);let c=x.map(v=>v-y),q=max(0,...c.map(v=>v>0?v/(1-y||1e-100):-v/(y||1e-100)));if(q<=0)return x;let k=.9,qq=soft&&q>k?k+(1-k)*(q-k)/(q-k+1-k):min(q,1);return c.map(v=>y+v*(qq/q));}
function polynomial(l){let [L,a,b]=l,d=mat(LI,[0,a,b]);return RI.map(row=>[dot(row,[L**3,L**3,L**3]),dot(row,d.map(x=>3*L*L*x)),dot(row,d.map(x=>3*L*x*x)),dot(row,d.map(x=>x*x*x))])}
const evalp=(p,t)=>((p[3]*t+p[2])*t+p[1])*t+p[0];
function pSafe(ps,t){return ps.every(([a,b,c,d])=>[a,a+b*t/3,a+(2*b*t+c*t*t)/3,((d*t+c)*t+b)*t+a].every(v=>v>=0&&v<=1));}
function exactFirst(ps){let tstar=1;for(let p of ps){let [a,b,c,d]=p;let roots=[];const A=3*d,B=2*c,C=b,di=B*B-4*A*C;if(Math.abs(A)<1e-18){if(Math.abs(B)>1e-18)roots.push(-C/B)}else if(di>=0){let s=Math.sqrt(di);roots.push((-B-s)/(2*A),(-B+s)/(2*A));}let pts=[0,...roots.filter(t=>t>0&&t<1).sort((a,b)=>a-b),1];for(let j=1;j<pts.length;j++){let left=pts[j-1],right=pts[j],v=evalp(p,right);if(v>=0&&v<=1)continue;let bound=v<0?0:1;for(let i=0;i<48;i++){let m=(left+right)/2,z=evalp(p,m);if((bound===0&&z>=0)||(bound===1&&z<=1))left=m;else right=m;}tstar=min(tstar,left);break;}}return tstar;}
function binary(p,bern=false,steps=12){let lo=0,hi=1;for(let i=0;i<steps;i++){let t=(lo+hi)/2;let ok=bern?pSafe(p,t):p.every(a=>{let v=evalp(a,t);return v>=0&&v<=1});if(ok)lo=t;else hi=t;}return lo;}
function arc(a,b){let z=Math.hypot(a[1],a[2])*Math.hypot(b[1],b[2]);return z>1e-9?Math.acos(max(-1,min(1,(a[1]*b[1]+a[2]*b[2])/z)))*180/Math.PI:0}
function stats(){return {n:0,meanH:0,meanL:0,meanE:0,maxH:0,viol:0}}
function m(s,old,v){let a=lab(v),h=arc(old,a),e=Math.hypot(...a.map((v,i)=>v-old[i]));s.n++;s.meanH+=h;s.meanL+=Math.abs(old[0]-a[0]);s.meanE+=e;s.maxH=max(s.maxH,h);s.viol+=!inside(v)}
let seed=251863,rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};

let fail=0,extra=0,most=0,ex=null,negativeControl=0;
for(let i=0;i<100000;i++){let L=.000001+.999998*rand(),theta=2*Math.PI*rand(),C=2**(-12+15*rand());let l=[L,C*Math.cos(theta),C*Math.sin(theta)],p=polynomial(l),t=exactFirst(p),tn=binary(p,false,12),tb=binary(p,true,12);if(tn>t+1e-9){fail++;if(!ex)ex={l,t,tn,tb}}if(tb>t+1e-9)extra++;most=max(most,t-tb);if(t-tb>.01)negativeControl++;}
return {fail,extra,most,ex,negativeControl};
})();
console.log(JSON.stringify({results,adversarial},null,2));