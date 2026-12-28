// Oracle functions from Mathdot public research, exact source references in README.
const correlated=(()=>{
const PI=Math.PI;
function gl(n){const x=[],w=[];for(let i=1;i<=Math.ceil(n/2);i++){let z=Math.cos(PI*(i-.25)/(n+.5)),p=0,pp=0;for(let k=0;k<32;k++){let p0=1,p1=z;for(let j=2;j<=n;j++){let p2=((2*j-1)*z*p1-(j-1)*p0)/j;p0=p1;p1=p2;}p=p1;pp=n*(z*p1-p0)/(z*z-1);let nz=z-p/pp;if(Math.abs(nz-z)<2e-15){z=nz;break;}z=nz;}let ww=2/((1-z*z)*pp*pp);x.push(-z);w.push(ww);if(Math.abs(z)>1e-14){x.push(z);w.push(ww);}}return {x,w};}
const cache=new Map();function gs(n){if(!cache.has(n))cache.set(n,gl(n));return cache.get(n);}
function geom(v,r,u,c){let a=r*r,a2=a*a,d=(1-u)+a2*u,hz=Math.sqrt((1-u)/d),hs=Math.sqrt(a2*u/d),vx=Math.sqrt((1-v)*(1+v)),hv=v*hz+vx*hs*c,nl=2*hv*hz-v;if(hv<=0||nl<=0)return [0,0];let gv=Math.hypot(a*Math.sqrt(Math.max(0,(1-v)*(1+v))),v),gl=Math.hypot(a*Math.sqrt(Math.max(0,(1-nl)*(1+nl))),nl),wt=2*nl*hv/(hz*(nl*gv+v*gl)),f=Math.pow(1-Math.min(1,hv),5);return [wt*(1-f),wt*f];}
function reference(v,r,n){if(r===0){const f=(1-v)**5;return [1-f,f];}const {x,w}=gs(n);let a=r*r,theta=Math.acos(v);function cdf(t){let q=Math.tan(t/2)**2;return q/(q+a*a);}let ua=cdf(PI/2-theta),ub=cdf(PI/2+theta),cuts=[0,ua,ub];for(let k=1;k<=12;k++){let b=10**(-k);if(b<ub)cuts.push(b);if(1-b<ub)cuts.push(1-b);}cuts=[...new Set(cuts.filter(b=>b>=0&&b<=ub))].sort((a,b)=>a-b);let A=0,B=0,vx=Math.sqrt((1-v)*(1+v));for(let j=1;j<cuts.length;j++){let lo=cuts[j-1],hi=cuts[j],du=(hi-lo)/2;if(du<1e-16)continue;for(let i=0;i<n;i++){let u=(hi+lo)/2+du*x[i],den=1-u+a*a*u,z=Math.sqrt((1-u)/den),h=Math.sqrt(a*a*u/den),phi=PI;if(vx>1e-15&&h>0){let q=v*(1-2*z*z)/(2*vx*h*z);phi=q>=1?0:q<=-1?PI:Math.acos(q);}else if(2*z*z<=1)phi=0;if(!phi)continue;for(let k=0;k<n;k++){let ph=phi*(1+x[k])/2,[aa,bb]=geom(v,r,u,Math.cos(ph)),q=w[i]*du*w[k]*phi/(2*PI);A+=q*aa;B+=q*bb;}}}return [A,B];}
function direct(v,r,n){let{x,w}=gs(n),a=r*r,a2=a*a,vx=Math.sqrt((1-v)*(1+v)),gv=Math.sqrt(a2+(1-a2)*v*v),A=0,B=0;for(let i=0;i<n;i++){let nl=(1+x[i])/2,ls=Math.sqrt((1-nl)*(1+nl)),gl=Math.sqrt(a2+(1-a2)*nl*nl);for(let j=0;j<n;j++){let ph=PI*(x[j]+1)/2,lx=ls*Math.cos(ph),ly=ls*Math.sin(ph),hx=vx+lx,hy=ly,hz=v+nl,hs=Math.hypot(hx,hy,hz),nz=hz/hs,hv=(vx*hx+v*hz)/hs;let D=a2/(PI*(1+(a2-1)*nz*nz)**2),wt=D*nl/(2*(nl*gv+v*gl)),f=(1-Math.min(1,hv))**5,q=w[i]*w[j]*PI/2;A+=wt*(1-f)*q;B+=wt*f*q}}return [A,B]}

return reference;})();
const schlick=(()=>{
const PI=Math.PI;
function gl(n){let x=[],w=[];for(let i=1;i<=Math.ceil(n/2);i++){let z=Math.cos(PI*(i-.25)/(n+.5)),pp=0;for(let k=0;k<32;k++){let p0=1,p1=z;for(let j=2;j<=n;j++){let p2=((2*j-1)*z*p1-(j-1)*p0)/j;p0=p1;p1=p2;}pp=n*(z*p1-p0)/(z*z-1);let nz=z-p1/pp;if(Math.abs(nz-z)<2e-15){z=nz;break;}z=nz;}let ww=2/((1-z*z)*pp*pp);x.push(-z);w.push(ww);if(Math.abs(z)>1e-14){x.push(z);w.push(ww);}}return {x,w};}
const gsCache=new Map(),gs=n=>{if(!gsCache.has(n))gsCache.set(n,gl(n));return gsCache.get(n);};
function params(v,r){const a=r*r,k=a/2;return {v,r,a,a2:a*a,k,vx:Math.sqrt((1-v)*(1+v)),dv:v*(1-k)+k};}
function phiClip(p,hz,hs){let nl0=p.v*(hz*hz-hs*hs),nl1=2*p.vx*hs*hz;return nl1>0?Math.acos(Math.max(-1,Math.min(1,-nl0/nl1))):nl0>0?PI:0;}
function schlickGeom(p,hz,hs,cosphi){let hv=p.v*hz+p.vx*hs*cosphi,nl=2*hv*hz-p.v;if(!(hv>0&&nl>0))return [0,0];hv=Math.min(1,hv);nl=Math.min(1,nl);let w=nl*hv/(hz*p.dv*(nl*(1-p.k)+p.k)),fc=(1-hv)**5;return [w*fc,w];}
function reference(v,r,n=96){if(r===0)return [(1-v)**5,1];const p=params(v,r),{x,w}=gs(n),theta=Math.acos(v);const cdf=t=>{let q=Math.tan(t/2)**2;return q/(q+p.a2);};let ua=cdf(PI/2-theta),ub=cdf(PI/2+theta),cuts=[0,ua,ub];for(let k=1;k<=12;k++){let a=10**(-k);if(a<ub)cuts.push(a);if(1-a<ub)cuts.push(1-a);}cuts=[...new Set(cuts.filter(a=>a>=0&&a<=ub))].sort((a,b)=>a-b);let A=0,B=0;
for(let j=1;j<cuts.length;j++){let lo=cuts[j-1],hi=cuts[j],du=(hi-lo)/2;if(du<1e-16)continue;for(let i=0;i<n;i++){let u=(hi+lo)/2+du*x[i],d=(1-u)+p.a2*u,hz=Math.sqrt((1-u)/d),hs=Math.sqrt(p.a2*u/d),phi=phiClip(p,hz,hs);if(!(phi>0))continue;let fac=w[i]*du*phi/(2*PI);for(let k=0;k<n;k++){const [aa,bb]=schlickGeom(p,hz,hs,Math.cos(phi*(1+x[k])/2)),weight=fac*w[k];A+=weight*aa;B+=weight*bb;}}}return [A,B];}

return reference;})();
const err=(a,b)=>Math.max(Math.abs(a[0]-b[0]),Math.abs(a[1]-b[1])),clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
function rne(x){let f=Math.floor(x),d=x-f;return d<.5?f:d>.5?f+1:f%2?f+1:f;}
function henc(x){if(!Number.isFinite(x)||x<0||x>65504)throw Error("half range");if(x<2**-14)return rne(x*2**24);let e=Math.floor(Math.log2(x)),m=rne(x/2**(e-10));if(m===2048){e++;m=1024}return ((e+15)<<10)+m-1024}
function hdec(h){let e=h>>10,m=h&1023;return e===0?m*2**-24:(1024+m)*2**(e-25)}
function quant(p,fmt){return p.map(x=>{if(fmt==="f32")return Math.fround(x);if(fmt==="half")return hdec(henc(x));if(fmt==="half-down"){let h=henc(x);return hdec(hdec(h)>x?h-1:h)}if(fmt==="unorm16")return rne(clamp(x,0,1)*65535)/65535;return x})}
const formats=["f64","f32","half","half-down","unorm16"];
function axis(m,n,x,y){let a=x/(n-1),b=y/(n-1);if(m==="warp")return [.0001+.9999*a**4,b*b];if(m==="uniform-end")return [.0001+.9999*a,b];return [(x+.5)/n,(n-y+(m==="legacy"?.5:-.5))/n]}
function coords(m,n,v,r){if(m==="warp")return [(n-1)*((v-.0001)/.9999)**.25,(n-1)*Math.sqrt(r)];if(m==="uniform-end")return [(n-1)*(v-.0001)/.9999,(n-1)*r];return [n*v-.5,n*(1-r)-.5]}
function sample(g,n,m,v,r){let [x,y]=coords(m,n,v,r);x=clamp(x,0,n-1);y=clamp(y,0,n-1);let i=Math.floor(x),j=Math.floor(y),a=x-i,b=y-j,p=g[j*n+i],q=g[j*n+Math.min(i+1,n-1)],s=g[Math.min(j+1,n-1)*n+i],t=g[Math.min(j+1,n-1)*n+Math.min(i+1,n-1)];return [0,1].map(k=>(1-b)*((1-a)*p[k]+a*q[k])+b*((1-a)*s[k]+a*t[k]))}
function convergence(ref,v,r,orders){let a=ref(v,r,orders[0]);for(let n of orders.slice(1)){let q=ref(v,r,n),d=err(a,q);if(d<=1e-8&&q.every(x=>Number.isFinite(x)&&x>=0))return {q,d,n};a=q}throw Error("reference nonconvergence "+[v,r])}
function build(model,mode,n,small){let ref=model==="corr"?correlated:schlick,grid=[],maxDelta=0,escalated=0;for(let j=0;j<n;j++)for(let i=0;i<n;i++){let [v,r]=axis(mode,n,i,j),q=convergence(ref,v,r,small?[24,48,96,192]:[48,96,192]);grid.push(q.q);maxDelta=Math.max(maxDelta,q.d);escalated+=q.n> (small?48:96)}return {grid,maxDelta,escalated}}
function points(small){let p=[],add=(v,r,g)=>p.push({v,r,group:g});for(let v of (small?[.0001,.001,.1,1]:[.0001,.00015,.0003,.001,.003,.01,.03,.1,.35,.75,1]))for(let r of (small?[0,.003,.2,1]:[0,.0001,.001,.003,.01,.05,.2,.5,.9,1]))add(v,r,v===.0001||v===1||r===0||r===1?"endpoints":"stress");let seed=0x7ad1142d;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}for(let i=0;i<(small?8:100);i++)add(.0001+.9999*rand(),rand(),"uniform");for(let i=0;i<(small?8:100);i++)add(.0001+.9999*rand()**4,rand()**2,"warped");return p}
function existingWarp(header){let body=header.split("MATHDOT_WARPED_DFG[] = {")[1].split("};")[0], bytes=Array.from(body.matchAll(/0x([a-f0-9]{2})/g),m=>parseInt(m[1],16));if(bytes.length!==128*128*4)throw Error("wrong existing format");let grid=[];for(let i=0;i<bytes.length;i+=4)grid.push([hdec(bytes[i]+256*bytes[i+1]),hdec(bytes[i+2]+256*bytes[i+3])]);return grid}
function refPoints(model,small){let ref=model==="corr"?correlated:schlick;return points(small).map(p=>({...p,...convergence(ref,p.v,p.r,[48,96,192])}))}
function measure(grid,n,mode,held,unquant){let stats={},maxQuant=0;for(let p of held){let st=stats[p.group]??={n:0,mae:0,worst:0,worstPoint:null},a=sample(grid,n,mode,p.v,p.r),e=err(a,p.q);st.n++;st.mae+=e;if(e>st.worst){st.worst=e;st.worstPoint={v:p.v,r:p.r,truth:p.q,sampled:a}}if(unquant)maxQuant=Math.max(maxQuant,err(a,sample(unquant,n,mode,p.v,p.r)))}for(let st of Object.values(stats))st.mae/=st.n;return {stats,maxQuant}}
function legacyTable(){let g=[],N=1024,radical=i=>{let s=0,w=.5;while(i){s+=(i&1)*w;i>>=1;w*=.5}return s},u=Array.from({length:N},(_,i)=>radical(i)),c=Array.from({length:N},(_,i)=>Math.cos(2*Math.PI*i/N));for(let y=0;y<128;y++){let r=(128-y+.5)/128,a=r*r,k=a/2,z=u.map(t=>Math.sqrt((1-t)/((1-t)+a*a*t))),s=u.map(t=>Math.sqrt(a*a*t/((1-t)+a*a*t)));for(let x=0;x<128;x++){let v=(x+.5)/128,vx=Math.sqrt(1-v*v),A=0,B=0,dv=v*(1-k)+k;for(let i=0;i<N;i++){let hv=v*z[i]+vx*s[i]*c[i],nl=2*hv*z[i]-v;if(nl<=0||hv<=0)continue;let wt=nl*hv/(z[i]*dv*(nl*(1-k)+k));A+=(1-Math.min(1,hv))**5*wt;B+=wt}g.push([A/N,B/N])}}return g}
function run(header,n=8,small=true,selectedModels=["corr","schlick"],selectedLayouts=["centred","uniform-end","warp"],emit=null){let report={n,small,points:points(small).length,halfControls:[],models:{}};
for(let a of [0,2**-25,2**-24,2**-14,1+2**-11,1+3*2**-11,1,2])report.halfControls.push([a,henc(a),hdec(henc(a))]);for(let h=0;h<0x7c00;h++)if(henc(hdec(h))!==h)throw Error("half roundtrip");
let refs={corr:refPoints("corr",small),schlick:refPoints("schlick",small)};
for(let model of selectedModels){let held=refs[model],r=report.models[model]={oracleDelta:Math.max(...held.map(p=>p.d)),layouts:{}};for(let mode of selectedLayouts){let b=build(model,mode,n,small),l=r.layouts[mode]={maxDelta:b.maxDelta,escalated:b.escalated,formats:{}};for(let fmt of formats){let range=b.grid.reduce((a,p)=>[Math.min(a[0],...p),Math.max(a[1],...p)],[Infinity,-Infinity]);if(fmt==="unorm16"&&range[1]>1){l.formats[fmt]={refused:true,range};continue}let table=b.grid.map(p=>quant(p,fmt)),m=measure(table,n,mode,held,b.grid);m.tableQuantMax=Math.max(...table.map((p,i)=>err(p,b.grid[i])));m.range=range;l.formats[fmt]=m;if(emit===fmt)report.nativeFixture=fixture(table,fmt,model,mode,n,held)}}}
let warp=existingWarp(header);report.existingWarpSchlick=measure(warp,128,"warp",refs.schlick);let legacy=legacyTable();report.nativeLayout1024Proxy=measure(legacy.map(p=>quant(p,"half-down")),128,"legacy",refs.schlick,legacy);
let packed=refs.corr.map(p=>({...p,q:[p.q[1],p.q[0]+p.q[1]]}));report.modelMismatch=measure(warp,128,"warp",packed);report.directModelDifference=Math.max(...refs.schlick.map((p,i)=>err(p.q,packed[i].q)));return report}

