function run(){
 let seed=0x1d8fe117;
 const u=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const mix=(a,b,p)=>a+(b-a)*p,m3=(a,b,p)=>a.map((x,i)=>mix(x,b[i],p)),v3=()=>[u(),u(),u()];
 const add=(a,b)=>a.map((x,i)=>x+b[i]),mul=(a,f)=>a.map(x=>x*f);
 const f0=(a,m,s)=>m3([.16*s*s,.16*s*s,.16*s*s],a,m);
 const f90=(f,m)=>Math.max(m,Math.min(1,16.5*f.reduce((s,x)=>s+x,0)));
 const unit=v=>mul(v,1/Math.hypot(...v)),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
 function scalar(nv,nl,nh,r){
   const a=r*r,a2=a*a,z=nh*nh*(a2-1)+1,D=a2/(Math.PI*z*z),G=.5/Math.max(1e-4,mix(2*nl*nv,nl+nv,a));
   return [nl/Math.PI,nl*D*G];
 }
 function shade(a,m,s,t,d,b){
   const F=f0(a,m,s),f=f90(F,m);
   return add(mul(a,(1-m)*d),mul(m3(F,[f,f,f],t),b));
 }
 let n=0,max=0,old2=0,err2=0,oldgt=0,dark=0,endpoint=0,constant=0,negative={nonfinite:0,range:0,roughness:0,marker:0,ambiguous:0};
 function gate(p,a,b,m0,m1,s0,s1,r0,r1,marker){
   if(![p,...a,...b,m0,m1,s0,s1,r0,r1,marker].every(Number.isFinite))return "nonfinite";
   if(marker!==1)return "marker";
   if(![p,...a,...b,m0,m1,s0,s1,r0,r1].every(x=>x>=0&&x<=1))return "range";
   if(r0!==r1)return "ambiguous";
   if(r0<.2)return "roughness";
   return "accept";
 }
 for(let i=0;i<20000;i++){
   let a=v3(),b=v3(),m0=u(),m1=u(),s0=u(),s1=u(),r=.2+.8*u(),p=u();
   if(i%10===0){p=i%20===0?0:1;endpoint++}
   else if(i%10===1){b=a.slice();m1=m0;s1=s0;constant++}
   else if(i%10===2){a=mul(a,.03);b=mul(b,.03);s0*=.2;s1*=.2;dark++}
   if(gate(p,a,b,m0,m1,s0,s1,r,r,1)!=="accept")throw Error("valid refused");
   const v=unit([2*u()-1,2*u()-1,.01+u()]),l=unit([2*u()-1,2*u()-1,.01+u()]),h=unit(add(v,l)),t=(1-Math.max(0,Math.min(1,dot(l,h))))**5,[d,e]=scalar(v[2],l[2],h[2],r);
   const ref=m3(shade(a,m0,s0,t,d,e),shade(b,m1,s1,t,d,e),p);
   const old=shade(m3(a,b,p),mix(m0,m1,p),mix(s0,s1,p),t,d,e);
   const E0=f0(a,m0,s0),E1=f0(b,m1,s1),F=m3(E0,E1,p),f=mix(f90(E0,m0),f90(E1,m1),p),C=m3(mul(a,1-m0),mul(b,1-m1),p);
   const got=add(mul(C,d),mul(m3(F,[f,f,f],t),e));
   for(let k=0;k<3;k++){let error=(got[k]-ref[k])/(1+Math.abs(ref[k])),oldE=(old[k]-ref[k])/(1+Math.abs(ref[k]));max=Math.max(max,Math.abs(error));err2+=error*error;old2+=oldE*oldE;n++;if(Math.abs(oldE)>.003)oldgt++}
 }
 for(let i=0;i<1000;i++){
   let cases=[[NaN,[.1,.2,.3],[.1,.2,.3],0,1,.5,.5,.4,.4,1],[.5,[.1,.2,Infinity],[.1,.2,.3],0,1,.5,.5,.4,.4,1],[1.01,[.1,.2,.3],[.1,.2,.3],0,1,.5,.5,.4,.4,1],[.5,[.1,.2,.3],[.1,.2,.3],0,1,.5,.5,.1,.1,1],[.5,[.1,.2,.3],[.1,.2,.3],0,1,.5,.5,.4,.4,0],[.5,[.1,.2,.3],[.1,.2,.3],0,1,.5,.5,.4,.5,1]];
   for(let c of cases){let g=gate(...c);if(g==="accept")throw Error("invalid accepted");negative[g]++}
 }
 return {seed:"0x1d8fe117",cases:n/3,channels:n,endpoint,constant,dark,negative,max_candidate_normalized_error:max,rmse_candidate:Math.sqrt(err2/n),rmse_ordinary:Math.sqrt(old2/n),ordinary_channels_gt_normalized_point003:oldgt,scope:"ideal direct-only common-lobe algebra; scalar D/G shared surrogate, no GPU/native-half or engine speed claim"}
}
console.log(JSON.stringify(run(),null,2));
