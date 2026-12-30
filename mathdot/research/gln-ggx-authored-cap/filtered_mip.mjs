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

// Research-only scalar normalized GGX cap transfer. No external code.
const PI=Math.PI,rad=x=>x*PI/180;
function kernel(t,q){if(t<=0)return 0;let d=q+(1-q)*(1-t)*.5;return t/(d*d);}
function normalizer(q){let a=(1+q)*.5,j=(1-q)/(1+q);if(j<.02){let sum=0,p=1;for(let n=0;n<16;n++){sum+=(n+1)/(n+2)*p;p*=j;}return sum/(a*a);}return (1/(1-j)+Math.log1p(-j)-1)/(j*j*a*a);}
function avg(m,k,q){let dp=q+(1-q)*(1-m-k)*.5,dm=q+(1-q)*(1-m+k)*.5;if(dp<=0||dm<=0)return Infinity;let A=(dp+dm)*.5,B=(dp-dm)*.5;return (m*A-k*B)/Math.pow(dp*dm,1.5);}
function radial(u,c,s,q){return avg(c*u,s*Math.sqrt(Math.max(0,(1-u)*(1+u))),q);}
const [nodes,weights]=[[-.9602898564975363,-.7966664774136267,-.525532409916329,-.1834346424956498,.1834346424956498,.525532409916329,.7966664774136267,.9602898564975363],[.1012285362903763,.2223810344533745,.3137066458778873,.362683783378362,.362683783378362,.3137066458778873,.2223810344533745,.1012285362903763]];
function gl(f,l,r){let c=(l+r)/2,h=(r-l)/2;return h*nodes.reduce((s,x,i)=>s+weights[i]*f(c+x*h),0);}
function glref(f,l,r){let cost=0;function rec(l,r,whole,eps,depth){let c=(l+r)/2,a=gl(f,l,c),b=gl(f,c,r);cost+=16;if(Math.abs(a+b-whole)<=eps||depth>26)return a+b;return rec(l,c,a,eps/2,depth+1)+rec(c,r,b,eps/2,depth+1);}let val=rec(l,r,gl(f,l,r),1e-11,0);return {val,cost:cost+8};}
function interval(l,r,c,s,q){let m0=c*l,m1=c*r,k0=s*Math.sqrt(Math.max(0,(1-r)*(1+r))),k1=s*Math.sqrt(Math.max(0,(1-l)*(1+l)));if(m0-k0<0||m1-k1<0||m1+k1>1||m0+k0>1)return [0,Infinity];return [(r-l)*avg(m0,k0,q),(r-l)*avg(m1,k1,q)];}
function cert(f,l,r,c,s,q,tol,maxCells){let z=normalizer(q),cells=1;let init=interval(l,r,c,s,q),splits=[[l,r,...init]],lo=init[0],hi=init[1];while((!Number.isFinite(hi)||hi-lo>tol*z)&&cells<maxCells){let idx=0;for(let i=1;i<splits.length;i++)if(splits[i][3]-splits[i][2]>splits[idx][3]-splits[idx][2])idx=i;let [a,b]=splits[idx],mid=(a+b)/2;splits.splice(idx,1,[a,mid,...interval(a,mid,c,s,q)],[mid,b,...interval(mid,b,c,s,q)]);cells++;lo=splits.reduce((sum,v)=>sum+v[2],0);hi=splits.reduce((sum,v)=>sum+v[3],0);}
let accept=hi-lo<=tol*z;return {accept,cells,lo:lo/z,hi:hi/z,val:accept?(lo+hi)/(2*z):null};}
function halton(i){let v=0,b=.5;while(i){v+=(i&1)*b;i>>>=1;b*=.5;}return v;}
function capQMC(n,beta,th,q){let c=Math.cos(th),s=Math.sin(th),u0=Math.cos(beta),sum=0;for(let i=0;i<n;i++){let u=u0+(1-u0)*(i+.5)/n,k=s*Math.sqrt(1-u*u),t=c*u+k*Math.cos(2*PI*halton(i));sum+=kernel(t,q);}return (1-u0)*sum/n/normalizer(q);}
function native(n,beta,th,q){let c=Math.cos(th),s=Math.sin(th),cb=Math.cos(beta),sum=0,w=0;for(let i=0;i<n;i++){let u=halton(i),hz=Math.sqrt((1-u)/(1+(q-1)*u)),t=2*hz*hz-1;if(t<=0)continue;let v=Math.sqrt(1-t*t),phi=2*PI*i/n,inside=t*c+v*s*Math.cos(phi)>cb;sum+=t*inside;w+=t;}return sum/w;}

