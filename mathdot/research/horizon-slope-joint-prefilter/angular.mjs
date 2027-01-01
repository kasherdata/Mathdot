const n=32,tile=4,pi2=2*Math.PI,N=8,qs=Array.from({length:33},(_,i)=>0.02+.78*(i+.5)/33);
const defs=[
["wood",(x,y)=>.065*Math.sin(pi2*x)+.012*Math.sin(pi2*(3*x+y)),(x,y)=>[.065*pi2*Math.cos(pi2*x)+.036*pi2*Math.cos(pi2*(3*x+y)),.012*pi2*Math.cos(pi2*(3*x+y))],pi2*Math.hypot(.101,.012)],
["stone",(x,y)=>.056*Math.sin(pi2*x)*Math.sin(pi2*y)+.021*Math.sin(pi2*(2*x+3*y))+.011*Math.cos(pi2*(5*x-y)),(x,y)=>[.056*pi2*Math.cos(pi2*x)*Math.sin(pi2*y)+.042*pi2*Math.cos(pi2*(2*x+3*y))-.055*pi2*Math.sin(pi2*(5*x-y)),.056*pi2*Math.sin(pi2*x)*Math.cos(pi2*y)+.063*pi2*Math.cos(pi2*(2*x+3*y))+.011*pi2*Math.sin(pi2*(5*x-y))],pi2*Math.hypot(.153,.130)],
["rounded_pits",(x,y)=>.045*Math.pow(Math.sin(pi2*x),4)*Math.pow(Math.cos(pi2*y),4),(x,y)=>[.18*pi2*Math.pow(Math.sin(pi2*x),3)*Math.cos(pi2*x)*Math.pow(Math.cos(pi2*y),4),-.18*pi2*Math.pow(Math.cos(pi2*y),3)*Math.sin(pi2*y)*Math.pow(Math.sin(pi2*x),4)],.18*pi2*3*Math.sqrt(3)/16*Math.SQRT2]];
function sample(h,grad,phi){
 const e=[Math.cos(phi),Math.sin(phi)], all=[];
 for(let sy=0;sy<n;sy+=tile)for(let sx=0;sx<n;sx+=tile){const a=[];for(let y=sy;y<sy+tile;y++)for(let x=sx;x<sx+tile;x++){
 const X=(x+.5)/n,Y=(y+.5)/n,z=h(X,Y),[gx,gy]=grad(X,Y),m=gx*e[0]+gy*e[1],w=1/Math.sqrt(1+gx*gx+gy*gy);let H=Math.max(0,m);
 for(let j=1;j<=256;j++){let rad=j/128;H=Math.max(H,(h(X+e[0]*rad,Y+e[1]*rad)-z)/rad);}
 a.push({m,w,H});
 } all.push(a)}return all;
}
const f=(a,t)=>a.reduce((s,b)=>s+(t>=b.H?b.w*Math.max(0,t-b.m):0),0)/a.length;
function rep(a){
 const s=a.slice().sort((a,b)=>a.H-b.H), groups=[];
 for(let i=0;i<2;i++){let g=s.slice(i*s.length/2,(i+1)*s.length/2);groups.push({l:g[0].H,u:g.at(-1).H,w:g.reduce((s,r)=>s+r.w,0)/a.length,m:g.reduce((s,r)=>s+r.w*r.m,0)/a.length})}
 return{groups,lut:Array.from({length:8},(_,i)=>f(a,i*.8/7))};
}
function bnd(g,t){let lower=0,upper=0,e=0;for(const b of g){if(t>=b.u){const v=t*b.w-b.m;lower+=v;upper+=v;e+=v;}else if(t>=b.l){const v=b.u*b.w-b.m;upper+=v;e+=(b.u>b.l?(t-b.l)/(b.u-b.l):1)*v;}}return[lower,upper,e]}
function interp(lut,t){const j=Math.min(6,Math.floor(t/.8*7)),f=t/.8*7-j;return lut[j]*(1-f)+lut[j+1]*f}
const out=[];
for(const [name,h,grad,G] of defs){
 const baked=Array.from({length:N},(_,i)=>sample(h,grad,pi2*i/N).map(rep));
 for(const frac of [.25,.5]){
 let count=0, violations=0,gate=0,ord=0,hy=0,raw=0,widthAvg=0,nearErr=0,delta=2*G*Math.sin(frac*pi2/N*.5);
 for(let i=0;i<N;i++){
 const a=sample(h,grad,pi2*(i+frac)/N);
 for(let k=0;k<a.length;k++)for(const t of qs){const x=baked[i][k],y=baked[(i+1)%N][k],c=1/Math.sqrt(1+t*t),z=f(a[k],t)*c;
 const b1=bnd(x.groups,t-delta),b2=bnd(x.groups,t+delta),lo=b1[0]*c,hi=b2[1]*c,mid=(lo+hi)*.5,width=hi-lo;
 const baseline=(interp(x.lut,t)*(1-frac)+interp(y.lut,t)*frac)*c;
 if(z<lo-1e-10||z>hi+1e-10)violations++;
 widthAvg+=width;count++; if(width<=.04){gate++;hy+=(mid-z)**2;nearErr+=(baseline-z)**2;}else hy+=(baseline-z)**2;
 raw+=(mid-z)**2;ord+=(baseline-z)**2;
 }
 }
 out.push({name,frac,G,delta,count,violations,gate:gate/count,meanwidth:widthAvg/count,ordinaryRMS:Math.sqrt(ord/count),hybridRMS:Math.sqrt(hy/count),midBoundRMS:Math.sqrt(raw/count),ordinaryRmsAdmitted:Math.sqrt(nearErr/gate)});
 }
}
console.log(JSON.stringify(out,null,2));
