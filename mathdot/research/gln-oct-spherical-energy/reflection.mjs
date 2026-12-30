// Original synthetic area-aware octahedral sky mip benchmark.
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const norm=a=>{let n=Math.hypot(...a);return a.map(x=>x/n)};
function oct(u,v){let x=2*u-1,y=2*v-1,z=1-Math.abs(x)-Math.abs(y),t=Math.max(-z,0);x-=t*Math.sign(x);y-=t*Math.sign(y);return norm([x,y,z]);}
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

function hammersley(i,n){let v=0,q=i;for(let k=0;k<32;k++){v=v*.5+(q&1)*.5;q>>>=1;} // this builds reverse wrong if fixed loop after bits
let h=0,x=i,w=.5;while(x){h+=(x&1)*w;w*=.5;x>>>=1;}return [i/n,h];}
function octuv(d){let a=d.map(x=>x/(Math.abs(d[0])+Math.abs(d[1])+Math.abs(d[2])));let x=a[0],y=a[1];if(a[2]<0){x=(1-Math.abs(a[1]))*(a[0]>=0?1:-1);y=(1-Math.abs(a[0]))*(a[1]>=0?1:-1);}return [x*.5+.5,y*.5+.5];}
function sampleMip(chain,d,l){l=Math.min(chain.length-1,Math.max(0,l));let i=Math.floor(l),j=Math.min(i+1,chain.length-1),f=l-i,[u,v]=octuv(d);return bilinear(chain[i],128>>i,u,v)*(1-f)+bilinear(chain[j],128>>j,u,v)*f;}
function ggx(N,r,ns,fn,correct=false){let T=norm(cross(Math.abs(N[1])<.99999?[0,1,0]:[0,0,1],N)),B=cross(N,T),q=r**4,sum=0,w=0;for(let i=0;i<ns;i++){let [u,v]=hammersley(i,ns),phi=2*Math.PI*u,cos=Math.sqrt((1-v)/(1+(q-1)*v)),sin=Math.sqrt(1-cos*cos),z=2*cos*cos-1;if(z<=0)continue;let xx=2*cos*sin*Math.cos(phi),yy=2*cos*sin*Math.sin(phi),d=N.map((a,k)=>z*a+xx*T[k]+yy*B[k]),D=q/(Math.PI*(1+(q-1)*cos*cos)**2),pdf=D/4+.0001,solid=1/(ns*pdf+.0001),texel=4*Math.PI/(128*128);if(correct)texel=J(d)/(128*128);let l=.5*Math.log2(solid/texel);sum+=z*fn(d,l);w+=z;}return sum/w;}
let rows=[];let queries=dirs.concat([[1,0,0],[0,1,0],[0,0,-1],[-.8,.3,.1],[1,-1,1],[-1,-1,-1],[.2,-.4,.8]].map(norm));
for(const [name,f] of env.filter(x=>x[0]!=="constant")){const base=Float64Array.from({length:128*128},(_,i)=>f(oct((i%128+.5)/128,(Math.floor(i/128)+.5)/128)));let chains={};for(let m of ["native","nativeJ","box","centerJ","area"]){let a=[base];for(let n=128;n>1;n>>=1)a.push(down(a[a.length-1],n,m));chains[m]=a;}
for(let N of queries)for(let r of [.12,.3,.65,1]){let n=Math.max(1,Math.floor(256*r/64))*64,ref=ggx(N,r,8192,(d,l)=>f(d)),row={name,N,r,n,ref,errors:{}};for(let m in chains)for(let adjust of [false,true]){let v=ggx(N,r,n,(d,l)=>sampleMip(chains[m],d,l),adjust);row.errors[m+(adjust?"Local":"")]=Math.abs(v-ref);}rows.push(row);}}
let groups={};for(let m of Object.keys(rows[0].errors)){let sum=rows.reduce((s,x)=>s+x.errors[m],0),wins=rows.filter(x=>x.errors[m]<x.errors.native-1e-8).length,losses=rows.filter(x=>x.errors[m]>x.errors.native+1e-8).length;groups[m]={mean:sum/rows.length,wins,losses,max:Math.max(...rows.map(x=>x.errors[m]))};}console.log(JSON.stringify({queries:rows.length,groups,rows}));