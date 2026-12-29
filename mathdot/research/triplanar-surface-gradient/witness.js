
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0), add=(a,b)=>a.map((x,i)=>x+b[i]), sub=(a,b)=>a.map((x,i)=>x-b[i]), mul=(a,s)=>a.map(x=>x*s), len=a=>Math.hypot(...a), norm=a=>mul(a,1/len(a)), cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]], pr=(v,n)=>sub(v,mul(n,dot(v,n))), clamp=(x,a,b)=>Math.max(a,Math.min(b,x)), angle=(a,b)=>Math.atan2(len(cross(a,b)),dot(a,b))*180/Math.PI;
const T=[[0,0,-1],[1,0,0],[1,0,0]], B=[[0,1,0],[0,0,-1],[0,1,0]], charts=p=>[[-p[2],-p[1]],[p[0],p[2]],[p[0],-p[1]]];
const f=(u,v,a)=>{const x=2*Math.PI*u,y=2*Math.PI*v;return a/(2*Math.PI)*(0.57*Math.sin(x+.5*Math.sin(y))+.24*Math.cos(2*y+x)+.19*Math.sin(2*x-y))};
const df=(u,v,a)=>{const x=2*Math.PI*u,y=2*Math.PI*v;return [a*(.57*Math.cos(x+.5*Math.sin(y))-.24*Math.sin(2*y+x)+.38*Math.cos(2*x-y)),a*(.285*Math.cos(x+.5*Math.sin(y))*Math.cos(y)-.48*Math.sin(2*y+x)-.19*Math.cos(2*x-y))]};
let seed=159265358;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
const weights=(n,s)=>{let w=n.map(x=>Math.pow(Math.abs(x),s));return mul(w,1/w.reduce((a,b)=>a+b,0))};
const blend=(a,w)=>a.reduce((s,x,i)=>add(s,mul(x,w[i])),[0,0,0]);
const lights=[[.8,.4,.2],[-.2,.8,.5],[.2,-.1,.9]].map(norm);
function shade(n,v){return lights.map(l=>{let h=norm(add(v,l));return Math.max(0,dot(n,l))*.55+.45*Math.pow(Math.max(0,dot(n,h)),28)})}
function run(name,amp,sharp,count,axis=false){let agg={n:0,native:0,normalizedFrame:0,worldDirect:0,exact:0,hybrid:0,hybridAccepted:0,boundFailures:0,maxHybridBoundedError:0,finiteDiffMax:0,shadeNativeSq:0,shadeHybridSq:0,maxNative:0,axis:axis,amp,sharp};for(let k=0;k<count;k++){let n=axis?Array.from({length:3},(_,i)=>i===k%3?(k%2?-1:1):0):norm([rand()*2-1,rand()*2-1,rand()*2-1]);let p=Array.from({length:3},()=>rand()*13-6.5),w=weights(n,sharp),tc=charts(p);let maps=tc.map(([u,v])=>{let [du,dv]=df(u,v,amp);return norm([-du,dv,1])});
let U=norm(cross(n,Math.abs(n[1])<.9?[0,1,0]:[1,0,0])),V=cross(n,U),eps=1e-5;
let ht=P=>charts(P).reduce((s,[u,v],i)=>s+w[i]*f(u,v,amp),0);
let grad=add(mul(U,(ht(add(p,mul(U,eps)))-ht(sub(p,mul(U,eps))))/(2*eps)),mul(V,(ht(add(p,mul(V,eps)))-ht(sub(p,mul(V,eps))))/(2*eps)));
let ref=norm(sub(n,grad));
// Native: independently blended map xy, and native tangent/binormal weighted by abs(n).
let a=n.map(Math.abs),tb=norm(blend(T,a)),bb=norm(blend(B,a)),m=blend(maps,w),z=Math.sqrt(Math.max(0,1-m[0]*m[0]-m[1]*m[1]));
let base=norm(add(add(mul(tb,m[0]),mul(bb,m[1])),mul(n,z)));
let tbp=pr(tb,n),bbp=pr(bb,n);
let normFrame=norm(add(add(mul(tbp,m[0]),mul(bbp,m[1])),mul(n,z)));
// Better conventional control: individually orient xy into world, preserve mean z, tangent project.
let world=maps.map((m,i)=>add(mul(T[i],m[0]),mul(B[i],m[1]))),meanZ=maps.reduce((s,m,i)=>s+w[i]*m[2],0);
let simple=norm(add(mul(n,meanZ),pr(blend(world,w),n)));
// Surface gradient compositing with one reciprocal per map.
let exact=norm(add(n,pr(blend(world.map((v,i)=>mul(v,1/maps[i][2])),w),n)));
let minZ=Math.min(...maps.map(m=>m[2])), maxDz=Math.max(...maps.map(m=>Math.abs(m[2]-meanZ))), L1=maps.reduce((s,m,i)=>s+w[i]*(Math.abs(m[0])+Math.abs(m[1])),0);
let bound=(maxDz*L1)/(minZ*meanZ);
let gate=maxDz*L1<=.5*Math.PI/180*minZ*meanZ,hybrid=gate?simple:exact;
let ae=angle(exact,ref),be=angle(base,ref),he=angle(hybrid,ref),hb=angle(simple,exact);
if(hb>bound*180/Math.PI+1e-10)agg.boundFailures++;
agg.n++;agg.native+=be;agg.maxNative=Math.max(agg.maxNative,be);agg.normalizedFrame+=angle(normFrame,ref);agg.worldDirect+=angle(simple,ref);agg.exact+=ae;agg.finiteDiffMax=Math.max(agg.finiteDiffMax,ae);agg.hybrid+=he;
if(gate){agg.hybridAccepted++;agg.maxHybridBoundedError=Math.max(agg.maxHybridBoundedError,hb)}
let R=shade(ref,n),S=shade(base,n),H=shade(hybrid,n);for(let i=0;i<R.length;i++){agg.shadeNativeSq+=(R[i]-S[i])**2;agg.shadeHybridSq+=(R[i]-H[i])**2;}
}for(let key of ["native","normalizedFrame","worldDirect","exact","hybrid"])agg[key]/=agg.n;agg.shadeNativeRMS=Math.sqrt(agg.shadeNativeSq/(3*agg.n));agg.shadeHybridRMS=Math.sqrt(agg.shadeHybridSq/(3*agg.n));return {name,...agg}}
let results=[];for(let amp of [.05,.2,.55,1.5,3])for(let sharp of [1,4,16])results.push(run("oblique",amp,sharp,1500));for(let amp of [.05,.55,3])results.push(run("axis control",amp,4,1000,true));console.log(JSON.stringify(results,null,2));