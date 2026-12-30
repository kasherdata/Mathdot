// Dependency-free deterministic texture residency witness. Original synthetic materials.
// Run with node witness.mjs; also pure V8. No engine, hardware, external files or packages.
function witness(){
const N=128,P=32,G=4,S=P+2*G,M=6,K=M*20,W=64,H=36,T=72;
const B=[0,.5,1,1.5,2], LIGHT=[.29,2.1,4.35], TAU=Math.PI*2;
let seed=0x3456789a;const rnd=()=>{seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return (seed>>>0)/4294967296};
const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)), wrap=x=>x-Math.floor(x), sq=x=>x*x;
const srgb=x=>x<=.0031308?12.92*x:1.055*x**(1/2.4)-.055,lin=x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4;
const arr=(n,f)=>Array.from({length:n},(_,i)=>f(i)), sum=a=>a.reduce((x,y)=>x+y,0);
function make(m){
 let a=new Float64Array(N*N*8);for(let y=0;y<N;y++)for(let x=0;x<N;x++){
  let u=(x+.5)/N,v=(y+.5)/N, q=(y*N+x)*8;
  let wave=Math.sin(TAU*(m===0?2*u+v:m===1?21*u+2*Math.sin(TAU*v):m===2?13*v+5*u:m===3?33*u+29*v:m===4?7*u+2*v:47*u-17*v));
  let e=Math.cos(TAU*(m===0?2*v:m===1?3*v:m===2?9*u:m===3?17*u-19*v:m===4?5*v:31*v+4*u));
  let tex=.55*wave+.35*e+.1*(rnd()*2-1), h=m===0?.015:m===1?.16:m===2?.38:m===3?.25:m===4?.05:.42;
  const nx=h*wave,ny=h*e*(m%2?.8:.35);
  a.set([clamp(.28+.06*m+(m===0?.014:.12)*tex),clamp(.25+.035*m+.08*tex),clamp(.21+.023*m+.07*tex),.5+.5*nx,.5+.5*ny,clamp(.42+.045*m+.23*tex,.09,1),m===5?.65:.04*m,clamp(.79+.1*e)],q)
 }return a;
}
function mip(a,n){let z=new Float64Array(n*n*2);for(let y=0;y<n/2;y++)for(let x=0;x<n/2;x++)for(let c=0;c<8;c++)z[(y*n/2+x)*8+c]=(a[(2*y*n+2*x)*8+c]+a[(2*y*n+2*x+1)*8+c]+a[((2*y+1)*n+2*x)*8+c]+a[((2*y+1)*n+2*x+1)*8+c])/4;return z}
function chain(a){let L=[a];for(let n=N;n>1;n>>=1)L.push(mip(L[L.length-1],n));return L}
function rgb565(v){return Math.round(clamp(v[0])*31)*2048+Math.round(clamp(v[1])*63)*32+Math.round(clamp(v[2])*31)}
function from565(x){return [(x>>11)/31,((x>>5)&63)/63,(x&31)/31]}
function bc1Pal(a,b){let u=from565(a),v=from565(b);return [u,v,u.map((x,i)=>(2*x+v[i])/3),u.map((x,i)=>(x+2*v[i])/3)]}
function byte(a,i){return a[i]|(a[i+1]<<8)}
function bc1Enc(px){
 let lo=[1,1,1],hi=[0,0,0];for(let p of px)for(let k=0;k<3;k++){lo[k]=Math.min(lo[k],p[k]);hi[k]=Math.max(hi[k],p[k])}
 let a=rgb565(hi),b=rgb565(lo);if(a<=b){if(b<65535)a=b+1;else b=a-1}
 let pal=bc1Pal(a,b),out=new Uint8Array(8);out[0]=a&255;out[1]=a>>8;out[2]=b&255;out[3]=b>>8;
 for(let i=0;i<16;i++){let best=0,err=Infinity;for(let j=0;j<4;j++){let v=sum(pal[j].map((x,k)=>sq(x-px[i][k])));if(v<err){err=v;best=j}}out[4+(i>>2)]|=best<<((i&3)*2)}return out
}
function bc4Pal(a,b){let p=[a/255,b/255];for(let i=1;i<=6;i++)p.push(((7-i)*a+i*b)/(7*255));return p}
function bc4Enc(px){
 let a=Math.round(Math.max(...px)*255),b=Math.round(Math.min(...px)*255);if(a<=b){if(b<255)a=b+1;else b=a-1}
 let pal=bc4Pal(a,b),out=new Uint8Array(8);out[0]=a;out[1]=b;
 for(let i=0;i<16;i++){let k=0,e=Infinity;for(let j=0;j<8;j++){let d=Math.abs(px[i]-pal[j]);if(d<e){e=d;k=j}}
  for(let j=0;j<3;j++){let bit=i*3+j;out[2+(bit>>3)]|=((k>>j)&1)<<(bit&7)}
 }return out
}
function bc1Read(a,i){let p=bc1Pal(byte(a,0),byte(a,2));return p[(a[4+(i>>2)]>>((i&3)*2))&3]}
function bc4Read(a,i){let k=0;for(let j=0;j<3;j++){let bit=i*3+j;k|=((a[2+(bit>>3)]>>(bit&7))&1)<<j}return bc4Pal(a[0],a[1])[k]}
function encode(A,n){
 let nb=Math.ceil(n/4),raw=new Uint8Array(nb*nb*32),decoded=new Float64Array(n*n*8);
 for(let by=0;by<nb;by++)for(let bx=0;bx<nb;bx++){
  let px=arr(16,i=>{let x=Math.min(n-1,bx*4+(i&3)),y=Math.min(n-1,by*4+(i>>2));return A.subarray((y*n+x)*8,(y*n+x+1)*8)}),q=(by*nb+bx)*32;
  raw.set(bc1Enc(px.map(a=>[srgb(a[0]),srgb(a[1]),srgb(a[2])])),q);raw.set(bc4Enc(px.map(a=>a[3])),q+8);raw.set(bc4Enc(px.map(a=>a[4])),q+16);raw.set(bc1Enc(px.map(a=>[a[7],a[5],a[6]])),q+24);
  for(let i=0;i<16;i++){let x=bx*4+(i&3),y=by*4+(i>>2);if(x>=n||y>=n)continue;
   let c=bc1Read(raw.subarray(q,q+8),i).map(lin),nx=bc4Read(raw.subarray(q+8,q+16),i),ny=bc4Read(raw.subarray(q+16,q+24),i),o=bc1Read(raw.subarray(q+24,q+32),i);decoded.set([...c,nx,ny,o[1],o[2],o[0]],(y*n+x)*8)
  }
 }return {a:decoded,n,bytes:raw.length};
}
function tile(a,n,x,y){let z=new Float64Array(S*S*8);for(let j=0;j<S;j++)for(let i=0;i<S;i++){let u=(x*P+i-G+n)%n,v=(y*P+j-G+n)%n;z.set(a.subarray((v*n+u)*8,(v*n+u+1)*8),(j*S+i)*8)}return encode(z,S)}
function bil(A,n,x,y,repeat){
 let i=Math.floor(x),j=Math.floor(y),f=x-i,g=y-j;const at=(k,l,c)=>A[(((repeat?(l+n)%n:l)*n)+(repeat?(k+n)%n:k))*8+c];
 if(!repeat&&(i<0||i+1>=n||j<0||j+1>=n))throw Error("gutter invalid");
 return arr(8,c=>(at(i,j,c)*(1-f)+at(i+1,j,c)*f)*(1-g)+(at(i,j+1,c)*(1-f)+at(i+1,j+1,c)*f)*g)
}
function level(M,u,v,l,virtual){
 let n=N>>l;if(virtual&&l<2){let x=Math.floor(wrap(u)*n/P),y=Math.floor(wrap(v)*n/P),k=n/P;return bil(M[l][y*k+x].a,S,wrap(u)*n-.5-x*P+G,wrap(v)*n-.5-y*P+G,false)}
 let a=virtual?M[l].a:M[l];return bil(a,n,wrap(u)*n-.5,wrap(v)*n-.5,true)
}
function trilinear(M,u,v,lod,virtual,fine=0){
 let l=clamp(Math.max(lod,fine),0,7),j=Math.floor(l),f=l-j,x=level(M,u,v,j,virtual),y=level(M,u,v,Math.min(j+1,7),virtual);return x.map((v,i)=>v*(1-f)+y[i]*f)
}
function ids(m,u,v){let x=Math.floor(wrap(u)*4),y=Math.floor(wrap(v)*4),p=m*20+5*((y>>1)*2+(x>>1));return [p,p+1+(y&1)*2+(x&1)]}
function normal(a){let x=2*a[3]-1,y=2*a[4]-1,z=Math.sqrt(Math.max(0,1-x*x-y*y)),l=Math.hypot(x,y,z)||1;return [x/l,y/l,z/l]}
function shade(a,phi){let n=normal(a),L=[.8*Math.cos(phi),.8*Math.sin(phi),.6],H=L.map((x,i)=>(x+(i===2?1:0))/Math.sqrt(3.2)),nl=clamp(sum(n.map((x,i)=>x*L[i]))),nh=clamp(sum(n.map((x,i)=>x*H[i]))),nv=clamp(n[2]),rough=clamp(a[5],.09,1),r=rough**4,k=(rough+1)**2/8,D=r/(Math.PI*sq(nh*nh*(r-1)+1)),g=nl/(nl*(1-k)+k)*nv/(nv*(1-k)+k),vh=H[2];return arr(3,i=>{let F0=.04*(1-a[6])+a[i]*a[6],F=F0+(1-F0)*(1-vh)**5;return ((1-a[6])*(1-F)*a[i]/Math.PI+Math.min(D*g/Math.max(4*nl*nv,1e-5),16)*F)*nl+.08*a[i]*a[7]})}
function metric(a,b){let sh=0;for(let p of LIGHT){let x=shade(a,p),y=shade(b,p);sh+=sum(x.map((v,i)=>sq(v-y[i])))/(3*LIGHT.length)}let n=normal(a),m=normal(b),ne=sum(n.map((v,i)=>sq(v-m[i])))/3,r=sq(a[5]-b[5]);return [sh,ne,r,sh+.025*ne+.01*r]}
let M0=arr(M,m=>chain(make(m))),D=M0.map(a=>a.map((p,l)=>l<2?arr(((N>>l)/P)**2,i=>tile(p,N>>l,i%((N>>l)/P),Math.floor(i/((N>>l)/P)))):encode(p,N>>l)));
let payload=D[0][0][0].bytes,tail=sum(D[0].slice(2).map(x=>x.bytes)),align=0,alignN=0;
for(let m=0;m<M;m++)for(let l=0;l<2;l++){let n=N>>l,full=encode(M0[m][l],n);for(let q=0;q<256;q++){let u=rnd(),v=rnd(),a=bil(full.a,n,u*n-.5,v*n-.5,true),b=level(D[m],u,v,l,true);align=Math.max(align,...a.map((x,i)=>Math.abs(x-b[i])));alignN++}}
let table=arr(K,()=>new Float64Array(B.length));
for(let m=0;m<M;m++)for(let y=0;y<4;y++)for(let x=0;x<4;x++)for(let j=0;j<B.length;j++){
 let v0=0,v1=0;for(let a=0;a<10;a++)for(let b=0;b<10;b++){let u=(x+(a+.5)/10)/4,v=(y+(b+.5)/10)/4,l=B[j],r=trilinear(M0[m],u,v,l,false),e=arr(3,f=>metric(trilinear(D[m],u,v,l,true,f),r)[3]);v0+=e[2]-e[1];v1+=e[1]-e[0]}
 let [p,c]=ids(m,(x+.5)/4,(y+.5)/4);table[p][j]+=v0/400;table[c][j]=v1/100
}
// Explicit front-facing stalls + ground; nearer opaque rectangle wins.
let sc=[];for(let i=0;i<9;i++){let z=2+i*2.7;for(let side of [-1,1])sc.push({x:side*(2.1+.5*Math.sin(i)),y:1.3,z,w:1.15,h:1.3,m:(i+(side>0?2:0))%M,r:1+(i%3===0?1:0),off:.13*i});sc.push({x:Math.sin(i*2)*.9,y:2.6,z:z+.4,w:.55,h:.5,m:(i+3)%M,r:1,off:.21*i})}
sc.push({x:0,y:2,z:27,w:8,h:3,m:2,r:2,off:0});
function query(path,t,x,y){
 let a=t/(T-1),cx=path===0?.7*Math.sin(a*8):.8*Math.sin(t*.68),cz=path===0?-1+18*a:t<T/2?2.5:13.5,cy=1.65,yaw=path===0?.18*Math.sin(a*11):.44*Math.sin(t*.49),ux=(x+.5-W/2)/(H/2)*.62,vy=(H/2-y-.5)/(H/2)*.62-.1;
 let c=Math.cos(yaw),s=Math.sin(yaw),dx=s+ux*c,dz=c-ux*s,dy=vy,best=Infinity,out=null;
 // desired texture mip from analytic UV derivatives with proxy-to-540p scale.
 let delta=2*.62/H;
 for(let p of sc){let h=(p.z-cz)/dz;if(!(h>0&&h<best))continue;let xx=cx+h*dx,yy=cy+h*dy;if(Math.abs(xx-p.x)>p.w||Math.abs(yy-p.y)>p.h)continue;
  let dh=h*s/dz, ddx=(h*c+dh*dx)/(2*p.w)*p.r*delta, ddy=dh*dy/(2*p.h)*p.r*delta, dv=h/(2*p.h)*p.r*delta;
  best=h;out=[p.m,wrap((xx-p.x+p.w)/(2*p.w)*p.r+p.off),wrap((p.y+p.h-yy)/(2*p.h)*p.r+p.off),Math.log2(Math.max(Math.hypot(ddx,ddy),Math.abs(dv))*N*H/540||1e-8)]
 }
 if(dy<0){let h=-cy/dy;if(h<best){let xx=cx+h*dx,zz=cz+h*dz;if(Math.abs(xx)<8&&zz>-3&&zz<28){let ddx=h*c*delta/4,ddz=-h*s*delta/4,dh=cy/(dy*dy)*delta;out=[0,wrap(xx/4),wrap(zz/4),Math.log2(Math.max(Math.hypot(ddx,ddz),Math.hypot(dx*dh,dz*dh)/4)*N*H/540||1e-8)]}}}return out
}
function frame(path,t){
 let q=new Float64Array(K),d=new Float64Array(K),pred=new Float64Array(K),base=new Float64Array(4),gains=arr(K,()=>new Float64Array(4)),pix=[];
 for(let y=0;y<H;y++)for(let x=0;x<W;x++){
  let p=query(path,t,x,y);if(!p)continue;let [m,u,v,l]=p,[pa,ch]=ids(m,u,v),ref=trilinear(M0[m],u,v,l,false),s=arr(3,f=>trilinear(D[m],u,v,l,true,f)),e=s.map(a=>metric(a,ref));for(let i=0;i<4;i++){base[i]+=e[2][i];gains[pa][i]+=e[2][i]-e[1][i];gains[ch][i]+=e[1][i]-e[0][i]}
  q[pa]+=e[2][3]-e[1][3];q[ch]+=e[1][3]-e[0][3];d[pa]+=Math.max(0,2-Math.max(1,l));d[ch]+=Math.max(0,1-Math.max(0,l));
  let a=clamp(l,0,2)*2,j=Math.floor(a),f=a-j,k=Math.min(j+1,4);pred[pa]+=table[pa][j]*(1-f)+table[pa][k]*f;pred[ch]+=table[ch][j]*(1-f)+table[ch][k]*f;
  pix.push([pa,ch,metric(s[0],s[1])[3],metric(s[0],s[2])[3],metric(s[1],s[2])[3]])
 }return {q,d,pred,base,gains,pix,vis:pix.length}
}
let masks=[0,...arr(16,i=>1|(i<<1))];
const popcount=x=>{let n=0;while(x){n+=x&1;x>>=1}return n};
function solve(v,old,cap,up,lock,pen=0){
 let groups=v.length/5,U=up+1,n=(cap+1)*U,dp=new Float64Array(n).fill(-Infinity);dp[0]=0;let trace=arr(groups,()=>new Uint8Array(n));
 for(let g=0;g<groups;g++){let nxt=new Float64Array(n).fill(-Infinity);
  for(let mask of masks){if((mask&lock[g])!==lock[g])continue;let b=popcount(mask),u=popcount(mask&~old[g]),drop=popcount(old[g]&~mask);if(b>cap||u>up)continue;let s=-pen*(u+.35*drop);for(let j=0;j<5;j++)if(mask&(1<<j))s+=v[g*5+j];
   for(let i=0;i+b<=cap;i++)for(let k=0;k+u<=up;k++){let z=dp[i*U+k]+s,ix=(i+b)*U+k+u;if(z>nxt[ix]){nxt[ix]=z;trace[g][ix]=mask}}
  }dp=nxt
 }let idx=0;for(let i=1;i<n;i++)if(dp[i]>dp[idx])idx=i;let val=dp[idx],b=Math.floor(idx/U),u=idx%U,chosen=arr(groups,()=>0);if(!Number.isFinite(val))return null;
 for(let g=groups-1;g>=0;g--){let m=trace[g][b*U+u];chosen[g]=m;b-=popcount(m);u-=popcount(m&~old[g])}if(b||u)throw Error("trace");
 return {chosen,val}
}
function guard(){
 let max=0,checks=0;for(let i=0;i<300;i++){let v=arr(10,()=>rnd()*2-1),o=arr(2,()=>masks[Math.floor(rnd()*17)]),lock=o.map(m=>m&Math.floor(rnd()*32)),cap=2+Math.floor(rnd()*9),up=Math.floor(rnd()*7),pen=rnd()*.2,best=-Infinity;
 for(let a of masks)for(let b of masks){let x=[a,b];if(popcount(a)+popcount(b)>cap||popcount(a&~o[0])+popcount(b&~o[1])>up||x.some((m,i)=>(m&lock[i])!==lock[i]))continue;let s=0;for(let j=0;j<2;j++){s-=pen*(popcount(x[j]&~o[j])+.35*popcount(o[j]&~x[j]));for(let k=0;k<5;k++)if(x[j]&(1<<k))s+=v[j*5+k]}best=Math.max(best,s)}
 let r=solve(v,o,cap,up,lock,pen);if(!Number.isFinite(best)){if(r!==null)throw Error("infeasible")}else{if(!r)throw Error("feasible");max=Math.max(max,Math.abs(r.val-best));if(max>1e-10)throw Error("DP");checks++}
 }return {checks,max,refused:300-checks}
}
const contains=(s,p)=>(s[Math.floor(p/5)]&(1<<(p%5)))!==0;
function finest(s,p,c){return contains(s,c)?0:contains(s,p)?1:2}
function loss(f,s){let a=Array.from(f.base);for(let p=0;p<K;p++)if(contains(s,p))for(let k=0;k<4;k++)a[k]-=f.gains[p][k];return a}
function pop(f,old,s){let e=0;for(let [p,c,a,b,d] of f.pix){let i=finest(s,p,c),j=finest(old,p,c);if(i===j)continue;let lo=Math.min(i,j),hi=Math.max(i,j);e+=lo===0?(hi===1?a:b):d}return e}
function run(F,cap,mode,hold){
 let prev=arr(K/5,()=>0),age=arr(K,()=>1000),pending=null,A=null,err=[0,0,0,0],N=0,uploads=0,evict=0,popE=0,peak=0,frames=[];
 for(let t=0;t<F.length;t++){let old=prev;age=age.map(x=>x+1);if(pending&&pending.t===t){prev=pending.s;for(let p=0;p<K;p++)if(contains(prev,p)&&!contains(old,p)){age[p]=0;uploads++}else if(!contains(prev,p)&&contains(old,p))evict++;pending=null}
  let f=F[t],d=loss(f,prev);for(let j=0;j<4;j++)err[j]+=d[j];N+=f.vis;popE+=pop(f,old,prev);peak=Math.max(peak,sum(prev.map(popcount)));frames.push(Math.sqrt(Math.max(0,d[3]/f.vis)));
  if(t<1||pending)continue;let raw=F[t-1][mode];A=A&&hold?A.map((x,i)=>.5*x+.5*raw[i]):Array.from(raw);let v=A;
  if(hold&&t>=2)v=A.map((x,i)=>Math.max(x+.35*(raw[i]-F[t-2][mode][i]),Math.min(x,0)));
  let positive=v.filter(x=>x>0).sort((a,b)=>a-b),pen=hold&&positive.length?.10*positive[Math.floor(positive.length/2)]:0,lock=arr(K/5,g=>0);if(hold)for(let p=0;p<K;p++)if(age[p]<6&&contains(prev,p))lock[Math.floor(p/5)]|=1<<(p%5);
  let r=solve(v,prev,cap,3,lock,pen);if(!r)throw Error("online infeasible");if(sum(r.chosen.map(popcount))>cap||sum(r.chosen.map((m,g)=>popcount(m&~prev[g])))>3||r.chosen.some((m,g)=>(m&lock[g])!==lock[g]))throw Error("constraint");
  if(r.chosen.some((m,g)=>m!==prev[g]))pending={t:t+2,s:r.chosen}
 }frames.sort((a,b)=>a-b);return {visible:N,rms:err.map(x=>Math.sqrt(Math.max(0,x/N))),popRms:Math.sqrt(popE/N),p95:frames[Math.floor(.95*frames.length)],uploads,evict,peak,uploadBytes:uploads*payload}
}
function staticRun(F,cap,mode){
 let E=[0,0,0,0],N=0;for(let f of F){let s=mode==="full"?arr(K/5,()=>31):solve(f[mode],arr(K/5,()=>0),cap,cap,arr(K/5,()=>0)).chosen;let d=loss(f,s);for(let i=0;i<4;i++)E[i]+=d[i];N+=f.vis}return E.map(x=>Math.sqrt(Math.max(0,x/N)))
}
let out={test:"independent smaller witness, not original lost data",cfg:{N,P,G,S,M,K,W,H,T,objects:sc.length+1,payload,tail,uploadCap:3,feedback:1,transfer:2},solver:guard(),aligned:{queries:alignN,max:align},paths:{}};
for(let path=0;path<2;path++){
 let F=arr(T,t=>frame(path,t)),name=path===0?"walk":"cut_oscillate",R={};
 for(let cap of [12,24,40]){let a={};for(let mode of ["d","pred"])for(let hold of [false,true])a[mode+(hold?"_hold":"")]=run(F,cap,mode,hold);a.staticDemand=staticRun(F,cap,"d");a.staticQuality=staticRun(F,cap,"pred");a.staticOracle=staticRun(F,cap,"q");a.full=staticRun(F,K,"full");R[cap]=a}
 out.paths[name]=R
}
return out
}
if(typeof process!=="undefined"&&process.versions?.node)console.log(JSON.stringify(witness(),null,2));
