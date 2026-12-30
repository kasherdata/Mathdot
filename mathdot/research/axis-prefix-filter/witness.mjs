// Dependency-free original synthetic materials and anisotropic filtering certificate.
function witness(){
const N=256,C=9,TILE=16,SC=16,TAU=2*Math.PI,tol=[.008,.008,.008,.003,.003,.008,.008,.0008,.01];
let seed=0x7ad16933;const rnd=()=>{seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return (seed>>>0)/4294967296}, arr=(n,f)=>Array.from({length:n},(_,i)=>f(i)),sum=a=>a.reduce((x,y)=>x+y,0),clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),sq=x=>x*x,wrap=x=>x-Math.floor(x);
function authored(m){
 let a=new Float64Array(N*N*C);for(let y=0;y<N;y++)for(let x=0;x<N;x++){let u=(x+.5)/N,v=(y+.5)/N,z=(y*N+x)*C,r=rnd(),f=0,g=0,h=0,dx=0,dy=0,alpha=1,metal=.02;
  // Original periodic analytic height fields, paired slopes for first four; cutout and high-slope controls.
  if(m===0){f=Math.sin(TAU*(2*u+v));g=Math.cos(TAU*v);h=.5+.015*f+.01*g;dx=.08*Math.cos(TAU*(2*u+v));dy=.04*Math.cos(TAU*(2*u+v))-.025*Math.sin(TAU*v)}
  if(m===1){f=Math.sin(TAU*(22*u+2*Math.sin(TAU*2*v)));g=Math.cos(TAU*3*v);h=.5+.006*f+.004*g;dx=.22*Math.cos(TAU*(22*u+2*Math.sin(TAU*2*v)));dy=.04*Math.cos(TAU*(22*u+2*Math.sin(TAU*2*v)))*Math.cos(TAU*2*v)-.02*Math.sin(TAU*3*v)}
  if(m===2){f=Math.sin(TAU*(31*u+17*v));g=Math.cos(TAU*(13*u-29*v));h=.5+.005*f+.004*g;dx=.26*Math.cos(TAU*(31*u+17*v))-.09*Math.sin(TAU*(13*u-29*v));dy=.14*Math.cos(TAU*(31*u+17*v))+.2*Math.sin(TAU*(13*u-29*v));metal=.45}
  if(m===3){f=Math.sin(TAU*(3*u+2*v))*.65+.35*(r*2-1);g=Math.cos(TAU*(17*u-29*v))*.6+.4*(rnd()*2-1);h=.5+.015*f+.012*g;dx=.4*f;dy=.32*g}
  if(m===4){let side=(u<.5)!==(v<.5);f=side?1:-1;g=Math.sin(TAU*22*v);h=side?.65:.35;dx=.22*f;dy=.16*g;alpha=(Math.sin(TAU*5*u)+Math.cos(TAU*7*v)>.15)?1:0;metal=side?.8:.05}
  if(m===5){f=Math.sin(TAU*(9*u+11*v));g=Math.cos(TAU*(17*u-4*v));h=.5+.01*f;dx=.94*f;dy=.71*g;metal=.6}
  let v0=[clamp(.42+.16*f+.07*g),clamp(.3+.11*f-.08*g),clamp(.23+.09*f+.05*g),clamp(.5+.5*dx),clamp(.5+.5*dy),clamp(.48-.2*f+.13*g,.09,1),metal,h,alpha];
  // actual decoded UNORM8 for most signals, UNORM16 height. No block codec in this witness.
  for(let c=0;c<C;c++){let q=c===7?65535:255;a[z+c]=Math.round(clamp(v0[c])*q)/q}
 }return a
}
function mip(A,n){let out=new Float64Array(n*n*C/4);for(let y=0;y<n/2;y++)for(let x=0;x<n/2;x++)for(let c=0;c<C;c++){let a=((2*y)*n+2*x)*C+c,v=(A[a]+A[a+C]+A[a+n*C]+A[a+n*C+C])*.25,q=c===7?65535:255;out[(y*n/2+x)*C+c]=Math.round(v*q)/q}return out}
function chain(a){let z=[a];for(let n=N;n>1;n>>=1)z.push(mip(z[z.length-1],n));return z}
const at=(a,n,x,y,c)=>a[((((y%n)+n)%n)*n+((x%n)+n)%n)*C+c];
function bil(a,n,u,v){let x=u*n-.5,y=v*n-.5,i=Math.floor(x),j=Math.floor(y),f=x-i,g=y-j;return arr(C,c=>(at(a,n,i,j,c)*(1-f)+at(a,n,i+1,j,c)*f)*(1-g)+(at(a,n,i,j+1,c)*(1-f)+at(a,n,i+1,j+1,c)*f)*g)}
function tri(a,u,v,l){l=clamp(l,0,8);let j=Math.floor(l),f=l-j,x=bil(a[j],N>>j,u,v),y=bil(a[Math.min(j+1,8)],N>>Math.min(j+1,8),u,v);return x.map((v,i)=>v*(1-f)+y[i]*f)}
function accumulate(out,a,w){for(let c=0;c<C;c++)out[c]+=w*a[c]}
function mid(a,q,n){let o=arr(C,()=>0);for(let i=0;i<n;i++){let t=(i+.5)/n-.5;accumulate(o,tri(a,q.u+q.ax*t,q.v+q.ay*t,q.lod),1/n)}return o}
function breaks(q,l){
 let n=N>>l,z=[];for(let [x,v] of [[q.u*n-.5,q.ax*n],[q.v*n-.5,q.ay*n]])if(v!==0){let lo=Math.min(x-v/2,x+v/2),hi=Math.max(x-v/2,x+v/2);for(let k=Math.floor(lo)+1;k<hi;k++){let t=(k-x)/v;if(t>-.5&&t<.5)z.push(t)}}return z
}
function exact(a,q){let l=Math.floor(q.lod),k=Math.min(l+1,8),t=[-.5,.5,...breaks(q,l),...breaks(q,k)].sort((a,b)=>a-b),o=arr(C,()=>0);for(let i=1;i<t.length;i++){let h=t[i]-t[i-1];if(h<=0)continue;let b=(t[i]+t[i-1])*.5,d=h/(2*Math.sqrt(3));for(let s of [-1,1])accumulate(o,tri(a,q.u+q.ax*(b+s*d),q.v+q.ay*(b+s*d),q.lod),h*.5)}return o}
// Metadata: max normalized second differences across every cell/adjacent vertex, periodic. Actual uint16 records up-rounded.
function metadata(A,n){
 let grid=Math.max(1,Math.ceil(n/TILE)),o=new Uint16Array(grid*grid*4),bad=0;
 for(let ty=0;ty<grid;ty++)for(let tx=0;tx<grid;tx++){
  let mx=[0,0,0],z=(ty*grid+tx)*4;
  for(let y=ty*TILE;y<Math.min(n,(ty+1)*TILE);y++)for(let x=tx*TILE;x<Math.min(n,(tx+1)*TILE);x++)for(let c=0;c<C;c++){
   let f=(i,j)=>at(A,n,i,j,c),d=(i,j)=>Math.abs(f(i-1,j)-2*f(i,j)+f(i+1,j))/tol[c],e=(i,j)=>Math.abs(f(i,j-1)-2*f(i,j)+f(i,j+1))/tol[c];
   for(let a of [0,1])for(let b of [0,1]){mx[0]=Math.max(mx[0],d(x+a,y+b));mx[1]=Math.max(mx[1],e(x+a,y+b))}
   mx[2]=Math.max(mx[2],Math.abs(f(x,y)-f(x+1,y)-f(x,y+1)+f(x+1,y+1))/tol[c])
  }
  for(let j=0;j<3;j++){let q=Math.ceil(mx[j]*SC+1e-9);if(q>=65535){q=65535;bad++;o[z+3]=1}o[z+j]=q}
 }return {grid,o,bad,bytes:o.byteLength}
}
function boundsFor(meta,q,l){
 let n=N>>l,g=meta.grid,x=q.u*n-.5,y=q.v*n-.5,dx=q.ax*n,dy=q.ay*n,max=[0,0,0],set=new Set();
 // Cells and adjoining boundary vertices. Wrap modulo tile grid (all mips power of two).
 let x0=Math.floor((Math.min(x-dx/2,x+dx/2)-1)/TILE),x1=Math.floor((Math.max(x-dx/2,x+dx/2)+1)/TILE),y0=Math.floor((Math.min(y-dy/2,y+dy/2)-1)/TILE),y1=Math.floor((Math.max(y-dy/2,y+dy/2)+1)/TILE);
 if(n<TILE){x0=x1=y0=y1=0}
 for(let j=y0;j<=y1;j++)for(let i=x0;i<=x1;i++){set.add(((j%g+g)%g)*g+(i%g+g)%g);if(set.size>4)return {refuse:true,reads:4}}
 for(let i of set){if(meta.o[i*4+3])return {refuse:true,reads:set.size};for(let j=0;j<3;j++)max[j]=Math.max(max[j],meta.o[i*4+j]/SC)}
 let xx=Math.abs(dx),yy=Math.abs(dy),v=2*xx*yy*max[2]+xx*(Math.floor(xx)+1)*max[0]+yy*(Math.floor(yy)+1)*max[1];
 return {v,reads:set.size,refuse:false}
}
function bound(M,q){
 let l=Math.floor(q.lod),f=q.lod-l,k=Math.min(l+1,8),a=boundsFor(M[l],q,l),b=f>0?boundsFor(M[k],q,k):{v:0,reads:0,refuse:false};
 return {V:(1-f)*(a.v||0)+f*(b.v||0),reads:a.reads+b.reads,refuse:a.refuse||b.refuse}
}
function maxNorm(a,b){return Math.max(...a.map((x,i)=>Math.abs(x-b[i])/tol[i]))}
function normal(a){let x=2*a[3]-1,y=2*a[4]-1,z=Math.sqrt(Math.max(0,1-x*x-y*y)),l=Math.hypot(x,y,z)||1;return [x/l,y/l,z/l]}
function angle(a,b){let x=normal(a),y=normal(b);return Math.acos(clamp(sum(x.map((v,i)=>v*y[i])),-1,1))*180/Math.PI}
function shade(a,phi){let n=normal(a),L=[.8*Math.cos(phi),.8*Math.sin(phi),.6],H=[L[0]/Math.sqrt(3.2),L[1]/Math.sqrt(3.2),1.6/Math.sqrt(3.2)],nl=clamp(sum(n.map((v,i)=>v*L[i]))),nh=clamp(sum(n.map((v,i)=>v*H[i]))),nv=clamp(n[2]),r=clamp(a[5],.09,1),a2=r**4,k=(r+1)**2/8,D=a2/(Math.PI*sq(nh*nh*(a2-1)+1)),G=nl/(nl*(1-k)+k)*nv/(nv*(1-k)+k);return arr(3,i=>{let F0=.04*(1-a[6])+a[i]*a[6],F=F0+(1-F0)*(1-H[2])**5;return ((1-a[6])*(1-F)*a[i]/Math.PI+Math.min(D*G/Math.max(4*nl*nv,1e-5),16)*F)*nl+.08*a[i]})}
function score(a,b){let sh=0;for(let p of [.31,1.8,3.7,5.2]){let x=shade(a,p),y=shade(b,p);sh+=sum(x.map((u,i)=>sq(u-y[i])))/12}return [sum(a.slice(0,3).map((v,i)=>sq(v-b[i])))/3, sq(angle(a,b)),sq(a[5]-b[5]),sq(a[7]-b[7]),sh,(a[8]>=.5)!==(b[8]>=.5)?1:0,maxNorm(a,b)]}
function ellipse(a,q,n){let o=arr(C,()=>0),w=0,ca=Math.cos(q.theta),sa=Math.sin(q.theta);for(let j=0;j<n;j++){let r=Math.sqrt((j+.5)/n),theta=TAU*wrap(j*.618033988749895),x=Math.cos(theta)*r*q.major/(2*N),y=Math.sin(theta)*r*q.minor/(2*N),p=Math.exp(-2*r*r);accumulate(o,bil(a[0],N,q.u+x*ca-y*sa,q.v+x*sa+y*ca),p);w+=p}return o.map(x=>x/w)}
function query(u,v,theta,major,minor,kind){let d=Math.max(0,major-minor);return {u,v,theta,major,minor,kind,ax:d*Math.cos(theta)/N,ay:d*Math.sin(theta)/N,lod:clamp(Math.log2(Math.max(minor,1)),0,8),base:clamp(Math.ceil(major/Math.max(minor,1)),1,16)}}
function normalSafe(a,e){let r=Math.hypot(2*a[3]-1,2*a[4]-1),dr=2*Math.hypot(tol[3],tol[4])*e,R=r+dr;if(R>=.95)return false;let chord=dr/Math.sqrt(1-R*R);return 2*Math.asin(Math.min(1,chord/2))*180/Math.PI<=2}
function choose(a,M,q,cheap){
 let b=bound(M,q);if(b.refuse)return {ok:false,reads:b.reads,reason:"metadata",n:0};
 let n=1;while(b.V/(8*n*n)>1&&n<64)n*=2;
 let E=b.V/(8*n*n);if(E>1)return {ok:false,reads:b.reads,reason:"precision",n};
 // For cheap path require actual logical savings even charging each metadata read as one material tap.
 if(cheap&&n+b.reads>=q.base)return {ok:false,reads:b.reads,reason:"work",n};
 let v=mid(a,q,n);
 if(!normalSafe(v,E))return {ok:false,reads:b.reads,reason:"normal",n,probe:n};
 if(Math.abs(v[8]-.5)<=tol[8]*E)return {ok:false,reads:b.reads,reason:"alpha",n,probe:n};
 return {ok:true,reads:b.reads,n,v,E}
}