function ringS(t,q){let b=(1-q)*.5;return q*t/(q+b*(1-t));}
function ringT(x,q){let a=(1+q)*.5,b=(1-q)*.5;return a*x/(q+b*x);}
function intT(l,r,q){let a=(1+q)*.5,b=(1-q)*.5;if(b<.02){let s=0,p=1;for(let k=0;k<18;k++){s+=p*(r**(k+2)-l**(k+2))/(k+2);p*=-b/q;}return a*s/q;}let w=r-l,h=b*w/(q+b*l);let ratio;if(Math.abs(h)<.01){let v=h/2,c=h*h;for(let i=3;i<14;i++){v+=((i%2===0)?1:-1)*c/i;c*=h;}ratio=v;}else ratio=1-Math.log1p(h)/h;return a/b*w*(b*l/(q+b*l)+q/(q+b*l)*ratio);}
function frac(t,c,s,cb){if(s<1e-15)return t>=cb?1:0;let k=s*Math.sqrt(Math.max(0,(1-t)*(1+t)));if(k<1e-15)return c*t>=cb?1:0;let d=(cb-c*t)/k;if(d<=-1)return 1;if(d>=1)return 0;return Math.acos(d)/PI;}
function ring(beta,th,q,n){let c=Math.cos(th),s=Math.sin(th),cb=Math.cos(beta),nrm=intT(0,1,q),br=[0,1];for(let angle of [Math.abs(th-beta),th+beta])if(angle<PI/2)br.push(ringS(Math.cos(angle),q));br.sort((a,b)=>a-b);let total=0;
for(let k=1;k<br.length;k++){let l=br[k-1],r=br[k],w=r-l;if(w<=0)continue;let f=frac(ringT((l+r)/2,q),c,s,cb);if(f===0)continue;if(f===1){total+=intT(l,r,q);continue;}
let g=u=>{let a=PI*u/2,xx=l+w*Math.sin(a)**2,dt=w*PI*.5*Math.sin(PI*u),t=ringT(xx,q);return t*frac(t,c,s,cb)*dt;};for(let j=0;j<n;j++)total+=gl(g,j/n,(j+1)/n);}
return total/nrm;}

function hammersley(i,n){let v=0,q=i;for(let k=0;k<32;k++){v=v*.5+(q&1)*.5;q>>>=1;} // this builds reverse wrong if fixed loop after bits
let h=0,x=i,w=.5;while(x){h+=(x&1)*w;w*=.5;x>>>=1;}return [i/n,h];}
function octuv(d){let a=d.map(x=>x/(Math.abs(d[0])+Math.abs(d[1])+Math.abs(d[2])));let x=a[0],y=a[1];if(a[2]<0){x=(1-Math.abs(a[1]))*(a[0]>=0?1:-1);y=(1-Math.abs(a[0]))*(a[1]>=0?1:-1);}return [x*.5+.5,y*.5+.5];}
function sampleMip(chain,d,l){l=Math.min(chain.length-1,Math.max(0,l));let i=Math.floor(l),j=Math.min(i+1,chain.length-1),f=l-i,[u,v]=octuv(d);return bilinear(chain[i],128>>i,u,v)*(1-f)+bilinear(chain[j],128>>j,u,v)*f;}
function ggx(N,r,ns,fn,correct=false){let T=norm(cross(Math.abs(N[1])<.99999?[0,1,0]:[0,0,1],N)),B=cross(N,T),q=r**4,sum=0,w=0;for(let i=0;i<ns;i++){let [u,v]=hammersley(i,ns),phi=2*Math.PI*u,cos=Math.sqrt((1-v)/(1+(q-1)*v)),sin=Math.sqrt(1-cos*cos),z=2*cos*cos-1;if(z<=0)continue;let xx=2*cos*sin*Math.cos(phi),yy=2*cos*sin*Math.sin(phi),d=N.map((a,k)=>z*a+xx*T[k]+yy*B[k]),D=q/(Math.PI*(1+(q-1)*cos*cos)**2),pdf=D/4+.0001,solid=1/(ns*pdf+.0001),texel=4*Math.PI/(128*128);if(correct)texel=J(d)/(128*128);let l=.5*Math.log2(solid/texel);sum+=z*fn(d,l);w+=z;}return sum/w;}

let rows=[];for(let [idx,center] of [[0,[0,0,1]],[1,[1,1,1]],[2,[1,.1,.02]]].map(([i,d])=>[i,norm(d)]))for(let bd of [.25,1,2,5]){let cb=Math.cos(rad(bd)),base=new Float64Array(128*128);
for(let y=0;y<128;y++)for(let x=0;x<128;x++){let m=oct((x+.5)/128,(y+.5)/128);if(dot(m,center)<Math.cos(rad(bd)+.05))continue;let w=0,s=0;for(let j=0;j<32;j++)for(let i=0;i<32;i++){let d=oct((x+(i+.5)/32)/128,(y+(j+.5)/32)/128),a=J(d);s+=(dot(d,center)>cb?1:0)*a;w+=a;}base[y*128+x]=s/w;}
let chain={};for(let m of ["native","centerJ","area"]){let a=[base];for(let n=128;n>1;n>>=1)a.push(down(a[a.length-1],n,m));chain[m]=a;}
let T=norm(cross(Math.abs(center[1])<.9999?[0,1,0]:[0,0,1],center));for(let thd of [0,bd*.5,bd,bd*1.5,bd*3,15,45,80]){let N=center.map((v,i)=>v*Math.cos(rad(thd))+T[i]*Math.sin(rad(thd)));for(let r of [.03,.06,.12,.25,.5,1]){let n=Math.max(1,Math.floor(256*r/64))*64,ref=ring(rad(bd),rad(thd),r**4,128),pred=ring(rad(bd),rad(thd),r**4,1);let row={idx,bd,thd,r,ref,pred,n,errors:{ring:Math.abs(pred-ref)}};for(let m in chain){let v=ggx(N,r,n,(d,l)=>sampleMip(chain[m],d,l));row.errors[m]=Math.abs(v-ref);}rows.push(row);}}}
let groups={};for(let m of Object.keys(rows[0].errors)){let e=rows.map(x=>x.errors[m]);groups[m]={mean:e.reduce((s,x)=>s+x,0)/e.length,max:Math.max(...e),under1e4:e.filter(x=>x<=1e-4).length};}
console.log(JSON.stringify({cases:rows.length,groups,rows}));