// Standalone research-only model. No engine changes.
// Godot-inspired linear quaternion reduction versus conservative geodesic chord bound.
// Node.js: node run.cjs. Models unit orientation (not quaternion component norm or skeletal end effector).
const PI=Math.PI, TOL=.01, GAP=256, MAX_TURN=PI*170/180, CMP=1e-5;
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.hypot(...a),scale=(a,k)=>a.map(v=>v*k),add=(a,b)=>a.map((v,i)=>v+b[i]),sub=(a,b)=>a.map((v,i)=>v-b[i]),normalize=a=>scale(a,1/norm(a)),clamp=(x,l,h)=>Math.max(l,Math.min(h,x));
const qaxis=(ax,a)=>{let z=Math.sin(a/2);return [ax[0]*z,ax[1]*z,ax[2]*z,Math.cos(a/2)]};
const mul=(a,b)=>[a[3]*b[0]+a[0]*b[3]+a[1]*b[2]-a[2]*b[1],a[3]*b[1]-a[0]*b[2]+a[1]*b[3]+a[2]*b[0],a[3]*b[2]+a[0]*b[1]-a[1]*b[0]+a[2]*b[3],a[3]*b[3]-a[0]*b[0]-a[1]*b[1]-a[2]*b[2]];
const angle=(a,b)=>4*Math.asin(clamp(Math.min(norm(sub(normalize(a),normalize(b))),norm(add(normalize(a),normalize(b))))/2,0,1));
const theta=(a,b)=>angle(a,b)/2;
function ideal(a,b,t){
 let d=dot(a,b);if(d<0){b=scale(b,-1);d=-d}
 // Stable great-circle coefficients except exactly coincident endpoints.
 const th=theta(a,b);
 if(th<1e-12)return normalize(add(scale(a,1-t),scale(b,t)));
 const sn=Math.sin(th);return normalize(add(scale(a,Math.sin((1-t)*th)/sn),scale(b,Math.sin(t*th)/sn)));
}
function actual(a,b,t){if(dot(a,b)<0)b=scale(b,-1);if(1-clamp(dot(a,b),-1,1)<=CMP)return normalize(add(scale(a,1-t),scale(b,t)));return ideal(a,b,t)}
function lerp_margin(th){ // normalized linear fallback's orientation deviation from ideal slerp
 if(1-Math.cos(th)>CMP)return 0;
 return Math.max(th-Math.sin(th),2*Math.tan(th/2)-th,0)+1e-12;
}
function baseline(T,Q,tol){
 const keep=[0];let work=0,from=0;
 while(from<Q.length-1){let to=from+1;
  while(to<Q.length-1&&to-from<GAP){let valid=angle(Q[from],Q[to+1])<MAX_TURN;
   for(let i=from+1;i<=to&&valid;i++){work++;let w=(T[i]-T[from])/(T[to+1]-T[from]);valid=angle(actual(Q[from],Q[to+1],w),Q[i])<=tol}
   if(!valid)break;to++;
  }keep.push(to);from=to;
 }
 return {keep,work};
}
function span_bound(T,Q,a,b,tol){
 if(b===a+1)return {ok:true,bound:0,work:0,split:a};
 const th=theta(Q[a],Q[b]),span=T[b]-T[a];
 if(!(2*th<MAX_TURN&&span>0))return {ok:false,bound:Infinity,work:0,split:Math.floor((a+b)/2)};
 let worst=0,worstj=a,work=0,ca=Q[a];
 for(let j=a;j<b;j++){
  const h=T[j+1]-T[j],src0=Q[j],src1=dot(Q[j],Q[j+1])<0?scale(Q[j+1],-1):Q[j+1];
  // Shortest-arc tie is intentionally not certified.
  if(Math.abs(dot(src0,src1))<1e-8)return {ok:false,bound:Infinity,work,split:clamp(j+1,a+1,b-1)};
  const cb=ideal(Q[a],Q[b],(T[j+1]-T[a])/span);work++;
  const sign=dot(src0,ca)<0?-1:1;
  const E=Math.max(norm(sub(src0,scale(ca,sign))),norm(sub(src1,scale(cb,sign))));
  const o=theta(src0,src1),c=th*h/span;
  const A=Math.min(o*o,c*c)/8,C=Math.abs(o*o-c*c)/8;
  const F=A<1?(E+C)/(1-A):Infinity;
  const bound=(F>=Math.SQRT2?PI:4*Math.asin(clamp(F/2,0,1)))+lerp_margin(o)+lerp_margin(th)+2e-10;
  if(bound>worst){worst=bound;worstj=j;}
  ca=cb;
 }
 return {ok:worst<=tol,bound:worst,work,split:clamp(worstj+1,a+1,b-1)};
}
function bounded(T,Q,tol,plain=true){
 if(!plain)return {keep:T.map((_,i)=>i),bound:0,work:0,refused:true};
 let keep=[0],work=0,maxBound=0;
 function solve(a,b){if(b<=a+1){keep.push(b);return}
  const r=span_bound(T,Q,a,b,tol);work+=r.work;
  if(r.ok){keep.push(b);maxBound=Math.max(maxBound,r.bound)}
  else{const m=r.split;solve(a,m);solve(m,b)}
 }
 for(let a=0;a<Q.length-1;){let b=Math.min(a+GAP,Q.length-1);solve(a,b);a=b}
 return {keep,work,bound:maxBound,refused:false};
}
function scoped(T,Q,tol,meta){
 const reason=(!Array.isArray(T)||!Array.isArray(Q)||T.length!==Q.length||T.length<2||
  !Number.isFinite(tol)||tol<=0||T.some((v,i)=>!Number.isFinite(v)||(i>0&&v<=T[i-1]))||
  Q.some(q=>!Array.isArray(q)||q.length!==4||q.some(v=>!Number.isFinite(v))||Math.abs(norm(q)-1)>1e-9))?'invalid_keys':
  (!meta||meta.interpolation!=='linear'||meta.compressed)?'unsupported_interpolation':
  (!Array.isArray(meta.transitions)||meta.transitions.length!==T.length||meta.transitions.some(x=>x!==1))?'nonunit_transition':
  (!Number.isFinite(meta.length)||meta.length<=0||T[0]<0||T[T.length-1]>meta.length)?'invalid_clip_range':
  (meta.loopWrap&&(meta.loopMode!=='linear'||T[T.length-1]===meta.length))?'unverified_loop_endpoint':
  '';
 if(reason)return {keep:Array.isArray(T)?T.map((_,i)=>i):[],bound:0,work:0,refused:true,reason};
 return bounded(T,Q,tol,true);
}
function sample_error(T,Q,keep,loop){
 let max=0,rms=0,n=0,k=0;
 function reduced(t){
  if(t<T[0]&&loop)return actual(Q[keep[keep.length-1]],Q[keep[0]],(t-(T[T.length-1]-1))/(T[0]-(T[T.length-1]-1)));
  if(t>T[T.length-1]&&loop)return actual(Q[keep[keep.length-1]],Q[keep[0]],(t-T[T.length-1])/(T[0]+1-T[T.length-1]));
  while(k+1<keep.length-1&&t>T[keep[k+1]])k++;
  let i=keep[k],j=keep[k+1];return actual(Q[i],Q[j],clamp((t-T[i])/(T[j]-T[i]),0,1));
 }
 const measure=(p,t)=>{const e=angle(p,reduced(t));max=Math.max(max,e);rms+=e*e;n++};
 if(loop&&T[0]>0){for(let s=0;s<8;s++){let t=T[0]*s/8;measure(actual(Q[Q.length-1],Q[0],(t-(T[T.length-1]-1))/(T[0]-(T[T.length-1]-1))),t)}}
 for(let i=0;i<T.length-1;i++)for(let z=0;z<16;z++){let t=z/16;measure(actual(Q[i],Q[i+1],t),T[i]+(T[i+1]-T[i])*t)}
 measure(Q[Q.length-1],T[T.length-1]);
 if(loop&&T[T.length-1]<1){for(let z=1;z<=8;z++){let t=T[T.length-1]+(1-T[T.length-1])*z/8;measure(actual(Q[Q.length-1],Q[0],(t-T[T.length-1])/(T[0]+1-T[T.length-1])),t)}}
 return {max,rms:Math.sqrt(rms/n),sum2:rms,n};
}
function RNG(seed){let x=seed>>>0||1;return ()=>{x^=x<<13;x^=x>>>17;x^=x<<5;return (x>>>0)/4294967296}}
const families=['constant_sweep','smooth_multiaxis','loop_offsets','sign_flip_sweep','small_motion','abrupt_motion','sparse_curvature','sparse_random'];
function fixture(family,seed){
 const rnd=RNG(seed+7919*(families.indexOf(family)+1)),rate=[24,30,60,120][Math.floor(rnd()*4)];
 let count=2+rate*(1+Math.floor(rnd()*3)),T=[],Q=[],loop=family==='loop_offsets';
 if(family==='sparse_curvature'){
  let a=15+rnd()*25,b=125+rnd()*15,L=145+rnd()*23,e=.0085+rnd()*.00145;if(b>=L-3)b=L-3;
  T=[0,a/L,b/L,1]; Q=[0,a,b,L].map((v,i)=>normalize(add(scale(qaxis([0,0,1],v*PI/180),(i===1||i===2)?Math.cos(e/2):1),[(i===1||i===2)?Math.sin(e/2):0,0,0,0])));
  return {T,Q,loop:false};
 }
 if(family==='sparse_random')count=5+Math.floor(rnd()*10);
 const phases=[rnd()*2*PI,rnd()*2*PI,rnd()*2*PI],f1=1+rnd()*2,f2=.5+rnd()*2,f3=.5+rnd()*3,
 amp1=.3+rnd()*1.4,amp2=.05+rnd()*.9,amp3=.05+rnd()*.4,
 turns=.25+rnd()*2.5;
 let first=loop?.04+rnd()*.08:0,last=loop?.88+rnd()*.08:1;
 for(let i=0;i<count;i++){
  let t=i===0?first:i===count-1?last:first+(last-first)*(i+(rnd()-.5)*.55)/(count-1);T.push(t);
  let v;
  switch(family){
   case 'constant_sweep': case 'sign_flip_sweep':
    v=qaxis([0,0,1],2*PI*turns*t);if(family==='sign_flip_sweep'&&rnd()<.5)v=scale(v,-1);break;
   case 'small_motion':
    v=mul(qaxis([1,0,0],.0015*Math.sin(2*PI*f1*t+phases[0])),qaxis([0,1,0],.002*Math.sin(2*PI*f2*t+phases[1])));break;
   case 'abrupt_motion':
    v=qaxis([0,1,0],Math.floor(t*7)*.45 + .1*Math.sin(2*PI*f1*t));break;
   default:
    const a=amp1*Math.sin(2*PI*f1*t+phases[0]),b=amp2*Math.sin(2*PI*f2*t+phases[1]),c=amp3*Math.cos(2*PI*f3*t+phases[2]);
    v=mul(mul(qaxis([0,1,0],a),qaxis([1,0,0],b)),qaxis([0,0,1],c));
  }Q.push(normalize(v));
 }
 return {T,Q,loop};
}
function run(){
 let results=[],violations=0,seamCases=0,seamViolations=0;
 for(let family of families){let m={family,cases:0,originalKeys:0,baseKeys:0,boundedKeys:0,baseWork:0,boundedWork:0,baseMax:0,boundedMax:0,maxBound:0,baseAbove:0,boundedAbove:0,boundViolations:0,baseSq:0,boundedSq:0,samples:0};
  for(let seed=101;seed<=124;seed++){
   const {T,Q,loop}=fixture(family,seed);
   let old=baseline(T,Q,TOL),safe=scoped(T,Q,TOL,{interpolation:'linear',transitions:T.map(()=>1),length:1,loopWrap:loop,loopMode:'linear'});
   if(safe.refused)violations++;
   if(loop){seamCases++;if(safe.keep[0]!==0||safe.keep[safe.keep.length-1]!==T.length-1)seamViolations++;}
   let e0=sample_error(T,Q,old.keep,loop),e1=sample_error(T,Q,safe.keep,loop);
   m.cases++;m.originalKeys+=Q.length;m.baseKeys+=old.keep.length;m.boundedKeys+=safe.keep.length;m.baseWork+=old.work;m.boundedWork+=safe.work;
   m.baseMax=Math.max(m.baseMax,e0.max);m.boundedMax=Math.max(m.boundedMax,e1.max);m.maxBound=Math.max(m.maxBound,safe.bound);
   m.baseAbove+=e0.max>TOL+1e-8;m.boundedAbove+=e1.max>TOL+1e-8;m.boundViolations+=e1.max>safe.bound+1e-8;
   m.baseSq+=e0.sum2;m.boundedSq+=e1.sum2;m.samples+=e0.n;
  }violations+=m.boundedAbove+m.boundViolations;m.baseRMS=Math.sqrt(m.baseSq/m.samples);m.boundedRMS=Math.sqrt(m.boundedSq/m.samples);delete m.baseSq;delete m.boundedSq;results.push(m);
 }
 const a=[0,29,139,168],T=a.map(x=>x/168),err=.0098,Q=a.map((v,i)=>normalize(add(scale(qaxis([0,0,1],v*PI/180),(i===1||i===2)?Math.cos(err/2):1),[(i===1||i===2)?Math.sin(err/2):0,0,0,0]))),b=baseline(T,Q,TOL),s=bounded(T,Q,TOL);
 const witness={T,Q,base:b,bounded:s,baseActual:sample_error(T,Q,b.keep,false),boundedActual:sample_error(T,Q,s.keep,false),wholeSpanBound:span_bound(T,Q,0,3,TOL)};
 const meta={interpolation:'linear',transitions:[1,1,1,1],length:1,loopWrap:false,loopMode:'linear'};
 const negativeCases=[
  ['eased',T,Q,{...meta,transitions:[2,1,1,1]}],
  ['cubic',T,Q,{...meta,interpolation:'cubic'}],
  ['nearest',T,Q,{...meta,interpolation:'nearest'}],
  ['compressed',T,Q,{...meta,compressed:true}],
  ['loop_end',T,Q,{...meta,loopWrap:true}],
  ['pingpong',T,Q,{...meta,loopWrap:true,loopMode:'pingpong'}],
  ['duplicate_time',[0,.4,.4,1],Q,meta],
  ['out_of_length',T,Q,{...meta,length:.9}],
  ['nonunit_quaternion',T,Q.map((q,i)=>i===1?scale(q,.5):q),meta]
 ];
 let negatives=negativeCases.map(([name,t,q,m])=>{let got=scoped(t,q,TOL,m);if(!got.refused||got.keep.length!==t.length)violations++;return {name,refused:got.refused,reason:got.reason,retainedKeys:got.keep.length}});
 violations+=seamViolations;
 // Additional independent-seed span checks, including spans refused by the tolerance.
 let spanCheck={cases:0,samples:0,boundViolations:0,maxObservedExcess:0};
 for(let i=0;i<120;i++){
  const f=fixture(i%2?'smooth_multiaxis':'sparse_random',5001+i),r=RNG(7301+i);
  const a=Math.floor(r()*(f.T.length-2)),b=Math.min(f.T.length-1,a+2+Math.floor(r()*Math.min(15,f.T.length-a-1)));
  const cert=span_bound(f.T,f.Q,a,b,TOL);if(!Number.isFinite(cert.bound))continue;
  spanCheck.cases++;
  const E=sample_error(f.T.slice(a,b+1),f.Q.slice(a,b+1),[0,b-a],false);
  spanCheck.samples+=E.n;spanCheck.maxObservedExcess=Math.max(spanCheck.maxObservedExcess,E.max-cert.bound);
  if(E.max>cert.bound+1e-8)spanCheck.boundViolations++;
 }
 violations+=spanCheck.boundViolations;
 return {tolerance:TOL,results,witness,negativeControls:negatives,seamCases,seamViolations,spanCheck,violations};
}

const report=run();
console.log(JSON.stringify(report,null,2));
if(report.violations)process.exitCode=1;
