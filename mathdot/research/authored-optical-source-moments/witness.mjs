function run(){
let seed=0x519af2,rr=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296),eps=2e-4;
const X=[.1834346424956498,.525532409916329,.7966664774136267,.9602898564975363],W=[.362683783378362,.3137066458778873,.2223810344533745,.1012285362903763];
function moments(t,n){let e=Math.exp(-t),A=-Math.expm1(-t);if(n===0)return A;if(t<.5){let term=t,s=0;for(let k=0;k<24;k++){s+=term/(n+k+1);term*=(-t)/(k+1)}return s}
let m=A;for(let k=1;k<=n;k++)m=k*m/t-e;return m}
function source(p,x){return p.a+p.b*x+p.c*x*x+p.d*Math.cos(p.k*x+p.ph)}
function physical(p,s){let x=p.z*s+(1-p.z)*s*s;return p.t*(p.z+2*(1-p.z)*s)*Math.exp(-p.t*x)*source(p,x)}
function gl(p,c,h){let s=0;for(let j=0;j<4;j++)s+=W[j]*(physical(p,c+h*X[j])+physical(p,c-h*X[j]));return h*s}
function ref(p){let n=Math.max(32,Math.ceil(p.t*2+p.k*2));let s=0;for(let j=0;j<n;j++)s+=gl(p,(j+.5)/n,.5/n);return s}
function adaptive(p){let calls=0;function q(c,h){calls+=8;return gl(p,c,h)}function go(c,h,v,d){let a=q(c-h/2,h/2),b=q(c+h/2,h/2),s=a+b;if((Math.abs(s-v)<eps/128*h*2 && h*(p.t+p.k)<=.5)||d===18)return s;return go(c-h/2,h/2,a,d+1)+go(c+h/2,h/2,b,d+1)}return {v:go(.5,.5,q(.5,.5),0),calls}}
function candidate(p){if(!p.eligible||p.t<=0||p.z<=0||p.z>=2||!Number.isFinite(p.t))return {mode:"refuse",calls:0};
let A=moments(p.t,0),M2=2*Math.abs(p.c)+Math.abs(p.d)*p.k*p.k,M3=Math.abs(p.d)*p.k**3,B1=A*M2/8,B2=A*M3/(72*Math.sqrt(3));if(B1>eps/2&&B2>eps/2){let y=adaptive(p);return {mode:"fallback",calls:y.calls,v:y.v}}let q0=source(p,0),q1=source(p,1),m1=moments(p.t,1);
if(B1<=eps/2)return {mode:"linear",calls:2,bound:B1,v:q0*A+(q1-q0)*m1};
if(B2<=eps/2){let mid=source(p,.5),c=2*(q1+q0-2*mid),b=q1-q0-c;return {mode:"quadratic",calls:3,bound:B2,v:q0*A+b*m1+c*moments(p.t,2)}}
let y=adaptive(p);return {mode:"fallback",calls:y.calls,v:y.v}}
function baseline(p,n){let s=0;for(let j=0;j<n;j++)s+=source(p,(j+.5)/n)*Math.exp(-p.t*j/n)*(-Math.expm1(-p.t/n));return s}
let results=[];
for(let fam of ["linear","quadratic","gentle","rapid","thin","thick"]){let o={family:fam,cases:0,linear:0,quadratic:0,fallback:0,boundViol:0,candidateViol:0,adaptiveViol:0,mid1Viol:0,mid3Viol:0,mid8Viol:0,maxCandidate:0,maxAdaptive:0,maxMid3:0,candidateQ:0,adaptiveQ:0};for(let j=0;j<360;j++){let p={t:10**(-3+5*rr()),z:.03+1.94*rr(),b:rr()*2-1,c:rr()*2-1,d:rr()*.4,k:rr()*12,ph:rr()*6.28,eligible:true};if(fam==="linear"){p.c=0;p.d=0}if(fam==="quadratic")p.d=0;if(fam==="gentle"){p.d*=.02;p.k*=.1}if(fam==="rapid")p.k*=3;if(fam==="thin")p.t=10**(-7+4*rr());if(fam==="thick")p.t=10+90*rr();p.a=.1+Math.abs(p.b)+Math.abs(p.c)+Math.abs(p.d);
let r=ref(p),v=candidate(p),g=adaptive(p),e=Math.abs(v.v-r),eg=Math.abs(g.v-r),b1=Math.abs(baseline(p,1)-r),b3=Math.abs(baseline(p,3)-r),b8=Math.abs(baseline(p,8)-r);o.cases++;o[v.mode]++;o.boundViol+=v.mode!=="fallback"&&e>v.bound+1e-12;o.candidateViol+=e>eps;o.adaptiveViol+=eg>eps;o.mid1Viol+=b1>eps;o.mid3Viol+=b3>eps;o.mid8Viol+=b8>eps;o.maxCandidate=Math.max(o.maxCandidate,e);o.maxAdaptive=Math.max(o.maxAdaptive,eg);o.maxMid3=Math.max(o.maxMid3,b3);o.candidateQ+=v.calls;o.adaptiveQ+=g.calls}results.push(o)}
return {seed:"0x519af2",eps,results,negative:{unknownOrIndependentEmission:candidate({eligible:false,t:1,z:1}).mode,zero:candidate({eligible:true,t:0,z:1}).mode,negativeDensityEndpoint:candidate({eligible:true,t:1,z:2.1}).mode}}
}
console.log(JSON.stringify(run(),null,2));
