
const N=32;let seed=1232345;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
const field=(kind,x,y)=>{let u=x/N,v=y/N;
if(kind==="smooth")return .12*Math.sin(2*Math.PI*u)*Math.cos(2*Math.PI*v)+.14*u;
if(kind==="localized")return .6*Math.exp(-((u-.28)**2+(v-.35)**2)/.014)+.32*Math.exp(-((u-.73)**2+(v-.68)**2)/.008)+.025*u;
if(kind==="ridge")return .34*Math.exp(-((v-.5-.18*Math.sin(3*Math.PI*u))**2)/.006)+.04*Math.sin(4*Math.PI*u);
return .1*Math.sin(12*Math.PI*u)*Math.sin(12*Math.PI*v)+.05*Math.cos(14*Math.PI*u+16*Math.PI*v)};
const within=(x,l,h)=>x>=l-1e-12&&x<=h+1e-12;
function meshHeight(kind){let a=Array.from({length:N+1},(_,y)=>Array.from({length:N+1},(_,x)=>field(kind,x,y)));return (x,y)=>{let i=Math.max(0,Math.min(N-1,Math.floor(x))),j=Math.max(0,Math.min(N-1,Math.floor(y))),u=x-i,v=y-j;return (1-u)*(1-v)*a[j][i]+u*(1-v)*a[j][i+1]+(1-u)*v*a[j+1][i]+u*v*a[j+1][i+1]}}
function plane(t,h){let [a,b,c]=t,ha=h(...a),hb=h(...b),hc=h(...c),x=b[0]-a[0],y=b[1]-a[1],u=c[0]-a[0],v=c[1]-a[1],d=x*v-y*u,A=((hb-ha)*v-(hc-ha)*y)/d,B=(x*(hc-ha)-u*(hb-ha))/d;return (x,y)=>ha+A*(x-a[0])+B*(y-a[1])}
function clip(poly,axis,limit,sign){let out=[];for(let i=0;i<poly.length;i++){let a=poly[i],b=poly[(i+1)%poly.length],sa=(a[axis]-limit)*sign,sb=(b[axis]-limit)*sign;if(sa>=-1e-12)out.push(a);if((sa>=0)!==(sb>=0)){let t=sa/(sa-sb),p=[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t];p[axis]=limit;out.push(p)}}return out}
function edgeMax(a,b,res){let A=res(...a),B=res(...b),C=res((a[0]+b[0])*.5,(a[1]+b[1])*.5),q=2*(A+B-2*C),l=B-A-q,v=Math.max(Math.abs(A),Math.abs(B));if(Math.abs(q)>1e-18){let t=-l/(2*q);if(t>0&&t<1)v=Math.max(v,Math.abs(A+l*t+q*t*t))}return v}
function exact(t,h){let p=plane(t,h),res=(x,y)=>h(x,y)-p(x,y),lowX=Math.max(0,Math.floor(Math.min(...t.map(a=>a[0])))),highX=Math.min(N-1,Math.floor(Math.max(...t.map(a=>a[0])))),lowY=Math.max(0,Math.floor(Math.min(...t.map(a=>a[1])))),highY=Math.min(N-1,Math.floor(Math.max(...t.map(a=>a[1])))),worst=0;
for(let y=lowY;y<=highY;y++)for(let x=lowX;x<=highX;x++){let a=t;for(let [ax,l,s] of [[0,x,1],[0,x+1,-1],[1,y,1],[1,y+1,-1]]){if(!a.length)break;a=clip(a,ax,l,s)}if(!a.length)continue;for(let i=0;i<a.length;i++)worst=Math.max(worst,edgeMax(a[i],a[(i+1)%a.length],res))}
return worst}
function qtile(z,h){let a=h(z.x,z.y),b=h(z.x+z.s,z.y),c=h(z.x,z.y+z.s),d=h(z.x+z.s,z.y+z.s);return (x,y)=>{let u=(x-z.x)/z.s,v=(y-z.y)/z.s;return (1-u)*(1-v)*a+u*(1-v)*b+(1-u)*v*c+u*v*d}}
function coarseBound(t,h,z){let p=plane(t,h),qq=qtile(z,h),xs=[z.x,z.x+z.s],ys=[z.y,z.y+z.s];for(let i=Math.ceil(z.x);i<z.x+z.s;i++)xs.push(i);for(let i=Math.ceil(z.y);i<z.y+z.s;i++)ys.push(i);let m=0;for(let x of xs)for(let y of ys)m=Math.max(m,Math.abs(h(x,y)-qq(x,y)));let res=(x,y)=>qq(x,y)-p(x,y),v=0;for(let i=0;i<3;i++)v=Math.max(v,edgeMax(t[i],t[(i+1)%3],res));return m+v}
function sampleBound(t,h){let p=plane(t,h),m=0;for(let i=0;i<=5;i++)for(let j=0;j<=5-i;j++){let a=i/5,b=j/5,c=1-a-b,x=a*t[0][0]+b*t[1][0]+c*t[2][0],y=a*t[0][1]+b*t[1][1]+c*t[2][1];m=Math.max(m,Math.abs(h(x,y)-p(x,y)))}return m}
function split(z){let s=z.s/2;return [{x:z.x,y:z.y,s},{x:z.x+s,y:z.y,s},{x:z.x,y:z.y+s,s},{x:z.x+s,y:z.y+s,s}]}
const sides=(z)=>[[z.x,z.y,z.x+z.s,z.y],[z.x+z.s,z.y,z.x+z.s,z.y+z.s],[z.x+z.s,z.y+z.s,z.x,z.y+z.s],[z.x,z.y+z.s,z.x,z.y]];
function touches(z,t,side){let eps=1e-9,over=(a,b,c,d)=>Math.min(b,d)-Math.max(a,c)>eps;if(side===0)return Math.abs(t.y+t.s-z.y)<eps&&over(t.x,t.x+t.s,z.x,z.x+z.s);if(side===1)return Math.abs(t.x-(z.x+z.s))<eps&&over(t.y,t.y+t.s,z.y,z.y+z.s);if(side===2)return Math.abs(t.y-(z.y+z.s))<eps&&over(t.x,t.x+t.s,z.x,z.x+z.s);return Math.abs(t.x+t.s-z.x)<eps&&over(t.y,t.y+t.s,z.y,z.y+z.s)}
function triangles(z,leaves){let b=[];for(let i=0;i<4;i++){let [x0,y0,x1,y1]=sides(z)[i];b.push([x0,y0]);if(leaves.some(t=>t.s<z.s-1e-9&&touches(z,t,i)))b.push([(x0+x1)/2,(y0+y1)/2])}let c=[z.x+z.s/2,z.y+z.s/2];return b.map((p,i)=>[c,p,b[(i+1)%b.length]])}
function runAdaptive(h,tol,method){let leaves=[{x:0,y:0,s:N}],iters=0;while(iters++<20){let selected=new Set();for(let i=0;i<leaves.length;i++){let z=leaves[i];if(z.s<=.25)continue;let ts=triangles(z,leaves),max=Math.max(...ts.map(t=>method==="exact"?exact(t,h):method==="coarse"?coarseBound(t,h,z):sampleBound(t,h)));if(max>tol)selected.add(i);for(let j=0;j<leaves.length;j++){let t=leaves[j];if(t.s*2<z.s-1e-9&&[0,1,2,3].some(side=>touches(z,t,side)))selected.add(i)}}if(!selected.size)break;leaves=leaves.flatMap((z,i)=>selected.has(i)?split(z):[z])}
let ts=leaves.flatMap(z=>triangles(z,leaves)),max=0,bad=0;for(let t of ts){let v=exact(t,h);max=Math.max(max,v);if(v>tol+1e-9)bad++}
return {leaves:leaves.length,tri:ts.length,max,bad,iters,ts}}
function runUniform(h,tol){for(let s=N;s>=.25;s/=2){let ts=[];for(let y=0;y<N;y+=s)for(let x=0;x<N;x+=s)ts.push([[x,y],[x+s,y],[x+s,y+s]],[[x,y],[x+s,y+s],[x,y+s]]);let max=0;for(let t of ts)max=Math.max(max,exact(t,h));if(max<=tol+1e-9||s===.25)return {s,tri:ts.length,max}}}

