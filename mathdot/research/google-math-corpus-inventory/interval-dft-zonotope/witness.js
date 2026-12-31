// Original offline interval DFT amplitude/phase witness; Node.js, no external deps.
const TAU=2*Math.PI,dot=(a,b)=>a[0]*b[0]+a[1]*b[1],cross=(a,b)=>a[0]*b[1]-a[1]*b[0],sub=(a,b)=>[a[0]-b[0],a[1]-b[1]],add=(a,b)=>[a[0]+b[0],a[1]+b[1]],mul=(a,c)=>[a[0]*c,a[1]*c],norm=a=>Math.hypot(...a);
function phaseUnit(p,N){p=((p%N)+N)%N;if(4*p%N===0){let q=4*p/N;return [[1,0],[0,1],[-1,0],[0,-1]][q];}let t=TAU*p/N;return [Math.cos(t),Math.sin(t)];}
function intervals(X,h){let N=X.length,c=[0,0],g=[];for(let j=0;j<N;j++){let u=phaseUnit(-h*j,N),mid=(X[j][0]+X[j][1])/2,r=(X[j][1]-X[j][0])/2;c=add(c,mul(u,mid));g.push(mul(u,r));}return {c,g}}
function zonotope(X,h){let N=X.length,{c}=intervals(X,h),rads=new Map();for(let j=0;j<N;j++){let r=(X[j][1]-X[j][0])/2;if(!r)continue;let p=((-h*j%N)+N)%N,p2=2*p;if(p2>=N)p2-=N;rads.set(p2,(rads.get(p2)||0)+r);}
let es=[...rads].sort((a,b)=>a[0]-b[0]).map(([p,r])=>mul(p===0?[1,0]:p*2===N?[0,1]:[Math.cos(Math.PI*p/N),Math.sin(Math.PI*p/N)],r));if(es.length===0)return [c];let v=es.reduce((x,g)=>sub(x,g),c),out=[v];for(let g of es){v=add(v,mul(g,2));out.push(v)}for(let g of es){v=sub(v,mul(g,2));out.push(v)}out.pop();return out;}
function hull(P){let p=P.slice().sort((a,b)=>a[0]-b[0]||a[1]-b[1]);let q=[];for(let v of p)if(!q.length||v[0]!==q.at(-1)[0]||v[1]!==q.at(-1)[1])q.push(v);if(q.length<3)return q;let half=a=>{let s=[];for(let v of a){while(s.length>=2&&cross(sub(s.at(-1),s.at(-2)),sub(v,s.at(-1)))<=0)s.pop();s.push(v)}return s;};let l=half(q),u=half(q.slice().reverse());return l.slice(0,-1).concat(u.slice(0,-1));}
function incremental(X,h){let {c,g}=intervals(X,h),p=[c],vis=0;for(let e of g){p=hull(p.flatMap(v=>[sub(v,e),add(v,e)]));vis+=2*p.length}return {poly:p,vis};}
function exhaustive(X,h){let {c,g}=intervals(X,h),p=[c];for(let e of g)p=p.flatMap(v=>[sub(v,e),add(v,e)]);return hull(p);}
function closest(a,b){let d=sub(b,a),L=dot(d,d),t=L?Math.min(1,Math.max(0,-dot(a,d)/L)):0;return add(a,mul(d,t))}
function bounds(p){let max=Math.max(...p.map(norm)),near=p[0],inside=p.length>=3;for(let i=0;i<p.length;i++){let a=p[i],b=p[(i+1)%p.length],v=closest(a,b);if(norm(v)<norm(near))near=v;if(cross(sub(b,a),mul(a,-1))<0)inside=false;}let min=inside?0:norm(near); // p is CCW; single and segment handled by edge minima
 if(min===0)return {min,max,span:null};let u=mul(near,1/min),ang=p.map(z=>Math.atan2(cross(u,z),dot(u,z)));return {min,max,span:Math.max(...ang)-Math.min(...ang)};}
