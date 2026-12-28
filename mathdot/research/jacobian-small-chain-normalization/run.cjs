"use strict";


const EPS=1e-5, pi=Math.PI, add=(a,b)=>a.map((x,i)=>x+b[i]), sub=(a,b)=>a.map((x,i)=>x-b[i]), mul=(a,k)=>a.map(x=>x*k), dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0), cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]], norm=a=>Math.hypot(...a), unit=a=>mul(a,1/norm(a)), sq=a=>dot(a,a), clone=P=>P.map(x=>x.slice()), angle=(a,b)=>Math.atan2(norm(cross(a,b)),dot(a,b));
function rot(v,k,t){let c=Math.cos(t),s=Math.sin(t);return add(add(mul(v,c),mul(cross(k,v),s)),mul(k,dot(k,v)*(1-c)))}
function apply(P,i,k,t){let A=P[i];for(let j=i+1;j<P.length;j++)P[j]=add(A,rot(sub(P[j],A),k,t));}
function error(P,T){return sq(sub(P.at(-1),T))}
function source(P,T,lim){P=clone(P);for(let i=0;i<P.length-1;i++){
 if(norm(sub(P[i+1],P[i]))<EPS)continue;
 let h=sub(P.at(-1),P[i]),e=sub(T,P.at(-1)),c=cross(h,e);
 if(sq(c)<EPS)continue;
 apply(P,i,unit(c),Math.min(norm(c)/Math.max(EPS,sq(h)),lim));
}return P}


function scoped(P,T,lim,L,eligible=true){
 if(!eligible||!(L>0&&L<=.125))return source(P,T,lim);
 P=clone(P);
 for(let i=0;i<P.length-1;i++){
 let len=norm(sub(P[i+1],P[i]));
 if(len/L<EPS)continue;
 let h=mul(sub(P.at(-1),P[i]),1/L),e=mul(sub(T,P.at(-1)),1/L),c=cross(h,e);
 if(sq(c)<EPS)continue;
 apply(P,i,unit(c),Math.min(norm(c)/Math.max(EPS,sq(h)),lim));
 }return P
}
function runScoped(P,T,L,lim=.2,iters=30,enable=true,eligible=true){let Q=clone(P);for(let i=0;i<iters;i++){Q=enable?scoped(Q,T,lim,L,eligible):source(Q,T,lim);if(error(Q,T)<=L*L*1e-16)break;}return{P:Q,e:norm(sub(Q.at(-1),T))/L}}

const result=(()=>{const stats=(()=>{
let rng=913178;function rand(){rng=(Math.imul(rng,1664525)+1013904223)>>>0;return rng/4294967296}function rv(){return unit([rand()-.5,rand()-.5,rand()-.5])}
let maxResidualDiff=0,maxJointDiff=0,drift=0,largeWorse=0,smallBetter=0,smallWorse=0,total=0,selected=[],largeBitExact=0,ineligibleBitExact=0;
let scales=[.0001,.001,.01,.1,.125,.2,.5,.9,1,10,100,1000];
for(let i=0;i<500;i++){
 let n=2+i%7,P=[[0,0,0]],len=Array.from({length:n},()=>.15+rand()),L=len.reduce((s,v)=>s+v,0);
 for(let a of len)P.push(add(P.at(-1),mul(i%5===0?[1,0,0]:rv(),a/L)));
 let T=i%5===0?[.7,.2,0]:i%5===1?mul(rv(),1.2):mul(rv(),.1+.8*rand());
 let unitBase=runScoped(P,T,1,.2,30,false);
 for(let s of scales){let Q=P.map(v=>mul(v,s)),U=mul(T,s),r=runScoped(Q,U,s),old=runScoped(Q,U,s,.2,30,false);total++;
 if(s<=.125)maxResidualDiff=Math.max(maxResidualDiff,Math.abs(r.e-unitBase.e));
if(s>.125&&JSON.stringify(r)===JSON.stringify(old))largeBitExact++;
 if(s<=.125)for(let j=0;j<Q.length;j++)maxJointDiff=Math.max(maxJointDiff,norm(sub(mul(r.P[j],1/s),unitBase.P[j])));
 for(let j=0;j<n;j++)drift=Math.max(drift,Math.abs(norm(sub(r.P[j+1],r.P[j]))-len[j]*s/L)/(len[j]*s/L));
 if(s>.125&&r.e>old.e+1e-9)largeWorse++;if(s<=.125&&r.e<old.e-1e-9)smallBetter++;if(s<=.125&&r.e>old.e+1e-9)smallWorse++;
 if(JSON.stringify(runScoped(Q,U,s,.2,30,true,false))===JSON.stringify(old))ineligibleBitExact++;
 if(i===0)selected.push({s,old:old.e,normalized:r.e,unitBase:unitBase.e});
 }
}
return{total,maxResidualDiff,maxJointDiff,drift,largeWorse,smallBetter,smallWorse,largeBitExact,ineligibleBitExact,selected};
})();if(stats.largeBitExact!==3500||stats.ineligibleBitExact!==6000||stats.smallWorse!==0||stats.maxJointDiff>1e-10)throw Error("regression");return stats;})();console.log(JSON.stringify(result,null,2));