function pack(table,fmt){if(!["half","half-down","unorm16","f32"].includes(fmt))throw Error("wire format");let stride=fmt==="f32"?4:2,a=new Uint8Array(table.length*2*stride),v=new DataView(a.buffer);for(let i=0;i<table.length;i++)for(let j=0;j<2;j++){let x=table[i][j],p=(2*i+j)*stride;if(fmt==="f32")v.setFloat32(p,x,true);else v.setUint16(p,fmt==="unorm16"?rne(x*65535):henc(x),true)}return Array.from(a,b=>b.toString(16).padStart(2,"0")).join("")}
function fixture(table,fmt,model,mode,n,held){return {model,mode,n,format:fmt,channels:model==="corr"?["nonFresnel","Fresnel"]:["FresnelWeighted","total"],byteHex:pack(table,fmt),queries:held.map(p=>{let [x,y]=coords(mode,n,p.v,p.r);return {v:p.v,r:p.r,uv:[(x+.5)/n,(y+.5)/n],expected:sample(table,n,mode,p.v,p.r),truth:p.q}})}}

import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
const raw=readFileSync(new URL("../../../servers/rendering/renderer_rd/forward_clustered/mathdot_warped_dfg_data.h",import.meta.url));
const blob=createHash("sha1").update("blob "+raw.length+"\0").update(raw).digest("hex");
if(blob!=="0a48ad6d9d7e4e0c2975457059861406b5c3c931")throw Error("existing warped native header has changed");
const args=process.argv.slice(2);
let result;
if(args.length===0)result=run(raw.toString("utf8"),8,true);
else{
 if(args.length!==4)throw Error("expected exactly size model layout format");
 let [n,m,l,f]=args;n=Number(n);
 if(![32,64,128].includes(n)||!["corr","schlick"].includes(m)||!["centred","uniform-end","warp"].includes(l)||!["half","half-down","unorm16","f32"].includes(f))throw Error("unsupported explicit fixture");
 result=run(raw.toString("utf8"),n,false,[m],[l],f);
 if(!result.nativeFixture)throw Error("format refused: out of representable range");
}
console.log(JSON.stringify(result,null,2));
