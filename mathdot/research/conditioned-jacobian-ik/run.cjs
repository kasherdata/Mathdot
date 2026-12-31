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
function candidate(P,T,lim,method){P=clone(P);for(let i=0;i<P.length-1;i++){
 let h=sub(P.at(-1),P[i]),t=sub(T,P[i]),c=cross(h,t),l=norm(c);
 if(norm(h)<1e-12||norm(sub(P[i+1],P[i]))<1e-12||l<=1e-14*norm(h)*norm(t))continue;
 let theta=Math.min(method==="ccd"?Math.atan2(l,dot(h,t)):l/sq(h),lim), old=error(P,T);
 for(let trial=0;trial<12;trial++,theta*=.5){let Q=clone(P);apply(Q,i,unit(c),theta);if(error(Q,T)<old){P=Q;break}}
}return P}
function fromTo(a,b,n){let c=cross(a,b),l=norm(c),d=dot(a,b);if(l<=1e-14*norm(a)*norm(b)){
 if(d>=0)return{axis:[1,0,0],theta:0};
 let k=sub(n,mul(unit(a),dot(n,unit(a))));if(norm(k)<1e-12)return null;return{axis:unit(k),theta:pi}
}return{axis:mul(c,1/l),theta:Math.atan2(l,d)}}
function escape(P,T,lim,pole){
 if(!pole)return null;
 let best=null,old=error(P,T),maxn=P.length-1;
 for(let i=0;i<maxn-1;i++)for(let j=i+1;j<maxn;j++){
 let A=P[i],B=P[j],R=sub(T,A),u=sub(B,A),v=sub(P.at(-1),B),a=norm(u),b=norm(v),r=norm(R);
 if(Math.min(a,b,r)<=1e-12||r<=Math.abs(a-b)||r>=a+b)continue;
 let axis=unit(R),perp=sub(pole,mul(axis,dot(axis,pole)));if(norm(perp)<1e-12)continue;
 let p=unit(perp), n=unit(cross(axis,p)),along=(a*a-b*b+r*r)/(2*r);
 let height=Math.sqrt(Math.max(0,(a+b+r)*(a+b-r)*(r+a-b)*(r-a+b)))/(2*r);
 let u2=add(mul(axis,along),mul(p,height)),v2=sub(R,u2);
 let R1=fromTo(u,u2,n);if(!R1)continue;
 let R2=fromTo(rot(v,R1.axis,R1.theta),v2,n);if(!R2)continue;
 let frac=Math.min(1,lim/Math.max(R1.theta,R2.theta)), R2local=rot(R2.axis,R1.axis,-R1.theta);
 for(let t=0;t<12;t++,frac*=.5){
  let Q=clone(P);apply(Q,i,R1.axis,R1.theta*frac);
  apply(Q,j,rot(R2local,R1.axis,R1.theta*frac),R2.theta*frac);
  let e=error(Q,T);if(e<old-1e-15&&(!best||e<best.e))best={P:Q,e,i,j,maxAngle:Math.max(R1.theta,R2.theta)*frac};
  if(e<old-1e-15)break;
 }
 }
 return best
}
function solve(P,T,lim,iters,method,pole){
 let L=0;for(let i=0;i<P.length-1;i++)L+=norm(sub(P[i+1],P[i]));let base=P[0];
 if(!(L>0))throw Error("length");
 let U=P.map(x=>mul(sub(x,base),1/L)),V=mul(sub(T,base),1/L),Q=clone(P),escapes=0,steps=0;
 for(let k=0;k<iters;k++){steps++;
 if(method==="source"){Q=source(Q,T,lim);if(error(Q,T)<=L*L*1e-16)break;continue}
 let old=error(U,V),C=candidate(U,V,lim,method==="ccd"?"ccd":"jacobian");
 if(method==="hybrid"&&error(C,V)>=old-Math.max(1e-15,old*1e-8)){
 let a=escape(U,V,lim,pole);if(a&&a.e<error(C,V)){C=a.P;escapes++;}
 }
 U=C;if(error(U,V)<=1e-16)break;
 }
 if(method!=="source")Q=U.map(x=>add(base,mul(x,L)));
 return {P:Q,e:norm(sub(Q.at(-1),T))/L,escapes,steps}
}

