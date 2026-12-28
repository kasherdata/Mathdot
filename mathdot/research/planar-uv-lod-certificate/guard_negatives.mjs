// Exact V8-tested area-only counterexample and rectangular guard controls.
function run(){

const N=32,B=8,TEX=[1024,1024],EPS=1e-10;
let seed=0x528f1b93;function rng(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return (seed+.5)/4294967296;}const range=(a,b)=>a+(b-a)*rng();
const sub=(a,b)=>[a[0]-b[0],a[1]-b[1]],cross=(a,b)=>a[0]*b[1]-a[1]*b[0],dot=(a,b)=>a[0]*b[0]+a[1]*b[1],area=(a,b,c)=>cross(sub(b,a),sub(c,a)),mix=(a,b,t)=>[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t];
function tri(p,uv){let a=area(...p);if(!(a>EPS))throw Error('degenerate triangle');return {p,uv,a,bb:[Math.min(...p.map(q=>q[0])),Math.min(...p.map(q=>q[1])),Math.max(...p.map(q=>q[0])),Math.max(...p.map(q=>q[1]))]};}
function interp(t,x){let [a,b,c]=t.p,u=area(a,x,c)/t.a,v=area(a,b,x)/t.a,w=1-u-v;return [w*t.uv[0][0]+u*t.uv[1][0]+v*t.uv[2][0],w*t.uv[0][1]+u*t.uv[1][1]+v*t.uv[2][1]];}
function contains(t,p){return area(t.p[0],t.p[1],p)>=-EPS&&area(t.p[1],t.p[2],p)>=-EPS&&area(t.p[2],t.p[0],p)>=-EPS;}
function clip(poly,t){let out=poly;for(let k=0;k<3;k++){let a=t.p[k],b=t.p[(k+1)%3],inp=out;out=[];if(!inp.length)break;let p=inp[inp.length-1],dp=area(a,b,p);for(let q of inp){let dq=area(a,b,q),ip=dp>=-EPS,iq=dq>=-EPS;if(ip!==iq){let tt=dp/(dp-dq);out.push(mix(p,q,Math.max(0,Math.min(1,tt))));}if(iq)out.push(q);p=q;dp=dq;}}return out;}
function delta(a,b,p){let x=sub(interp(a,p),interp(b,p));return [x[0]*TEX[0],x[1]*TEX[1]];}
function overlay(old,cand,targetArea){let max=0,sq=0,A=0,vertexOnly=0,intersectionN=0;for(let a of old)for(let b of cand){if(a.bb[0]>b.bb[2]+EPS||a.bb[2]<b.bb[0]-EPS||a.bb[1]>b.bb[3]+EPS||a.bb[3]<b.bb[1]-EPS)continue;let poly=clip(a.p,b);if(poly.length<3)continue;let d=poly.map(p=>delta(a,b,p));for(let i=1;i<poly.length-1;i++){let ar=area(poly[0],poly[i],poly[i+1])/2;if(ar<=EPS)continue;A+=ar;let v=[d[0],d[i],d[i+1]],s=v.reduce((s,p)=>s+dot(p,p),0)+dot(v[0],v[1])+dot(v[0],v[2])+dot(v[1],v[2]);sq+=ar*s/6;for(let p of v)max=Math.max(max,Math.hypot(...p));intersectionN++;}
for(let p of a.p){if(contains(b,p))vertexOnly=Math.max(vertexOnly,Math.hypot(...delta(a,b,p)));}for(let p of b.p){if(contains(a,p))vertexOnly=Math.max(vertexOnly,Math.hypot(...delta(a,b,p)));}}
return {valid:Math.abs(A-targetArea)<=1e-7,area:A,max,sq,vertexOnly,intersectionN};}
function oldBlock(x,y,uv){let a=[];for(let j=y;j<y+B;j++)for(let i=x;i<x+B;i++){let p=[i,j],q=[i+1,j],r=[i+1,j+1],s=[i,j+1];for(let t of [[p,q,r],[p,r,s]])a.push(tri(t,t.map(uv)));}return a;}
function coarseBlock(x,y,uv){let p=[];for(let i=0;i<B;i++)p.push([x+i,y]);for(let i=0;i<B;i++)p.push([x+B,y+i]);for(let i=0;i<B;i++)p.push([x+B-i,y+B]);for(let i=0;i<B;i++)p.push([x,y+B-i]);let c=[x+B/2,y+B/2];return p.map((a,i)=>{let t=[c,a,p[(i+1)%p.length]];return tri(t,t.map(uv));});}
function uvFunction(g){let cx=range(.18,.82),cy=range(.18,.82),sigma=range(.045,.13),amp=range(.008,.027),ph=range(0,6.28),ang=range(0,6.28),fx=range(1,3),fy=range(1,3);let a=range(.85,1.15),b=range(.85,1.15),sk=range(-.1,.1);
return (P,chart)=>{let x=P[0]/N,y=P[1]/N,u=a*x+sk*y,v=b*y-.04*x,f=0;
if(g==='localized'||g==='seam')f=amp*Math.exp(-((x-cx)**2+(y-cy)**2)/(2*sigma*sigma));
if(g==='smooth_wave')f=.009*Math.sin(2*Math.PI*(fx*x+fy*y)+ph);
if(g==='high_freq')f=.012*Math.sin(2*Math.PI*(5*x+4*y)+ph)*Math.cos(2*Math.PI*3*y+ph);
if(g==='seam'){u+=chart*.8;v+=chart*.23;}
return [u+Math.cos(ang)*f,v+Math.sin(ang)*f];};}
function sampleError(block,p){let a=block.old.find(t=>contains(t,p)),b=block.coarse.find(t=>contains(t,p));if(!a||!b)throw Error('sample outside');return Math.hypot(...delta(a,b,p));}

function polyArea(p){let a=0;for(let i=0;i<p.length;i++)a+=cross(p[i],p[(i+1)%p.length]);return Math.abs(a)/2;}
function rectGuard(ts,w,h){let sum=0;for(let t of ts){if(!(t.a>EPS)||t.p.some(p=>p[0]<-EPS||p[0]>w+EPS||p[1]<-EPS||p[1]>h+EPS))return false;sum+=t.a/2;}if(Math.abs(sum-w*h)>1e-7)return false;for(let i=0;i<ts.length;i++)for(let j=i+1;j<ts.length;j++){let a=ts[i],b=ts[j];if(a.bb[0]>=b.bb[2]-EPS||a.bb[2]<=b.bb[0]+EPS||a.bb[1]>=b.bb[3]-EPS||a.bb[3]<=b.bb[1]+EPS)continue;if(polyArea(clip(a.p,b))>1e-8)return false;}return true;}
let p=[[0,0],[1,0],[1,1],[0,1]],uv=p,make=inds=>inds.map(t=>tri(t.map(i=>p[i]),t.map(i=>uv[i]))),old=make([[0,1,2],[0,2,3]]),dup=make([[0,1,2],[0,1,2]]);
return {areaOnlyFalseAccept:overlay(old,dup,1).valid,rectGuardRejectsDuplicate:!rectGuard(dup,1,1),rectGuardAcceptsCorrect:rectGuard(old,1,1),rectGuardAcceptsFlip:rectGuard(make([[0,1,3],[1,2,3]]),1,1),rectGuardRejectsHole:!rectGuard(make([[0,1,2]]),1,1)};

}
console.log(JSON.stringify(run(),null,2));