function base(X,h){let {c,g}=intervals(X,h),sx=g.reduce((s,v)=>s+Math.abs(v[0]),0),sy=g.reduce((s,v)=>s+Math.abs(v[1]),0),r=g.reduce((s,v)=>s+norm(v),0);let recMin=Math.hypot(Math.max(0,Math.abs(c[0])-sx),Math.max(0,Math.abs(c[1])-sy)),recMax=Math.hypot(Math.abs(c[0])+sx,Math.abs(c[1])+sy),discMin=Math.max(0,norm(c)-r),discMax=norm(c)+r,lo=Math.max(recMin,discMin),hi=Math.min(recMax,discMax);let poly=[[c[0]-sx,c[1]-sy],[c[0]+sx,c[1]-sy],[c[0]+sx,c[1]+sy],[c[0]-sx,c[1]+sy]],rectAngle=recMin>0?bounds(hull(poly)).span:null,discAngle=discMin>0?2*Math.asin(Math.min(1,r/norm(c))):null;return {lo,hi,phaseSpan:rectAngle===null?discAngle:discAngle===null?rectAngle:Math.min(rectAngle,discAngle)}}
let rng=m=>()=>{m=(Math.imul(m,1664525)+1013904223)>>>0;return m/4294967296};
function run(seed,count,small){let rand=rng(seed),U=(a,b)=>a+(b-a)*rand(),out={};for(let regime of ['quantizedSin','noise','zeroNear','oneSided','degenerate','dcNyquist','nonuniform']){
 let o={cases:0,maxError:0,phaseError:0,phaseRefused:0,refOrigin:0,baselinePhaseRefused:0,ampWidth:0,baselineWidth:0,tightMin:0,tightMax:0,phaseWidth:0,basePhaseWidth:0,phasePairs:0,maxVertices:0,maxBaselineViolation:0,incrementalVisits:0,sweepGroups:0};
 for(let i=0;i<count;i++){let N=small?4+(Math.floor(U(0,8))):[32,64,128,256][i%4],h=regime==='dcNyquist'?(i%2===0?0:Math.floor(N/2)):Math.floor(U(1,N)),X=[];
 let phi=U(-Math.PI,Math.PI),amp=U(.1,1),step=1/256;
 for(let j=0;j<N;j++){
 let c,r;
 if(regime==='quantizedSin'){c=Math.round((amp*Math.cos(TAU*h*j/N+phi)+.03*U(-1,1))/step)*step;r=step/2;}
 else if(regime==='noise'){c=Math.round(U(-1,1)/step)*step;r=step/2;}
 else if(regime==='zeroNear'){c=U(-.0001,.0001);r=.001;}
 else if(regime==='oneSided'){c=U(0,1);r=U(0,.02);}
 else if(regime==='degenerate'){c=U(-1,1);r=j===0?.01:0;}
 else if(regime==='dcNyquist'){c=U(-1,1);r=U(0,.02);}
 else{c=U(-1,1);r=10**U(-5,-1);}
 X.push([c-r,c+r]);}
 let p=zonotope(X,h),q=small?{poly:exhaustive(X,h),vis:0}:incremental(X,h),a=bounds(p),b=bounds(q.poly),g=base(X,h),scale=1+b.max;
 o.cases++;o.maxError=Math.max(o.maxError,Math.abs(a.min-b.min)/scale,Math.abs(a.max-b.max)/scale);o.maxVertices=Math.max(o.maxVertices,p.length);o.incrementalVisits+=q.vis;o.sweepGroups+=(p.length===1?0:p.length/2);
 let guard=1e-9*scale; // explicit uncertain near-origin refusal. not outward-rounded certification
 if(a.min<=guard){o.phaseRefused++;if(b.min<=guard)o.refOrigin++;}
 else if(b.min>guard&&a.span!==null&&b.span!==null){o.phaseError=Math.max(o.phaseError,Math.abs(a.span-b.span));if(g.phaseSpan===null)o.baselinePhaseRefused++;else{o.phasePairs++;o.phaseWidth+=a.span;o.basePhaseWidth+=g.phaseSpan;}}
 o.ampWidth+=a.max-a.min;o.baselineWidth+=g.hi-g.lo;o.tightMin+=+(a.min>g.lo+guard);o.tightMax+=+(a.max<g.hi-guard);o.maxBaselineViolation=Math.max(o.maxBaselineViolation,(g.lo-b.min)/scale,(b.max-g.hi)/scale);
 }
 out[regime]=o;}return out;}
let diag=Array.from({length:8},()=>[0,0]);diag[0]=[.1,.1];diag[2]=[-.1,-.1];diag[1]=[-.5,.5];
let directed={diagLine:{candidate:bounds(zonotope(diag,1)),reference:bounds(exhaustive(diag,1)),baseline:base(diag,1)},correlatedPair:{independentBin1:bounds(zonotope([[-1,1],[-1,1]],1)),actualWhenX0EqualsX1:0},crossBin:{bin0Max:bounds(zonotope([[-1,1],[-1,1]],0)).max,bin1Max:bounds(zonotope([[-1,1],[-1,1]],1)).max,actualMaxSumAbs:2}};
const results={directed,design:run(189371,120,true),holdoutSmall:run(982751,120,true),holdoutLarge:run(815229,40,false)};
console.log(JSON.stringify(results,null,2));