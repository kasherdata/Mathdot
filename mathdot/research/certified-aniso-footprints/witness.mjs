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
let A=arr(6,m=>chain(authored(m))),M=A.map(a=>a.map((x,l)=>metadata(x,N>>l)));
let metaBytes=M.map(a=>sum(a.map(x=>x.bytes))),saturated=sum(M.flat().map(x=>x.bad));
function train(){
 let out=[];for(let m=0;m<6;m++){let base=0,work=0,hits=0;for(let j=0;j<40;j++){let minor=2**(rnd()*3),major=minor*(4+12*rnd()),q=query(rnd(),rnd(),rnd()*TAU,major,minor,"train");base+=q.base;if(q.base<8){work+=q.base;continue}let c=choose(A[m],M[m],q,true);work+=c.reads+(c.ok?c.n:q.base+(c.probe||0));hits+=+c.ok}
 out.push({m,base,work,hits,enabled:work<.95*base&&hits>=4})}return out
}
let trainResult=train(),agg={},violations=0,certs=0,maxBoundRatio=0,maxExactDiff=0,maxClass=0,maxNormal=0,ewaConvergence=0,rows=[];
function stat(a,b){let s=score(a,b);return s}
function bucket(q,m,kind){return m+":"+kind}
function add(key,name,s,work,meta,cert){
 let b=agg[key]||(agg[key]={}),a=b[name]||(b[name]={n:0,sum:arr(7,()=>0),max:arr(7,()=>0),work:0,meta:0,cert:0,shMotion:0,moveN:0});
 a.n++;for(let i=0;i<7;i++){a.sum[i]+=s[i];a.max[i]=Math.max(a.max[i],s[i])}a.work+=work;a.meta+=meta;a.cert+=cert
}
for(let m=0;m<6;m++){
 let queries=[];
 for(let j=0;j<72;j++){let minor=2**(-.5+4*rnd()),major=minor*(1+31*rnd());queries.push(query(rnd(),rnd(),rnd()*TAU,major,minor,"random"))}
 for(let j=0;j<64;j++){let a=j/63,minor=2**(.4+2.2*a),major=minor*(12+4*Math.sin(a*TAU));queries.push(query(.37+.28*a,.38+.07*Math.sin(a*TAU),.27+.6*a,major,minor,"motion"))}
 for(let j=0;j<24;j++){let minor=j%3===0?.7:j%3===1?1.01:4.01,major=minor*(16+j%4*16);queries.push(query(j%2?.4999:.9999,.5+.003*j,.1+j*.21,major,minor,"extreme"))}
 let prev={};
 for(let j=0;j<queries.length;j++){
  let q=queries[j],a=A[m],meta=M[m],ref=exact(a,q),base=mid(a,q,q.base),key=bucket(q,m,q.kind);
  // Independent high-tap midpoint line check; exact reference separate from Gaussian ellipse target.
  if(j%9===0){let h=mid(a,q,512);maxExactDiff=Math.max(maxExactDiff,maxNorm(h,ref))}
  let cheap=(trainResult[m].enabled&&q.base>=8)?choose(a,meta,q,true):{ok:false,reads:0,reason:"import_disabled",n:0};
  let quality=choose(a,meta,q,false);
  for(let c of [cheap,quality])if(c.ok){let e=maxNorm(c.v,ref);certs++;maxBoundRatio=Math.max(maxBoundRatio,e/Math.max(c.E,1e-12));if(e>c.E+1e-8||e>1+1e-8)violations++;let cl=(c.v[8]>=.5)!==(ref[8]>=.5);maxClass+=+cl;maxNormal=Math.max(maxNormal,angle(c.v,ref))}
  let bv=cheap.ok?cheap.v:base,qv=quality.ok?quality.v:base,ev=ellipse(a,q,256),ew=ellipse(a,q,q.base);
  if(j%11===0){let ev2=ellipse(a,q,1024);ewaConvergence=Math.max(ewaConvergence,maxNorm(ev,ev2))}
  // Non-certified successive approximation heuristic: actual spent taps, can miss aliasing.
  let n0=Math.max(1,Math.floor(q.base/2)),h0=mid(a,q,n0),h1=mid(a,q,Math.min(q.base,n0*2)),hv=maxNorm(h0,h1)<.4?h0:base,hw=n0+Math.min(q.base,n0*2)+(hv===base?q.base:0);
  let modes={base:[base,q.base,0,0],cheap:[bv,cheap.ok?cheap.n:q.base+(cheap.probe||0),cheap.reads,+cheap.ok],quality:[qv,quality.ok?quality.n:q.base+(quality.probe||0),quality.reads,+quality.ok],heuristic:[hv,hw,0,0],ewa:[ew,q.base,0,0]};
  for(let [name,[v,w,md,cert]] of Object.entries(modes)){
   add(key,name,stat(v,ref),w,md,cert);add(key,name+"_ellipse",stat(v,ev),w,md,cert);
   if(q.kind==="motion"){let e=shade(v,1.8).map((x,i)=>x-shade(ref,1.8)[i]);let k=key+":"+name;if(prev[k]){let z=agg[key][name];z.shMotion+=sum(e.map((x,i)=>sq(x-prev[k][i])))/3;z.moveN++}prev[k]=e}
  }
  if(j%16===0)rows.push({m,kind:q.kind,base:q.base,cheap:{ok:cheap.ok,n:cheap.n,reads:cheap.reads,E:cheap.E,reason:cheap.reason},quality:{ok:quality.ok,n:quality.n,reads:quality.reads,E:quality.E,reason:quality.reason},lineError:maxNorm(base,ref)})
 }
}
for(let b of Object.values(agg))for(let a of Object.values(b)){a.rms=a.sum.slice(0,5).map(x=>Math.sqrt(x/a.n));a.alphaErrors=a.sum[5];a.meanWork=a.work/a.n;a.meanMetadata=a.meta/a.n;a.motionRms=a.moveN?Math.sqrt(a.shMotion/a.moveN):null;delete a.sum;delete a.shMotion}
return {cfg:{N,C,TILE,SC,tol,materials:6,queriesPerMaterial:160,trainPerMaterial:40,metadataBytes:metaBytes,saturated,formatBytesPerTexel:10},train:trainResult,guard:{certs,violations,maxBoundRatio,maxExactDiff,maxClass,maxNormal,ewaConvergence},agg,rows}
}
if(typeof process!=="undefined"&&process.versions?.node)console.log(JSON.stringify(witness(),null,2));