const results=(()=>{const out={scale:(()=>{
function line(n,L=1){return Array.from({length:n+1},(_,i)=>[i*L/n,0,0])}
let witnesses=[];
for(let n of [2,4,8])for(let L of [.001,.01,.1,1,10,100])for(let [name,T]of [["ordinary",[.7,.2,0]],["straight-inward",[.7,0,0]],["unreachable",[1.2,0,0]]]){
 let P=line(n,L),target=mul(T,L), row={n,L,name};for(let m of ["source","normalized","ccd","hybrid"])row[m]=solve(P,target,.2,30,m,[0,1,0]).e;witnesses.push(row)
}
return witnesses;
})(),holdout:(()=>{
let rng=719203;function rand(){rng=(Math.imul(rng,1664525)+1013904223)>>>0;return rng/4294967296}function rv(){return unit([rand()-.5,rand()-.5,rand()-.5])}
let stats={},worst=[],maxLengthDrift=0,scaleDrift=0;
for(let f of ["reachable","unreachable","near-straight","near-folded","no-pole","root-zero"]){
 let row={n:120,source:0,normalized:0,ccd:0,hybrid:0,guarded:0,worse:0,better:0,escape:0,guardWorse:0,hybridWorseNormalized:0,sourceSolved:0,hybridSolved:0,guardSolved:0};
 for(let t=0;t<120;t++){
 let n=2+(t%7),P=[[0,0,0]],lengths=Array.from({length:n},()=>.25+rand());let L=lengths.reduce((s,x)=>s+x,0);
 for(let i=0;i<n;i++){let d=f==="near-straight"?unit([1,1e-9*(rand()-.5),1e-9*(rand()-.5)]):f==="near-folded"?[i%2?1:-1,0,0]:rv();P.push(add(P.at(-1),mul(d,lengths[i])))}
 let T=[0,0,0];if(f==="reachable"||f==="no-pole")for(let l of lengths)T=add(T,mul(rv(),l));else if(f==="unreachable")T=mul(rv(),1.2*L);else if(f==="near-straight")T=[.7*L,0,0];else if(f==="near-folded")T=[.4*L,0,0];
 let scale=[.01,.1,1,10,100][t%5];P=P.map(v=>mul(v,scale));T=mul(T,scale);let pole=f==="no-pole"?null:rv();
 let s=solve(P,T,.2,30,"source",pole),nrm=solve(P,T,.2,30,"normalized",pole),ccd=solve(P,T,.2,30,"ccd",pole),h=solve(P,T,.2,30,"hybrid",pole);
 let g=h.e<s.e-1e-12?h:s;
 row.source+=s.e;row.normalized+=nrm.e;row.ccd+=ccd.e;row.hybrid+=h.e;row.guarded+=g.e;row.escape+=h.escapes;
 row.sourceSolved+=s.e<1e-4;row.hybridSolved+=h.e<1e-4;row.guardSolved+=g.e<1e-4;
 if(h.e>s.e+1e-9){row.worse++;worst.push({family:f,t,n,scale,source:s.e,hybrid:h.e})}
 if(h.e<s.e-1e-9)row.better++;if(g.e>s.e+1e-12)row.guardWorse++;if(h.e>nrm.e+1e-9)row.hybridWorseNormalized++;
 for(let i=0;i<n;i++)maxLengthDrift=Math.max(maxLengthDrift,Math.abs(norm(sub(h.P[i+1],h.P[i]))-lengths[i]*scale)/(lengths[i]*scale));
 let h2=solve(P.map(v=>mul(v,17)),mul(T,17),.2,30,"hybrid",pole);scaleDrift=Math.max(scaleDrift,Math.abs(h.e-h2.e));
 }
 for(let k of ["source","normalized","ccd","hybrid","guarded"])row[k]/=row.n;stats[f]=row;
}
return{stats,worst:worst.sort((a,b)=>(b.hybrid-b.source)-(a.hybrid-a.source)).slice(0,8),maxLengthDrift,scaleDrift}
})(),temporal:(()=>{
const maxJoint=(A,B)=>Math.max(...A.slice(1).map((v,i)=>angle(sub(v,A[i]),sub(B[i+1],B[i]))));
let P=Array.from({length:5},(_,i)=>[i/4,0,0]),pole=[0,1,0],out={};
for(let mode of ["reset","warm"])for(let name of ["source","normalized","ccd","hybrid"]){
 let prev=null,prevStart=P,maxJump=0,err=0,meanJump=0,signFlip=0,lastSign=0;
 for(let i=0;i<81;i++){
 let T=[.7,1e-6*Math.sin(i*.25),0],Q=solve(mode==="warm"?prevStart:P,T,.2,30,name,pole);
 if(prev){let j=maxJoint(prev,Q.P);maxJump=Math.max(maxJump,j);meanJump+=j}
 let sign=Math.sign(Q.P[1][1]);if(lastSign&&sign&&lastSign!==sign)signFlip++;if(sign)lastSign=sign;
 err+=Q.e;prev=Q.P;prevStart=Q.P;
 }
 out[mode+"-"+name]={maxJump,meanJump:meanJump/80,meanErr:err/81,signFlip}
}
return out;})(),negatives:(()=>{
let P=[[0,0,0],[.5,0,0],[1,0,0]],T=[.6,0,0],lim=.2;
let cases={noPole:solve(P,T,lim,30,"hybrid",null).e,parallelPole:solve(P,T,lim,30,"hybrid",[1,0,0]).e,oppositePole:solve(P,T,lim,30,"hybrid",[0,-1,0]).P,oppositeTarget:solve(P,[-.6,0,0],lim,30,"hybrid",[0,1,0]),nearRoot:solve(P,[0,0,0],lim,30,"hybrid",[0,1,0]).e};
return cases;})()};if(out.holdout.maxLengthDrift>1e-10||out.holdout.scaleDrift>1e-10||Object.values(out.holdout.stats).some(x=>x.guardWorse)||out.temporal["reset-hybrid"].signFlip!==0||out.negatives.noPole!==.4||out.negatives.nearRoot!==1)throw Error("unexpected outcome");return out;})();
console.log(JSON.stringify(results,null,2));