// Sparse row-prefix integral specialist, one authored axis. No engine/driver.
const maxima=arr(C,c=>c===7?65535:255),other=[0,1,2,3,4,5,6,8],F=Math.fround;
function halfEncode(x){if(x===0)return 0;let e=Math.floor(Math.log2(x)),f;if(e<-14){f=Math.round(x/2**-24);return f>=1024?1024:f}f=Math.round((x/2**e-1)*1024);if(f>=1024){e++;f=0}return ((e+15)<<10)|f}
function halfDecode(x){let e=x>>10,f=x&1023;return e===0?f*2**-24:(1+f/1024)*2**(e-15)}
function sampleTex(a,n,x,y,mode){
 let X=x,Y=y;if(mode==="clamp"){X=clamp(x,0,n-1);Y=clamp(y,0,n-1)}
 let i=Math.floor(X),j=Math.floor(Y),f=X-i,g=Y-j,read=(i,j,c)=>a[(((mode==="clamp"?clamp(j,0,n-1):(j%n+n)%n)*n)+(mode==="clamp"?clamp(i,0,n-1):(i%n+n)%n))*C+c];
 return arr(C,c=>(read(i,j,c)*(1-f)+read(i+1,j,c)*f)*(1-g)+(read(i,j+1,c)*(1-f)+read(i+1,j+1,c)*f)*g)
}
function makePrefix(a,n,B,axis){
 let B0=Math.min(B,n),count=n/B0+1,small=n<=128,Z=count*n,lo=new Uint16Array(Z*8),hi=new Uint32Array(Z),par=small?null:new Uint8Array(Z),fp=new Float32Array(Z*C),hp=new Uint16Array(Z*C),pErr=[0,0],maxDiff=0,decodedChecks=0;
 let v=(i,j,c)=>axis===0?at(a,n,i,j,c):at(a,n,j,i,c);
 for(let row=0;row<n;row++){
  let P=arr(C,()=>0);
  for(let x=0;x<=n;x++){
   if(x%B0===0){let k=row*count+x/B0,mask=0;
    for(let j=0;j<8;j++){let c=other[j];lo[k*8+j]=Math.floor(P[c]/2);mask|=(P[c]&1)<<j}
    if(small)hi[k]=(P[7]|(mask<<24))>>>0;else{hi[k]=P[7];par[k]=mask}
    for(let c=0;c<C;c++){
     let q=P[c]/(2*maxima[c]),i=k*C+c;fp[i]=q;hp[i]=halfEncode(q);pErr[0]=Math.max(pErr[0],Math.abs(fp[i]-q)/tol[c]);pErr[1]=Math.max(pErr[1],Math.abs(halfDecode(hp[i])-q)/tol[c])
    }
    let decoded=readInt({lo,hi,par,small,count},x/B0,row);
    for(let c=0;c<C;c++){maxDiff=Math.max(maxDiff,Math.abs(decoded[c]-P[c]));decodedChecks++}
   }
   if(x<n)for(let c=0;c<C;c++)P[c]+=Math.round(v(x,row,c)*maxima[c])+Math.round(v(x+1,row,c)*maxima[c])
  }
 }
 // Global actual decoded directional slopes normalized, tiny import metadata.
 let slope=arr(2,()=>0);
 for(let y=0;y<n;y++)for(let x=0;x<n;x++)for(let c=0;c<C;c++){slope[0]=Math.max(slope[0],Math.abs(at(a,n,x+1,y,c)-at(a,n,x,y,c))/tol[c]);slope[1]=Math.max(slope[1],Math.abs(at(a,n,x,y+1,c)-at(a,n,x,y,c))/tol[c])}
 return {n,B:B0,count,lo,hi,par,small,fp,hp,pErr,slope,maxDiff,decodedChecks,bytes:{int:lo.byteLength+hi.byteLength+(par?par.byteLength:0),f32:Z*48,f16:Z*24},logical:{int:lo.byteLength+hi.byteLength+(par?par.byteLength:0),f32:fp.byteLength,f16:hp.byteLength}}
}
function readInt(P,k,y){let i=y*P.count+k,mask=P.small?P.hi[i]>>>24:P.par[i],h=P.small?(P.hi[i]&0xffffff):P.hi[i],out=arr(C,()=>0);for(let j=0;j<8;j++)out[other[j]]=P.lo[i*8+j]*2+((mask>>j)&1);out[7]=h;return out}
function floatRecord(P,k,y,fmt){let z=(y*P.count+k)*C;return arr(C,c=>fmt==="f32"?P.fp[z+c]:halfDecode(P.hp[z+c]))}
function rowIndices(y,n,mode){let a=mode==="clamp"?clamp(y,0,n-1):y,i=Math.floor(a),f=a-i,fix=j=>mode==="clamp"?clamp(j,0,n-1):(j%n+n)%n;return [fix(i),fix(i+1),f]}
function boundaryPlan(a,b,B,n,mode){
 // a<=b, physical texel center coordinates. Clamp skirts integrated separately.
 let lo=mode==="clamp"?clamp(a,0,n-1):a,hi=mode==="clamp"?clamp(b,0,n-1):b,l=Math.ceil(lo/B)*B,h=Math.floor(hi/B)*B;
 return {lo,hi,l,h,has:h>l,skirt0:mode==="clamp"?Math.max(0,Math.min(b,0)-a):0,skirt1:mode==="clamp"?Math.max(0,b-Math.max(a,n-1)):0}
}
function splitCount(a,b){if(b<=a)return 0;return Math.max(1,Math.ceil(b)-Math.floor(a))}
function costLevel(P,q,l,axis,fmt,mode){
 let n=P.n,x=(axis===0?q.u:q.v)*n-.5,span=Math.abs((axis===0?q.ax:q.ay)*n),a=x-span*.5,b=x+span*.5,z=boundaryPlan(a,b,P.B,n,mode),samples=(z.skirt0>0?1:0)+(z.skirt1>0?1:0),record=0,period=0;
 if(span<=1e-12)return {samples:1,record:0,period:0,span};
 if(z.has){
  samples+=splitCount(z.lo,z.l)+splitCount(z.h,z.hi);
  period=mode==="repeat"?Math.floor(z.h/n)-Math.floor(z.l/n):0;
  record=(fmt==="int"?4:2)+(period!==0?(fmt==="int"?2:1):0)
 }else samples+=splitCount(z.lo,z.hi)
 return {samples,record,period,span}
}
function prefixLevel(A,P,q,l,axis,fmt,mode,useF32){
 let n=P.n,x=(axis===0?q.u:q.v)*n-.5,y=(axis===0?q.v:q.u)*n-.5,span=Math.abs((axis===0?q.ax:q.ay)*n),a=x-span*.5,b=x+span*.5,z=boundaryPlan(a,b,P.B,n,mode),out=arr(C,()=>0),reads=0,records=0;
 const smp=t=>axis===0?sampleTex(A,n,t,y,mode):sampleTex(A,n,y,t,mode);
 function add(v,w){for(let c=0;c<C;c++)out[c]=useF32?F(out[c]+F(F(v[c])*F(w))):out[c]+v[c]*w}
 function piece(a,b){let x=a;while(x<b){let end=Math.min(b,Math.floor(x)+1);if(!(end>x))end=b;add(smp((x+end)*.5),end-x);reads++;x=end}}
 if(span<=1e-12)return {v:smp(x),reads:1,records:0,bound:0};
 if(z.skirt0>0){add(smp(0),z.skirt0);reads++}if(z.skirt1>0){add(smp(n-1),z.skirt1);reads++}
 let bound=0;
 if(z.has){
  piece(z.lo,z.l);piece(z.h,z.hi);
  let k0=mode==="repeat"?Math.floor(z.l/n):0,k1=mode==="repeat"?Math.floor(z.h/n):0,d=k1-k0,b0=(z.l-k0*n)/P.B,b1=(z.h-k1*n)/P.B,[r0,r1,f]=rowIndices(y,n,mode),U,V;
  if(!Number.isInteger(b0)||!Number.isInteger(b1)||b0<0||b1<0||b0>=P.count||b1>=P.count)throw Error("prefix index");
  if(fmt==="int"){
   let diff=r=>{let A=readInt(P,b0,r),B=readInt(P,b1,r),T=d?readInt(P,P.count-1,r):arr(C,()=>0);return arr(C,c=>{let v=B[c]-A[c]+d*T[c];if(!Number.isSafeInteger(v)||v<0||v>=2147483648)throw Error("prefix integer");return v/(2*maxima[c])})};
   U=diff(r0);V=diff(r1);records=4+(d?2:0)
  }else{
   // Model prefix texture fetch with interpolation along row only. Decoded quantization error bounded.
   let mixAt=k=>{let a=floatRecord(P,k,r0,fmt),b=floatRecord(P,k,r1,fmt);return a.map((v,i)=>v*(1-f)+b[i]*f)};
   let A=mixAt(b0),B=mixAt(b1),T=d?mixAt(P.count-1):arr(C,()=>0);
   U=arr(C,c=>B[c]-A[c]+d*T[c]);V=U;f=0;records=2+(d?1:0);bound=(2+Math.abs(d))*P.pErr[fmt==="f32"?0:1]/span
  }
  let I=U.map((v,i)=>useF32?F(F(F(v)*F(1-f))+F(F(V[i])*F(f))):v*(1-f)+V[i]*f);
  add(I,1)
 }else piece(z.lo,z.hi);
 return {v:out.map(v=>useF32?F(v/F(span)):v/span),reads,records,bound}
}
function exactAny(A,q,mode){
 let l=Math.floor(q.lod),f=q.lod-l,z=arr(C,()=>0),N0=N;
 for(let [m,w] of [[l,1-f],[Math.min(l+1,8),f]])if(w>0){
  let n=N>>m,X=q.u*n-.5,Y=q.v*n-.5,dx=q.ax*n,dy=q.ay*n,t=[-.5,.5];
  for(let [x,d] of [[X,dx],[Y,dy]])if(d!==0){let a=Math.min(x-d*.5,x+d*.5),b=Math.max(x-d*.5,x+d*.5);for(let k=Math.floor(a)+1;k<b;k++){let v=(k-x)/d;if(v>-.5&&v<.5)t.push(v)}}
  t.sort((a,b)=>a-b);for(let i=1;i<t.length;i++){let h=t[i]-t[i-1];if(h<=0)continue;let b=(t[i]+t[i-1])/2,s=h/(2*Math.sqrt(3));for(let j of [-1,1])accumulate(z,sampleTex(A[m],n,X+dx*(b+j*s),Y+dy*(b+j*s),mode),w*h*.5)}
 }return z
}
function midAny(A,q,n,mode){let o=arr(C,()=>0),l=Math.floor(q.lod),f=q.lod-l;for(let j=0;j<n;j++){let t=(j+.5)/n-.5;for(let [m,w] of [[l,1-f],[Math.min(l+1,8),f]])if(w>0){let n0=N>>m;accumulate(o,sampleTex(A[m],n0,(q.u+q.ax*t)*n0-.5,(q.v+q.ay*t)*n0-.5,mode),w/n)}}return o}
function prefix(A,P,q,axis,fmt,mode,f32=false){
 let l=Math.floor(q.lod),f=q.lod-l,v=arr(C,()=>0),reads=0,records=0,quant=0,near=0,inst=0,levelCount=0;
 for(let [m,w] of [[l,1-f],[Math.min(l+1,8),f]])if(w>0){let p=P[m],n=p.n,z=prefixLevel(A[m],p,q,m,axis,fmt,mode,f32),cost=costLevel(p,q,m,axis,fmt,mode);if(z.reads!==cost.samples||z.records!==cost.record)throw Error("read charge mismatch");
  for(let c=0;c<C;c++)v[c]=f32?F(v[c]+F(z.v[c]*F(w))):v[c]+w*z.v[c];reads+=z.reads;records+=z.records;quant+=w*z.bound;near+=w*Math.abs((axis===0?q.ay:q.ax)*n)*p.slope[1-axis]/4;inst+=3*z.reads+(fmt==="int"?(p.small?3:4):3)*z.records;levelCount++
 }return {v,reads,records,quant,near,inst,levelCount}
}
let training=[],reports={},ewaChecks=[],motionPrev={},counts={checks:0,integerMax:0,certs:0,violations:0,alphaChanges:0,normalMax:0,maxRatio:0,f32Error:0,wrongAxisRefused:0};
let report=(k,n,s)=>{let z=reports[k]||(reports[k]={});let a=z[n]||(z[n]={n:0,sum:arr(7,()=>0),max:arr(7,()=>0),inst:0,records:0,reads:0,accepted:0,refused:0,reasons:{},motionSum:0,motionN:0});a.n++;for(let i=0;i<7;i++){a.sum[i]+=s.metric[i];a.max[i]=Math.max(a.max[i],s.metric[i])}a.inst+=s.inst;a.records+=s.records;a.reads+=s.reads;a.accepted+=s.accepted;a.refused+=s.refused;if(s.reason)a.reasons[s.reason]=(a.reasons[s.reason]||0)+1;if(s.motion){let k2=k+':'+n,old=motionPrev[k2];if(old){a.motionSum+=sum(s.motion.map((x,i)=>sq(x-old[i])))/3;a.motionN++}motionPrev[k2]=s.motion}};
function eligibility(P,q,axis,fmt,mode,cheap){
 let l=Math.floor(q.lod),f=q.lod-l,near=0,quant=0,inst=0,reads=0,records=0;
 for(let [m,w] of [[l,1-f],[Math.min(l+1,8),f]])if(w>0){let p=P[m],n=p.n,c=costLevel(p,q,m,axis,fmt,mode);near+=w*Math.abs((axis===0?q.ay:q.ax)*n)*p.slope[1-axis]/4;let ee=fmt==="int"?0:p.pErr[fmt==="f32"?0:1];if(c.record)quant+=w*(2+Math.abs(c.period))*ee/Math.max(c.span,1e-12);inst+=3*c.samples+(fmt==="int"?(p.small?3:4):3)*c.record;reads+=c.samples;records+=c.record}
 // Global per-mip slope can be uniform/material constants, charge one logical record (3 inst equivalent) for nonaxis proof.
 if(near>0)inst+=3;
 let E=near+quant;
 if(E>1)return {ok:false,reason:"bound",E,inst:0,records:0,reads:0};
 if(cheap&&inst>=q.base*3)return {ok:false,reason:"cost",E,inst:0,records:0,reads:0};
 return {ok:true,E,inst,records,reads}
}
function candidate(A,P,q,axis,fmt,mode,cheap){
 let g=eligibility(P,q,axis,fmt,mode,cheap);if(!g.ok)return g;
 let z=prefix(A,P,q,axis,fmt,mode,false),E=z.near+z.quant;
 if(E>1+1e-10)throw Error("bound preflight");
 if(!normalSafe(z.v,E))return {...g,ok:false,reason:"normal"};
 if(Math.abs(z.v[8]-.5)<=tol[8]*E)return {...g,ok:false,reason:"alpha"};
 return {...g,ok:true,v:z.v,E}
}
function queryList(train,m){
 let a=[];let n=train?36:108;
 for(let j=0;j<n;j++){
  let kind=j%6===0?"axis":j%6===1?"near":j%6===2?"motion":j%6===3?"rotate":j%6===4?"axis_y":"extreme";
  let minor=2**(rnd()*3),major=minor*(8+24*rnd()),u=rnd(),v=rnd(),theta=0;
  if(kind==="axis")theta=0;
  if(kind==="axis_y")theta=Math.PI/2;
  if(kind==="near")theta=(rnd()-.5)*.045;
  if(kind==="rotate")theta=.3+rnd()*1.2;
  if(kind==="motion"){let t=j/n;u=.33+.3*t;v=.49+.04*Math.sin(t*TAU);theta=.004+.04*t;minor=2**(.5+2*t);major=minor*16}
  if(kind==="extreme"){u=j%2?.9999:.0001;v=.5+.001*j;minor=j%2?1.01:4;major=minor*48;theta=0}
  let q=query(u,v,theta,major,minor,kind);
  if(kind==="axis_y"){q.ax=0;q.ay=(major-minor)/N}
  a.push({q,mode:kind==="motion"?"repeat":j%4===0?"clamp":"repeat"})
 }return a
}
for(let m=0;m<6;m++){
 let A=chain(authored(m)),trainQ=queryList(true,m),testQ=queryList(false,m),best=null,records=[];
 for(let j=1;j<testQ.length;j+=5){let {q,mode}=testQ[j];if(mode!=="repeat")continue;let ref=exactAny(A,q,mode),g=ellipse(A,q,256),h=ellipse(A,q,1024),b=midAny(A,q,q.base,mode);ewaChecks.push({m,kind:q.kind,lineVsEWA:score(ref,h),baselineVsEWA:score(b,h),ewaConvergence:maxNorm(g,h)})}
 for(let axis of [0,1])for(let B of [4,8,16]){
  let P=A.map((a,l)=>makePrefix(a,N>>l,B,axis));
  counts.checks+=sum(P.map(p=>p.decodedChecks));counts.integerMax=Math.max(counts.integerMax,...P.map(p=>p.maxDiff));
  for(let fmt of ["int","f32","f16"]){
   let bytes=sum(P.map(p=>p.bytes[fmt])),logical=sum(P.map(p=>p.logical[fmt])),base=0,work=0,hits=0,guards=0;
   for(let {q,mode} of trainQ){base+=q.base*3;let z=candidate(A,P,q,axis,fmt,mode,true);work+=z.inst+(z.ok?0:q.base*3);hits+=+z.ok;guards+=+(z.reason==="bound")}
   let rec={m,axis,B,fmt,bytes,logical,base,work,hits,guards,enabled:work<.95*base&&hits>=4&&bytes<.5*sum(A.map(a=>a.length/C*10))};records.push(rec);
   if(rec.enabled&&(!best||work/best.base<best.work/best.base))best=rec;
   // Holdout all formats/specs; archive results without selecting on them.
   for(let j=0;j<testQ.length;j++){
    let {q,mode}=testQ[j],ref=exactAny(A,q,mode),baseV=midAny(A,q,q.base,mode),key=m+":"+axis+":"+B+":"+fmt+":"+q.kind;
    let z=candidate(A,P,q,axis,fmt,mode,false),cheap=candidate(A,P,q,axis,fmt,mode,true);
    if(z.ok){let e=maxNorm(z.v,ref);counts.certs++;counts.maxRatio=Math.max(counts.maxRatio,e/Math.max(z.E,1e-12));if(e>z.E+1e-8||e>1+1e-8)counts.violations++;counts.alphaChanges+=(z.v[8]>=.5)!==(ref[8]>=.5);counts.normalMax=Math.max(counts.normalMax,angle(z.v,ref));let f=prefix(A,P,q,axis,fmt,mode,true);counts.f32Error=Math.max(counts.f32Error,maxNorm(f.v,z.v))}
    if((q.kind==="axis_y"&&axis===0)||(q.kind==="axis"&&axis===1))counts.wrongAxisRefused+=+(!z.ok);
    let qv=z.ok?z.v:baseV,cv=cheap.ok?cheap.v:baseV;let errMotion=v=>q.kind==="motion"?shade(v,1.8).map((x,i)=>x-shade(ref,1.8)[i]):null;
    report(key,"base",{metric:score(baseV,ref),inst:q.base*3,records:0,reads:q.base,accepted:0,refused:0,motion:errMotion(baseV)});
    report(key,"quality",{metric:score(qv,ref),inst:z.inst+(z.ok?0:q.base*3),records:z.records,reads:z.reads+(z.ok?0:q.base),accepted:+z.ok,refused:+!z.ok,reason:z.reason,motion:errMotion(qv)});
    report(key,"cheap",{metric:score(cv,ref),inst:cheap.inst+(cheap.ok?0:q.base*3),records:cheap.records,reads:cheap.reads+(cheap.ok?0:q.base),accepted:+cheap.ok,refused:+!cheap.ok,reason:cheap.reason,motion:errMotion(cv)});
    // independent exact-axis projected target check, integer prefix regardless of guard; every 12 queries.
    if(fmt==="int"&&j%12===0){let k={...q,ax:axis===0?q.ax:0,ay:axis===1?q.ay:0},r=exactAny(A,k,mode),v=prefix(A,P,k,axis,fmt,mode,false).v;
     if(maxNorm(r,v)>1e-8)throw Error("exact axis prefix mismatch");counts.integerMax=Math.max(counts.integerMax,maxNorm(r,v))}
   }
  }
 }
 training.push({m,records,best});
}
for(let [k,z] of Object.entries(reports))for(let a of Object.values(z)){a.rms=a.sum.slice(0,5).map(v=>Math.sqrt(v/a.n));a.alpha=a.sum[5];a.inst/=a.n;a.records/=a.n;a.reads/=a.n;a.motionRms=a.motionN?Math.sqrt(a.motionSum/a.motionN):null;delete a.motionSum;delete a.sum}
return {cfg:{N,C,tol,materials:6,trainPerMaterial:36,holdoutPerMaterial:108,strides:[4,8,16],formats:["int","f32","f16"],address:["clamp","repeat"],sampleGroups:3,reference:"exact axis-split bilinear line, not EWA"},counts,training,reports,ewaChecks}
}
if(typeof process!=="undefined"&&process.versions?.node)console.log(JSON.stringify(witness(),null,2));
