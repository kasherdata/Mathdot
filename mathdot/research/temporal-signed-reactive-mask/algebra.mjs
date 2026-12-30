function halfRound(x){if(!Number.isFinite(x)||x===0)return x;let a=Math.abs(x),e=Math.max(-14,Math.floor(Math.log2(a))),p=2**(e-10),q=a/p,k=Math.floor(q),f=q-k;return Math.sign(x)*p*(f>.5||f===.5&&k%2?k+1:k)}

let seed=11473;const rng=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32};let checks=0,viol=0,capViol=0,capInfeasible=0,capBoundViol=0,maxUncapped=0,maxCapped=0;const eps=.04;
for(let i=0;i<1000;i++){let T=[0,0,0],H=[0,0,0],G=[0,0,0],E=0,F=0;
 for(let t=0;t<64;t++){let Q=t%5===0?[rng()-.5,rng()-.5,rng()-.5]:T.map(x=>x+.03*(rng()-.5)),d=Math.max(...Q.map((v,k)=>Math.abs(v-T[k]))),q=E+d,r=F+d,w=Math.min(.88,eps/Math.max(q,1e-15)),wc=Math.max(.088,Math.min(.88,eps/Math.max(r,1e-15)));H=H.map((x,k)=>w*x+(1-w)*Q[k]);G=G.map((x,k)=>wc*x+(1-wc)*Q[k]);E=w*q;F=wc*r;let a=Math.max(...H.map((x,k)=>Math.abs(x-Q[k]))),b=Math.max(...G.map((x,k)=>Math.abs(x-Q[k])));checks++;maxUncapped=Math.max(maxUncapped,a);maxCapped=Math.max(maxCapped,b);if(a>E+1e-12||E>eps+1e-12)viol++;if(b>F+1e-12)capBoundViol++;if(b>eps+1e-12)capViol++;if(F>eps+1e-12)capInfeasible++;T=Q }}
const B=[.6,.6,.6],T1=[.2,-.2,.1],T2=[-.2,.2,-.1];let signed=Math.max(...T1.map((v,i)=>Math.abs(v-T2[i]))),unsigned=T1.reduce((s,v,i)=>s+Math.abs(Math.abs(v)-Math.abs(T2[i])),0);
let algebra={checks,viol,capViol,capInfeasible,capBoundViol,maxUncapped,maxCapped,signed,unsigned};

const mixAlpha=(a,b)=>halfRound(b+(1-b)*a),addAlpha=(a,b)=>halfRound(a+b*b),subAlpha=(a,b)=>halfRound(a-b*b),mulAlpha=(a,b)=>halfRound(a*b);
let values={mix:mixAlpha(0,.5),add:addAlpha(0,.5),sub:subAlpha(0,.5),multiply:mulAlpha(0,.5),mixedMultiplyErases:mulAlpha(mixAlpha(0,.5),.1)};
let c=[.25,.42,.13],d=[.36,.15,.22],sim=c.reduce((s,x,i)=>s+x*d[i],0)/Math.max(c.reduce((s,x)=>s+x*x,0),d.reduce((s,x)=>s+x*x,0)),exponent=1+6*(1-sim),mixedSum=values.mix+values.sub,undefinedSample=values.sub<0&&mixedSum>0&&!Number.isInteger(exponent);
let blendControl={values,sim,exponent,mixedSum,undefinedSample,jsPowNonfinite:!Number.isFinite(Math.pow(values.sub,exponent)),clamped:Math.pow(Math.max(0,Math.min(.9,values.sub)),exponent)};

console.log(JSON.stringify({algebra,blendControl},null,2));
