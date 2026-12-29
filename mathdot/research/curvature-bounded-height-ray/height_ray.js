// Real-arithmetic safe-step model for bounded smooth analytic height ray.
// F>0 above surface, F<=0 collision. NEAR is unresolved, not a hit.
const EPS=1e-7, T=1, MAX=512, SAFETY=.9, CUT=20;
function rng(seed){let x=seed|0;return()=>{x^=x<<13;x^=x>>>17;x^=x<<5;return(x>>>0)/4294967296}}
function evalF(ray,s,deriv=false){
 let f=ray.b+ray.v*s,d=ray.v,dl=ray.v;
 for(let q of ray.q){let p=q.w*s+q.phase;f+=q.a*Math.sin(p);if(deriv){let e=q.a*q.w*Math.cos(p);d+=e;if(Math.abs(q.w)<=CUT)dl+=e}}
 return {f,d,dl}
}
function metadata(ray){
 let L=Math.abs(ray.v),Ll=Math.abs(ray.v),M=0,Ml=0,A=0,Ah=0;
 for(let q of ray.q){let a=Math.abs(q.a),w=Math.abs(q.w);A+=a;L+=a*w;M+=a*w*w;if(w<=CUT){Ll+=a*w;Ml+=a*w*w}else Ah+=a}
 return {L,Ll,M,Ml,A,Ah}
}
function lowerRoot(f,d,m){
 if(f<=0)return 0;
 if(m===0)return d<0?-f/d:Infinity;
 let r=Math.sqrt(d*d+2*m*f);
 return d>=0?(d+r)/m:2*f/(r-d)
}
function march(ray,mode){
 let {L,Ll,M,Ml,A,Ah}=metadata(ray),s=0,evals=0,cos=0,checks=0;
 if(Math.min(ray.b,ray.b+ray.v*T)-A>EPS)return {type:"clear",s:T,evals,cos,checks};
 for(let i=0;i<MAX;i++){
  let {f,d,dl}=evalF(ray,s,mode!=="first");evals++;if(mode!=="first")cos+=ray.q.length;
  if(f<=EPS)return {type:"near",s,evals,cos,checks,f};
  if(s===T)return {type:"clear",s,evals,cos,checks};
  // Both baselines and candidate share amplitude-separated first-order work.
  let fsplit=f-2*Ah,first=L===0?Infinity:f/L,split=fsplit>0?(Ll===0?Infinity:fsplit/Ll):0;
  let step=Math.max(first,split),second=0;
  if(mode!=="first")second=lowerRoot(f,d,M);
  if(mode==="hybrid")second=Math.max(second,lowerRoot(fsplit,dl,Ml));
  step=SAFETY*Math.max(step,second);
  let next=Math.min(T,s+step);
  if(next<=s)return {type:"unknown",s,evals,cos,checks};
  checks++;
  // independent sampled sanity check of every skipped open interval, not proof.
  for(let j=1;j<=4;j++){let v=evalF(ray,s+(next-s)*j/5).f;if(v< -1e-10)throw Error("negative skipped sample")}
  s=next;
 }
 return {type:"unknown",s,evals,cos,checks}
}
function make(seed,family,i){
 let r=rng(seed+1009*i),q=[],v,b;
 if(family==="tangent"){let root=.2+.6*r(),w=.8+2*r();q=[{a:-1,w,phase:Math.PI/2-w*root}];return {q,b:1,v:0,tangent:root}}
 if(family==="phase_miss"){q=[{a:.5,w:.4+.6*r(),phase:.1+.9*r()}];return {q,b:.05,v:0,knownClear:true}}
 if(family==="positive_gap"){let root=.2+.6*r(),w=.8+2*r();q=[{a:-1,w,phase:Math.PI/2-w*root}];return {q,b:1+.001,v:0,knownClear:true}}
 if(family==="near_miss"){let root=.2+.6*r(),w=.8+2*r();q=[{a:-1,w,phase:Math.PI/2-w*root}];return {q,b:1+EPS*.1,v:0,knownClear:true}}
 for(let j=0;j<6;j++){let high=j>=4&&(family==="ripple"||family==="planted");q.push({a:high?.0001+.001*r():.015+.09*r(),w:high?100+250*r():.3+10*r(),phase:Math.PI*2*r()})}
 let A=q.reduce((x,y)=>x+y.a,0);
 if(family==="planted"){let root=.1+.8*r();v=-q.reduce((x,y)=>x+Math.abs(y.a*y.w),0)-.01;b=-v*root-q.reduce((x,y)=>x+y.a*Math.sin(y.w*root+y.phase),0);return {q,b,v,root}}
 if(family==="miss"){v=(r()-.5)*.5;b=A+Math.max(0,-v)+.01+r()*.3}
 else{v=-2*A*(1+r());b=A+.01;}
 return {q,b,v}
}
// independent fine grid with an interval Lipschitz lower bound, first crossing bracket
// and explicit uncertainty for hidden roots/tangencies; only actual sign crossings
// count as root reference. Exact positive no-hit metadata handled separately.
function oracle(ray){
 if(ray.root!=null)return {kind:"cross",s:ray.root};
 if(ray.tangent!=null)return {kind:"tangent",s:ray.tangent};
 if(ray.knownClear)return {kind:"clear"};
 const n=4096,L=metadata(ray).L;let prev=evalF(ray,0).f,firstNeg=null,uncertain=false;
 if(prev<=0)throw Error("initial");
 for(let i=1;i<=n;i++){
  let s=i/n,f=evalF(ray,s).f;
  if(f<=0){firstNeg=s;break}
  if(Math.min(prev,f)<=L/(2*n))uncertain=true;
  prev=f;
 }
 if(firstNeg===null)return {kind:uncertain?"unknown":"clear"};
 let lo=firstNeg-1/n,hi=firstNeg;
 for(let j=0;j<40;j++){let mid=(lo+hi)/2;if(evalF(ray,mid).f>0)lo=mid;else hi=mid}
 return {kind:"cross",s:hi,possibleEarlierHidden:uncertain}
}
function test(){
 let out=[];
 for(let family of ["smooth","ripple","miss","tangent","near_miss","positive_gap","planted","phase_miss"])for(let seed of [73,151,313,619]){
  let agg={family,seed,n:120,cross:0,clear:0,tangent:0,unknown:0,skippedSamples:0,candidateLater:0};
  for(let mode of ["first","second","hybrid"])agg[mode]={evals:0,cos:0,near:0,clear:0,unknown:0,maxNearError:0};
  for(let i=0;i<120;i++){
   let ray=make(seed,family,i),truth=oracle(ray);agg[truth.kind]++;
   for(let mode of ["first","second","hybrid"]){
    let a=march(ray,mode),v=agg[mode];v.evals+=a.evals;v.cos+=a.cos;v[a.type]++;agg.skippedSamples+=4*a.checks;
    if(a.type==="clear"&&(truth.kind==="cross"||truth.kind==="tangent"))throw Error("false clear");
    if(a.type==="near"&&a.f>EPS)throw Error("bad near");
    if(a.type==="near"&&truth.kind==="cross"){if(a.s>truth.s+1e-10)agg.candidateLater++;v.maxNearError=Math.max(v.maxNearError,truth.s-a.s)}
    if(a.type==="near"&&truth.kind==="tangent"){if(a.s>truth.s+1e-10)throw Error("tangent overshoot");v.maxNearError=Math.max(v.maxNearError,truth.s-a.s)}
   }
  }
  out.push(agg)
 }
 return out
}
console.log(JSON.stringify(test(),null,2));