let results=[];for(let [kind,tol] of [["localized",.012],["ridge",.012],["busy",.035]]){let h=meshHeight(kind),e=runAdaptive(h,tol,"exact"),edges=new Map(),areaSum=0,orientationBad=0,samples=0,bad=0,screenBad=0,maxScreen=0,maxHeight=0,certificateBad=0;
let cross=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
const angle=.55,c=Math.cos(angle),s=Math.sin(angle),amp=.08,fx=900,fy=900;
function world(x,y,h){let u=(x/N-.5)*2,v=(y/N-.5)*2;return [c*u+s*amp*h,v,3-s*u+c*amp*h]}
let zmin=2.2,zmax=4,xxmax=1.2,yymax=1,screenBound=amp*tol*Math.hypot(fx*(s*zmax+xxmax*c),fy*yymax*c)/(zmin*zmin);
for(let t of e.ts){let a=cross(...t);if(a<=0)orientationBad++;areaSum+=a/2;for(let i=0;i<3;i++){let p=t[i],q=t[(i+1)%3],pk=p.join(","),qk=q.join(","),key=pk<qk?pk+"|"+qk:qk+"|"+pk;let item=edges.get(key)??{count:0,boundary:(p[0]===q[0]&&(p[0]===0||p[0]===N))||(p[1]===q[1]&&(p[1]===0||p[1]===N))};item.count++;edges.set(key,item)}
let ph=plane(t,h),cert=exact(t,h);for(let j=0;j<24;j++){let u=rnd(),v=rnd();if(u+v>1){u=1-u;v=1-v}let x=t[0][0]*(1-u-v)+t[1][0]*u+t[2][0]*v,y=t[0][1]*(1-u-v)+t[1][1]*u+t[2][1]*v;let hv=h(x,y),ha=ph(x,y),delta=Math.abs(hv-ha);samples++;maxHeight=Math.max(maxHeight,delta);if(delta>tol+1e-10)bad++;if(delta>cert+1e-10)certificateBad++;
let P=world(x,y,hv),Q=world(x,y,ha),pix=Math.hypot(fx*(P[0]/P[2]-Q[0]/Q[2]),fy*(P[1]/P[2]-Q[1]/Q[2]));maxScreen=Math.max(maxScreen,pix);if(pix>screenBound+1e-10)screenBad++;}}
let edgeBad=[...edges.values()].filter(e=>e.count!==(e.boundary?1:2)).length;results.push({kind,tol,tri:e.tri,edges:edges.size,edgeBad,orientationBad,areaSum,samples,bad,certificateBad,maxHeight,maxScreen,screenBound,screenBad})}console.log(JSON.stringify(results,null,2));