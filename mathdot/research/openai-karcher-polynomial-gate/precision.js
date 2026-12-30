// Finite F32 witness; not native engine execution/rounding guarantee.
const {generate,gate,native,angular,coeff}=require('./model.js');
const f=Math.fround,dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.hypot(...a),unit=a=>a.map(x=>x/norm(a)),neg=a=>a.map(x=>-x);
const plus=(a,b)=>a.map((x,i)=>f(x+b[i])),mul=(a,w)=>a.map(x=>f(x*w)),qc=q=>[-q[0],-q[1],-q[2],q[3]];
function qm(a,b){let u=(x,y)=>f(x*y),a1=(x,y)=>f(x+y),s=(x,y)=>f(x-y);return [s(a1(a1(u(a[3],b[0]),u(a[0],b[3])),u(a[1],b[2])),u(a[2],b[1])),a1(s(a1(u(a[3],b[1]),u(a[1],b[3])),u(a[0],b[2])),u(a[2],b[0])),a1(s(a1(u(a[3],b[2]),u(a[2],b[3])),u(a[1],b[0])),u(a[0],b[1])),s(s(s(u(a[3],b[3]),u(a[0],b[0])),u(a[1],b[1])),u(a[2],b[2]))];}
function len(a){let s=0;for(let x of a)s=f(s+f(x*x));return f(Math.sqrt(s));}
function normalized(a){return mul(a,f(1/len(a)));}
function native32(inputs,two){
 let q=normalized(inputs.reduce((s,{q,w})=>plus(s,mul(q,w)),[0,0,0,0]));
 for(let i=0;i<4;i++){let s=[0,0,0];for(const {q:p,w} of inputs){let d=qm(qc(q),p),v=d.slice(0,3),r=len(v);if(r>0)s=plus(s,mul(v,f(f(w*f(Math.atan2(r,d[3])))/r)));}
 let h=len(s);if(h<1e-5)break;s=mul(s,f(f(Math.sin(h))/h));q=normalized(qm(q,[...s,f(Math.cos(h))]));if(h<.001||two)break;}
 return unit(q);
}
function run(seed,count=1200,tol=.0002){
 let admitted=0,refused=0,maxTo32=0,maxF64to32=0,maxExtra=0,violWithMargin=0,violIdeal=0,nearWeight=0;
 for(let i=0;i<count;i++){const kind=['close','asymmetric','aligned','rest','wide','halfturn'][i%6],n=3+i%13,sp=[.005,.02,.05,.1,.2,.35,.5][Math.floor(i/6)%7];let G=generate(seed+i*41,kind,n,sp);
 const p=G.inputs.map(x=>({q:x.q.map(f),w:f(x.w)})),ideal=p.map(x=>({q:unit(x.q),w:x.w})),W=ideal.reduce((s,x)=>s+x.w,0);nearWeight=Math.max(nearWeight,Math.abs(1-W));
 const a=gate(ideal,tol,2,G.twoNoRest);if(a.kind==='fallback'){refused++;continue;}
 admitted++;const v=native32(p,G.twoNoRest),ref=native(ideal,G.twoNoRest).q,q=unit(a.q.map(f)),e=angular(q,v),err=angular(q,ref);
 maxTo32=Math.max(maxTo32,e);maxF64to32=Math.max(maxF64to32,angular(ref,v));maxExtra=Math.max(maxExtra,e-a.bound);
 if(err>a.bound+1e-6)violIdeal++;if(e>a.bound+1e-5)violWithMargin++;
 }
 return {seed,count,tol,admitted,refused,maxTo32,maxF64to32,maxExtra,violWithMargin,violIdeal,nearWeight};
}
function tails(N=50000){let maxRatio=[0,0,0,0],viol=[0,0,0,0];for(let i=1;i<=N;i++){let t=.5*(i/N)**3,v=2*Math.asin(Math.sqrt(t/2))/Math.sqrt(2*t-t*t);for(let k=0;k<4;k++){let poly=0;for(let j=0;j<=k;j++)poly+=coeff(j)*t**j;let cap=coeff(k+1)*t**(k+1)/(1-t/2),e=v-poly;if(e>cap+1e-14||e<-1e-14)viol[k]++;if(cap>1e-10)maxRatio[k]=Math.max(maxRatio[k],e/cap);}}return {N,maxRatio,viol};}
if(typeof module!=='undefined')module.exports={run,tails};
