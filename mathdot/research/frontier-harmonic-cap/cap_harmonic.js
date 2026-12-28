'use strict';
function cap(){
let rng=123456789;const R=()=>((rng=(Math.imul(rng,1664525)+1013904223)>>>0)/4294967296);
const pi=Math.PI, vec=()=>{let z=2*R()-1,p=2*pi*R(),r=Math.sqrt(1-z*z);return[r*Math.cos(p),r*Math.sin(p),z]}, unit=x=>{let s=Math.hypot(...x);return x.map(y=>y/s)},dot=(a,b)=>a.reduce((s,x,k)=>s+x*b[k],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],P2=t=>(3*t*t-1)/2,P4=t=>{let q=t*t;return(35*q*q-30*q+3)/8},K2=c=>c*(1+c)/2,K4=c=>c*(1+c)*(7*c*c-3)/8;
let fams=['weak','wide','cancel','coherent','random','bright'],rows={},maxInvariant=0,quadMax=0,quadCount=0;
let epsilon=.015;
for(let f of fams){let N=0,accept=0,tri=0,violation=0,max=0,RMS=0,always=0,bandOps=0,naiveOps=0,certSlack=0,optOmit=0;
for(let j=0;j<80;j++){
let U=vec(),lobes=[];
for(let i=0;i<8;i++){
let axis=(f==='coherent')?unit(U.map((v)=>v+.03*(R()-.5))):vec();
let w2=(R()-.5)*.25;let w4=(R()-.5)*(f==='weak'?.01:f==='bright'?2:.5);
if(f==='coherent')w4=.05+.08*R();
if(f==='cancel'&&i%2){axis=unit(lobes[i-1].axis.map(v=>v+.005*(R()-.5)));w4=-lobes[i-1].w4*(.95+.1*R())}
lobes.push({axis,w2,w4});}
let A=lobes.reduce((s,v)=>s+Math.abs(v.w4),0),E=0;
for(let a of lobes)for(let b of lobes)E+=a.w4*b.w4*P4(dot(a.axis,b.axis));
let S=Math.sqrt(Math.max(0,E)+128*Number.EPSILON*A*A);maxInvariant=Math.max(maxInvariant,S-A);
let field=n=>3+lobes.reduce((s,l)=>s+l.w2*P2(dot(l.axis,n))+l.w4*P4(dot(l.axis,n)),0);
for(let k=0;k<30;k++){let n=vec(),c=f==='wide'?R()*.7:.05+R()*.95;
let a2=K2(c),a4=K4(c),low=3,band=0;for(let l of lobes){let d=dot(n,l.axis);low+=a2*l.w2*P2(d);band+=a4*l.w4*P4(d)}
let B=Math.abs(a4)*S,T=Math.abs(a4)*A,e=Math.abs(band);N++;if(e>epsilon)optOmit++;if(e>B+1e-12)violation++;
let skip=B<=epsilon,skipTri=T<=epsilon;accept+=skip;tri+=skipTri;
let err=skip?e:0;RMS+=err*err;max=Math.max(max,err);always+=e*e;bandOps+=skip?0:lobes.length;naiveOps+=skipTri?0:lobes.length;certSlack+=B-e;
if(j===0&&k<6){let helper=Math.abs(n[2])>.9?[1,0,0]:[0,0,1],e1=unit(cross(helper,n)),e2=cross(n,e1),sum=0,M=128,P=128;
for(let i=0;i<M;i++){let t=c+(1-c)*(i+.5)/M,r=Math.sqrt(1-t*t);for(let q=0;q<P;q++){let p=2*pi*(q+.5)/P;let sample=n.map((v,a)=>t*v+r*(Math.cos(p)*e1[a]+Math.sin(p)*e2[a]));sum+=field(sample)}}sum/=M*P;quadMax=Math.max(quadMax,Math.abs(sum-low-band));quadCount++}
}}
rows[f]={N,accept,tri,violation,max,RMS:Math.sqrt(RMS/N),alwaysDropRMS:Math.sqrt(always/N),fullHighLobeEvals:N*8,adaptiveHighLobeEvals:bandOps,triHighLobeEvals:naiveOps,oracleEligible:N-optOmit,meanSlack:certSlack/N};}
return {epsilon,rows,quadCount,quadMax,maxInvariant};}
function stable(){let state=8250151;const R=()=>((state=(Math.imul(state,1664525)+1013904223)>>>0)/4294967296),vec=()=>{let z=2*R()-1,p=2*Math.PI*R(),r=Math.sqrt(1-z*z);return[r*Math.cos(p),r*Math.sin(p),z]},dot=(a,b)=>a.reduce((s,x,k)=>s+x*b[k],0),unit=a=>{let q=Math.hypot(...a);return a.map(x=>x/q)},p4=z=>{let q=z*z;return(35*q*q-30*q+3)/8};
function h4([x,y,z]){let z2=z*z,x2=x*x,y2=y*y,c1=-Math.sqrt(5/8)*z*(7*z2-3),c2=Math.sqrt(5)/4*(7*z2-1),c3=-Math.sqrt(35/8)*z,c4=Math.sqrt(35)/8;return[p4(z),c1*x,c1*y,c2*(x2-y2),2*c2*x*y,c3*x*(x2-3*y2),c3*y*(3*x2-y2),c4*(x2*x2-6*x2*y2+y2*y2),4*c4*x*y*(x2-y2)]}
let maxNorm=0,maxDot=0,badPair=0,bad=0,cases=0,zeroes=0,near={};
for(let i=0;i<40000;i++){let a=vec(),b=vec(),x=h4(a),y=h4(b);maxNorm=Math.max(maxNorm,Math.abs(dot(x,x)-1));maxDot=Math.max(maxDot,Math.abs(dot(x,y)-p4(dot(a,b))))}
for(let k=1;k<=16;k++){let maxNormAbs=0,nneg=0,maxEval=0,ratioMean=0;for(let j=0;j<1000;j++){let u=vec(),v=unit(u.map(c=>c+Math.pow(10,-k)*(R()-.5))),aa=h4(u),bb=h4(v);let h=aa.map((x,i)=>x-bb[i]),direct=Math.hypot(...h),gram=2-2*p4(dot(u,v)),estimated=Math.sqrt(Math.max(0,gram));if(gram<0)nneg++;if(estimated===0&&direct>0)zeroes++;maxNormAbs=Math.max(maxNormAbs,Math.abs(estimated-direct));if(direct>0)ratioMean+=estimated/direct;let n=vec(),e=p4(dot(u,n))-p4(dot(v,n)),actual=dot(h,h4(n));maxEval=Math.max(maxEval,Math.abs(e-actual));if(Math.abs(e)>direct+1e-13)bad++;cases++}near[k]={negativeGram:nneg,maxNormAbs,maxEval,meanEstimateRatio:ratioMean/1000};badPair+=nneg}
return{maxNorm,maxDot,near,badPair,bad,cases,zeroes};}
function main(){const r={cap:cap(),stable:stable()};console.log(JSON.stringify(r,null,2));if(Object.values(r.cap.rows).some(v=>v.violation||v.max>r.cap.epsilon+1e-12)||r.cap.quadMax>2e-5||r.stable.maxNorm>1e-12||r.stable.maxDot>1e-12||r.stable.bad) process.exitCode=1;}
main();
