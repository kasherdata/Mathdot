function run(){
let rrseed=43873521,R=()=>((rrseed=Math.imul(rrseed,1664525)+1013904223>>>0)/4294967296);
const X=[-2.930637420257244,-1.981656756695843,-1.157193712446780,-.381186990207322,.381186990207322,1.157193712446780,1.981656756695843,2.930637420257244];
const W=[.0001996040722113676,.017077983007413475,.20780232581489188,.6611470125582413,.6611470125582413,.20780232581489188,.017077983007413475,.0001996040722113676].map(w=>w/Math.sqrt(Math.PI));
const add=(a,b)=>[a[0]+b[0],a[1]+b[1]],mul=(a,b)=>[a[0]*b[0]-a[1]*b[1],a[0]*b[1]+a[1]*b[0]],sc=(a,s)=>[a[0]*s,a[1]*s],norm=a=>Math.hypot(...a);
const pow=(z,m)=>{let a=[1,0];for(let i=0;i<m;i++)a=mul(a,z);return a};
const peak=m=>m?Math.pow(m/Math.E,m/2):1;
const stamp=(x,y,m)=>sc(pow([x,y],m),Math.exp(-.5*(x*x+y*y))/peak(m));
function setup(x,y,a,b,c){let ds=a*c-b*b;if(a<0||c<0||ds<-1e-12*Math.max(1,a*c))return null;ds=Math.max(0,ds);let d=1+a+c+ds,muX=((1+c)*x-b*y)/d,muY=((1+a)*y-b*x)/d;
let vx=(a+ds)/d,vy=(c+ds)/d,cv=b/d;
return {mx:muX,my:muY,vx,vy,cv,amp:Math.exp(-.5*(x*muX+y*muY))/Math.sqrt(d)}}
function exact(x,y,a,b,c,m){let s=setup(x,y,a,b,c),z=[s.mx,s.my],k=[s.vx-s.vy,2*s.cv],U=[1,0],V=z;if(m===0)return sc(U,s.amp);
for(let j=2;j<=m;j++){let T=add(mul(z,V),sc(mul(k,U),j-1));U=V;V=T}return sc(V,s.amp/peak(m))}
function iso(x,y,a,m){let q=1/(1+a);return sc(stamp(x*Math.sqrt(q),y*Math.sqrt(q),m),Math.pow(q,1+m/2))}
function chol(a,b,c){let l=Math.sqrt(Math.max(0,a)),m=l?b/l:0,n=Math.sqrt(Math.max(0,c-m*m));return [l,m,n]}
function quadrature(x,y,a,b,c,m,conditioned,clip=false){let s=conditioned?setup(x,y,a,b,c):{mx:x,my:y,vx:a,vy:c,cv:b,amp:1},[l,n,p]=chol(s.vx,s.cv,s.vy),v=[0,0];
for(let i=0;i<8;i++)for(let j=0;j<8;j++){let u=s.mx+Math.SQRT2*l*X[i],w=s.my+Math.SQRT2*(n*X[i]+p*X[j]),z=conditioned?sc(pow([u,w],m),1/peak(m)):stamp(u,w,m);if(clip&&(Math.abs(u)>1||Math.abs(w)>1))z=[0,0];v=add(v,sc(z,W[i]*W[j]*s.amp))}
return v}
let cases=[]; const f=Math.fround;
for(let family of ["isotropic","rotated","near-delta","wide","rank1"]){for(let t=0;t<256;t++){let m=t%13,theta=R()*Math.PI,u=(R()*2-1)*Math.sqrt(m+1)*3,v=(R()*2-1)*Math.sqrt(m+1)*3,A=10**(R()*3-2),B=A;
if(family==="rotated")B=A*10**(R()*2);
if(family==="near-delta"){A=R()*1e-12;B=1e-9*R()}
if(family==="wide"){A=10+R()*100;B=10+R()*100}
if(family==="rank1"){A=R()*3;B=0}
let a=A*Math.cos(theta)**2+B*Math.sin(theta)**2,c=A*Math.sin(theta)**2+B*Math.cos(theta)**2,b=(A-B)*Math.cos(theta)*Math.sin(theta),L=chol(a,b,c).map(f);if(family==="rank1")L[2]=0;
if(Math.max(Math.abs(L[0]),Math.abs(L[1]),Math.abs(L[2]))>32){t--;continue}
let [l,k,p]=L,x=f(u),y=f(v);a=l*l;b=l*k;c=k*k+p*p;let q=quadrature(x,y,a,b,c,m,true),z=quadrature(x,y,a,b,c,m,false);cases.push({family,input:[x,y,m,0,l,k,p,0],expected:[...q,...z],valid:true});}}
for(let i=0;i<128;i++){let a=cases[i].input.slice();switch(i%8){case 0:a[3]=1;break;case 1:a[3]=2;break;case 2:a[4]=-1;break;case 3:a[6]=-1;break;case 4:a[2]=13;break;case 5:a[2]=2.5;break;case 6:a[5]=40;break;case 7:a[0]=21;break}cases.push({family:"refuse",input:a,expected:[0,0,0,0],valid:false})}
return cases}
console.log(JSON.stringify(run()));