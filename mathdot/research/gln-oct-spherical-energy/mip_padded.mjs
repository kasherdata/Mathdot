// Original synthetic area-aware octahedral sky mip benchmark.
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const norm=a=>{let n=Math.hypot(...a);return a.map(x=>x/n)};
function octRaw(u,v){let x=2*u-1,y=2*v-1,z=1-Math.abs(x)-Math.abs(y),t=Math.max(-z,0);x-=t*Math.sign(x);y-=t*Math.sign(y);return norm([x,y,z]);}
 function oct(u,v){let x=(u-.5)*2/.8,y=(v-.5)*2/.8,mx=Math.abs(x)>=1,my=Math.abs(y)>=1;x=2*Math.max(-1,Math.min(1,x))-x;y=2*Math.max(-1,Math.min(1,y))-y;if(my)x=-x;if(mx)y=-y;return octRaw((x+1)/2,(y+1)/2);}
const J=d=>4*(Math.abs(d[0])+Math.abs(d[1])+Math.abs(d[2]))**3;
const approx=d=>1/(1+Math.abs(d[2]))**3;
const tri=(a,b,c)=>2*Math.atan2(Math.abs(dot(a,cross(b,c))),1+dot(a,b)+dot(b,c)+dot(c,a));
function solid(x,y,n){let c=oct((x+.5)/n,(y+.5)/n),p=[oct(x/n,y/n),oct((x+1)/n,y/n),oct((x+1)/n,(y+1)/n),oct(x/n,(y+1)/n)];return p.reduce((s,a,i)=>s+tri(c,a,p[(i+1)%4]),0);}
function areaGrid(n){return Float64Array.from({length:n*n},(_,i)=>solid(i%n,Math.floor(i/n),n));}
const cl=(x,n)=>Math.min(n-1,Math.max(x,0));
function bilinear(a,n,u,v){let x=u*n-.5,y=v*n-.5,ix=Math.floor(x),iy=Math.floor(y),fx=x-ix,fy=y-iy;let f=(i,j)=>a[cl(j,n)*n+cl(i,n)];return (1-fy)*((1-fx)*f(ix,iy)+fx*f(ix+1,iy))+fy*((1-fx)*f(ix,iy+1)+fx*f(ix+1,iy+1));}
function down(a,n,mode){const m=n/2,out=new Float64Array(m*m),area=mode==='area'?areaGrid(n):null;
for(let y=0;y<m;y++)for(let x=0;x<m;x++){let vals=[],w=[];if(mode==='area'||mode==='box'||mode==='centerJ'){for(let j=0;j<2;j++)for(let i=0;i<2;i++){let k=(2*y+j)*n+2*x+i;vals.push(a[k]);w.push(mode==='area'?area[k]:mode==='centerJ'?J(oct((2*x+i+.5)/n,(2*y+j+.5)/n)):1);}}else{
for(let j of [-.375,.375])for(let i of [-.375,.375]){let u=(x+.5+i)/m,v=(y+.5+j)/m,d=oct(u,v);vals.push(bilinear(a,n,u,v));w.push(mode==='native'?approx(d):J(d));}}
let sum=w.reduce((s,v)=>s+v,0);out[y*m+x]=vals.reduce((s,v,i)=>s+v*(mode==='native'||mode==='nativeJ'?.5*w[i]/sum+.125:w[i]/sum),0);}
return out;}
let dirs=[[0,0,1],[1,1,1],[1,0.1,.02],[-.05,-.05,-1],[.18,.9,-.3]].map(norm);
const env=[
["constant",d=>2],
["gradient",d=>.1+2*(d[2]+1)+.3*d[0]],
...dirs.map((c,i)=>["sun"+i,d=>.03+40*Math.exp(180*(dot(d,c)-1))]),
["lobes",d=>.1+dirs.reduce((s,c,i)=>s+(i+1)*Math.exp(25*(dot(d,c)-1)),0)],
["stripe",d=>.1+3*(.5+.5*Math.sin(d[0]*60))*Math.max(0,d[2])],
["checker",d=>.1+3*((Math.sin(45*d[0])*Math.sin(45*d[1]))>0?1:0)]];
const Ns=[80,40,20,10],modes=["native","nativeJ","box","centerJ","area"],rows=[];
const weights=Object.fromEntries([160,...Ns].map(n=>[n,areaGrid(n).map((v,i)=>{let x=i%n,y=Math.floor(i/n),b=n/10;return x>=b&&x<n-b&&y>=b&&y<n-b?v:0;})]));
let integrals=Object.fromEntries(Object.entries(weights).map(([n,a])=>[n,a.reduce((s,v)=>s+v,0)]));
for(const [name,f] of env){let base=Float64Array.from({length:160*160},(_,i)=>f(oct((i%160+.5)/160,(Math.floor(i/160)+.5)/160))),a=Object.fromEntries(modes.map(m=>[m,base]));let baseEnergy=base.reduce((s,v,i)=>s+v*weights[160][i],0);for(let n of Ns){for(let m of modes)a[m]=down(a[m],n*2,m);let r=new Float64Array(n*n);
for(let y=n/10;y<n-n/10;y++)for(let x=n/10;x<n-n/10;x++){let s=0,w=0;for(let j=0;j<24;j++)for(let i=0;i<24;i++){let d=oct((x+(i+.5)/24)/n,(y+(j+.5)/24)/n),jv=J(d);s+=f(d)*jv;w+=jv;}r[y*n+x]=s/w;}
let refEnergy=r.reduce((s,v,i)=>s+v*weights[n][i],0);
const row={name,n,baseEnergy,refEnergy,modes:{}};for(let m of modes){let abs=0,sq=0,max=0,energy=0;for(let i=0;i<r.length;i++){let e=Math.abs(a[m][i]-r[i]);abs+=e*weights[n][i];sq+=e*e*weights[n][i];if(weights[n][i]>0)max=Math.max(max,e);energy+=a[m][i]*weights[n][i];}row.modes[m]={mae:abs/(4*Math.PI),rmse:Math.sqrt(sq/(4*Math.PI)),max,energy,relEnergy:Math.abs(energy-refEnergy)/refEnergy,relativeBaseEnergy:Math.abs(energy-baseEnergy)/baseEnergy};}rows.push(row);}}
let groups={};for(let m of modes){let a=rows.filter(x=>x.name!=="constant").map(x=>x.modes[m]);groups[m]={meanMAE:a.reduce((s,x)=>s+x.mae,0)/a.length,meanEnergyError:a.reduce((s,x)=>s+x.relEnergy,0)/a.length,wins:rows.filter(x=>x.modes[m].mae<x.modes.native.mae-1e-10).length,losses:rows.filter(x=>x.modes[m].mae>x.modes.native.mae+1e-10).length,maxEnergyConservation:Math.max(...a.map(x=>x.relativeBaseEnergy))};}
console.log(JSON.stringify({integrals,groups,rows}));