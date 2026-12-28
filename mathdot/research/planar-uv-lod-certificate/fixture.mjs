// Exact V8-tested synthetic experiment, Node wrapper.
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
const families=['affine','localized','smooth_wave','high_freq','seam'],results={},rows=[];let violations=0,maxAreaErr=0,maxSeamErr=0,overlays=0,denseSamples=0;for(let g of families){let row=results[g]={n:0,baseMax:0,uvMax:0,baseRMS:0,uvRMS:0,uvWorseMax:0,uvWorseRMS:0,basePass:0,uvPass:0,guardTriangles:0,baseWorst:0,uvWorst:0,maxMissVertexOnly:0};for(let c=0;c<40;c++){let f=uvFunction(g),blocks=[];for(let y=0;y<N;y+=B)for(let x=0;x<N;x+=B){let chart=g==='seam'&&x>=N/2?1:0,uv=P=>f(P,chart),old=oldBlock(x,y,uv),coarse=coarseBlock(x,y,uv),cert=overlay(old,coarse,B*B);overlays++;if(!cert.valid)throw Error('coverage mismatch');maxAreaErr=Math.max(maxAreaErr,Math.abs(cert.area-B*B));let block={x,y,old,coarse,cert};for(let j=0;j<32;j++){let p=[x+B*rng(),y+B*rng()],e=sampleError(block,p);denseSamples++;if(e>cert.max+1e-8)violations++;}
if(g==='seam'&&(x===N/2||x+B===N/2)){let xx=N/2;for(let j=0;j<=B*4;j++){let p=[xx,y+j/4],aa=old.find(t=>contains(t,p)),bb=coarse.find(t=>contains(t,p));if(aa&&bb)maxSeamErr=Math.max(maxSeamErr,Math.hypot(...delta(aa,bb,p)));}}blocks.push(block);}
let fineBase=new Set(blocks.map((b,i)=>({b,i})).filter(({b})=>((b.x/B+b.y/B+c)&1)===0).map(x=>x.i)),fineUV=new Set(blocks.map((b,i)=>({b,i})).sort((a,b)=>b.b.cert.max-a.b.cert.max||b.b.cert.sq-a.b.cert.sq||a.i-b.i).slice(0,8).map(x=>x.i));
function score(fine){let max=0,sq=0,count=0;for(let i=0;i<blocks.length;i++){let b=blocks[i];if(fine.has(i))count+=b.old.length;else{count+=b.coarse.length;max=Math.max(max,b.cert.max);sq+=b.cert.sq;}}return {max,rms:Math.sqrt(sq/(N*N)),count};}
let a=score(fineBase),b=score(fineUV),guard=new Set(blocks.map((b,i)=>({b,i})).filter(({b})=>b.cert.max>1+1e-9).map(x=>x.i)),z=score(guard);if(a.count!==b.count||z.max>1+1e-8)throw Error('budget or guard');
row.n++;row.baseMax+=a.max;row.uvMax+=b.max;row.baseRMS+=a.rms;row.uvRMS+=b.rms;row.uvWorseMax+=b.max>a.max+1e-8;row.uvWorseRMS+=b.rms>a.rms+1e-8;row.basePass+=a.max<=1+1e-9;row.uvPass+=b.max<=1+1e-9;row.guardTriangles+=z.count;row.baseWorst=Math.max(row.baseWorst,a.max);row.uvWorst=Math.max(row.uvWorst,b.max);row.maxMissVertexOnly=Math.max(row.maxMissVertexOnly,...blocks.map(x=>x.cert.max-x.cert.vertexOnly));rows.push({g,c,base:a,uv:b,guard:z});}for(let k of ['baseMax','uvMax','baseRMS','uvRMS','guardTriangles'])row[k]/=row.n;}
let p=[[0,0],[1,0],[1,1],[0,1]],u=[[0,0],[1,0],[1,1],[0,1.3]],make=inds=>inds.map(t=>tri(t.map(i=>p[i]),t.map(i=>u[i]))),flip=overlay(make([[0,1,2],[0,2,3]]),make([[0,1,3],[1,2,3]]),1),hole=overlay(make([[0,1,2],[0,2,3]]),make([[0,1,3]]),1);
let seamNeg=(()=>{let f=P=>[P[0]/N,P[1]/N],old=oldBlock(16,0,P=>[f(P)[0]+.8,f(P)[1]]),bad=coarseBlock(16,0,P=>P[0]===16?f(P):[f(P)[0]+.8,f(P)[1]]);return overlay(old,bad,B*B);})();
return {results,rows,overlays,denseSamples,violations,maxAreaErr,maxSeamErr,flip,hole,seamNeg};

}
console.log(JSON.stringify(run(),null,2));
