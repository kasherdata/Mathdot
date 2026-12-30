
function run(){
const phi=x=>x===0?1:-Math.expm1(-x)/x;
function native(d,s){let kept=1,g=s,v=s,p=s*(s+1)*.5;if(d>.0001){kept=Math.pow(1-d,s);g=(1-kept)/d;v=(1-d)*g;p=(s-v)/d}return {kept,g,v,p,c:p>0?g/p:0}}
function stable(d,s){if(s===0)return {kept:1,g:0,v:0,p:0,c:0,route:"zeroStep"};if(s===1)return {kept:1-d,g:1,v:1-d,p:1,c:1,route:"unitStep"};if(d===0)return {kept:1,g:s,v:s,p:s*(s+1)*.5,c:2/(s+1),route:"zeroDrag"};if(d===1)return {kept:0,g:1,v:0,p:s,c:1/s,route:"fullDrag"};
 let L=-Math.log1p(-d),kept=Math.exp(-s*L),gs=(L/d)*phi(s*L),vs=(1-d)*gs,ps,route;
 if(d*(s+1)<.01){let term=(s+1)/2;ps=term;for(let n=2;n<8;n++){term*=(-d)*(s+1-n)/(n+1);ps+=term}route="series";}
 else {ps=(1-vs)/d;route="direct";}
 return {kept,g:s*gs,v:s*vs,p:s*ps,c:gs/ps,route};
}
function compat(d,s){return d<=.0001?native(d,s):stable(d,s)}
function ref(d,s){if(s===0||d===0||d===1)return stable(d,s);let L=-Math.log1p(-d),A=(s+1)*L,sc=1/Math.max(1,A),U=Math.min(1/sc,60),M=8192,sum=0;
 for(let j=0;j<=M;j++){let w=U*j/M,u=w*sc,a=1-u,val=Math.exp(-A*u)*a*phi(L*a);sum+=(j===0||j===M?1:j%2?4:2)*val;}
 let gs=(L/d)*phi(s*L),ps=(s+1)*(L/d)**2*sc*U/(3*M)*sum;return {kept:Math.exp(-s*L),g:s*gs,v:s*(1-d)*gs,p:s*ps,c:gs/ps}
}
let rows=[],bad=0,maxStable=0,nonfinite=0;
const drags=[0,1e-12,1e-8,1e-6,.000099999,.0001,.000100001,.0002,.001,.01,.05,.1,.3,.6,.9,.99,1-1e-8,1-1e-15,1]; const dragF32=[...new Set(drags.map(Math.fround))];
const steps=[0,1e-16,1e-12,1e-9,1e-6,.0001,.01,.1,.375,.5,1,2,4,16,60,600,3600];
for(let d of [...new Set([...drags,...dragF32])])for(let s of steps){let a=native(d,s),b=stable(d,s),c=compat(d,s),r=ref(d,s),metrics={};for(let k of ["kept","g","v","p","c"]){let den=Math.max(1e-280,Math.abs(r[k])),ea=Math.abs(a[k]-r[k])/den,eb=Math.abs(b[k]-r[k])/den;metrics[k]={naive:ea,stable:eb};if(Number.isFinite(eb))maxStable=Math.max(maxStable,eb);else nonfinite++;if(k!=="kept"&&Math.abs(r[k])>1e-200&&eb>5e-8)bad++;}
 rows.push({d,s,a,b,c,r,metrics});
}
 // Exact integer recurrence control, excludes projection/collision; reference fractional series is separate mathematical extension.
 let int={n:0,max:0};
 for(let d of [0,.0001,.003,.1,.7,1])for(let s of [1,2,4,16,60,600]){
 let v=.2,p=0,b=.035;for(let i=0;i<s;i++){v=(1-d)*v+b;p+=v}let c=stable(d,s),q=.2*c.kept+b*c.g,x=.2*c.v+b*c.p;int.max=Math.max(int.max,Math.abs(q-v),Math.abs(x-p));int.n++;
 }
 const len=x=>Math.hypot(...x),norm=x=>x.map(v=>v/len(x)),sub=(a,b)=>a.map((v,i)=>v-b[i]),add=(a,b)=>a.map((v,i)=>v+b[i]),mul=(a,k)=>a.map(v=>v*k),dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0),angle=(a,b)=>Math.atan2(len(sub(a,mul(b,dot(a,b)))),dot(a,b))*180/Math.PI;
 function simulate(d,fps,formula,precision="f64",duration=12){let tail=[.98,.2,0];tail=norm(tail);let vel=[.018,-.01,.012],states=[],s=60/fps,c=formula(d,s),round=precision==="f32"?Math.fround:x=>x;
  const vec=x=>x.map(round);
  for(let i=0;i<Math.round(duration*fps);i++){let t=i/fps,push=vec([.00045,.00022*Math.cos(2.1*t),.00035*Math.sin(2.1*t)-.0002]),free=vec(add(add(tail,mul(vel,c.v)),mul(push,c.p))),nv=vec(add(mul(vel,c.kept),mul(push,c.g))),next=vec(norm(free));vel=vec(add(nv,mul(sub(next,free),c.c)));tail=next;if((i+1)%fps===0)states.push(tail.slice())}
  return {tail,vel,states};
 }
 let motion=[];for(let d of [0,.00009999,.0001,.00010001,.005,.05,.3,.9].map(Math.fround))for(let fps of [30,60,160,1000])for(let precision of ["f64","f32"]){let a=simulate(d,fps,native,precision),b=simulate(d,fps,stable,precision),r=simulate(d,60,stable,precision),max=Math.max(...a.states.map((v,i)=>angle(norm(v),norm(b.states[i])))),maxRate=Math.max(...b.states.map((v,i)=>angle(norm(v),norm(r.states[i]))));motion.push({d,fps,precision,maxAngleNativeVsStable:max,maxAngleVsStable60:maxRate,finalNativeVsStable:angle(norm(a.tail),norm(b.tail)),speedNative:len(a.vel),speedStable:len(b.vel)})}
 let seed=192367;const rng=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296),cache=[];
 for(let mode of ["same","piecewise","alternating","curve"]){let seq=Array.from({length:512},(_,i)=>mode==="same"?.4:mode==="piecewise"?.1*Math.floor(i/64):mode==="alternating"?(i%2?.2:.4):Math.fround(.05+.75*i/511));let last=NaN,count=0,seen=new Set();for(let d of seq){if(d!==last){count++;last=d}seen.add(d)}
 cache.push({mode,joints:seq.length,lastCacheCoefficients:count,distinctMapCoefficients:seen.size});
 }
 let summary={negativeNativeP:rows.filter(r=>r.a.p<0).length,zeroNativeG:rows.filter(r=>r.s>0&&r.a.g===0).length,maxNativeP:Math.max(...rows.map(r=>r.metrics.p.naive)),maxPracticalNativeP:Math.max(...rows.filter(r=>r.s>=.01&&r.s<=4).map(r=>r.metrics.p.naive)),maxPracticalStableP:Math.max(...rows.filter(r=>r.s>=.01&&r.s<=4).map(r=>r.metrics.p.stable)),compatNegativeP:rows.filter(r=>r.c.p<0).length,compatLowDragChanges:rows.filter(r=>r.d<=.0001&&Object.keys(r.a).some(k=>r.a[k]!==r.c[k])).length};return {rows,bad,maxStable,nonfinite,int,motion,cache,summary};
}
const result=run();if(result.bad||result.nonfinite||result.summary.compatNegativeP||result.summary.compatLowDragChanges)throw Error("unexpected stable or compatibility discrepancy");console.log(JSON.stringify(result,null,2));
