
const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,s)=>a.map(x=>x*s),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>Math.sqrt(dot(a,a)),unit=a=>mul(a,1/norm(a)),cross2=(a,b)=>a[0]*b[1]-a[1]*b[0];
const IMG=96,BOX=[-2,2,-2,2],DX=(BOX[1]-BOX[0])/IMG,DY=(BOX[3]-BOX[2])/IMG;
function config(kind,t){
 let waves=kind==='mild'?[[.028,5,1.2,.3],[.018,-1.4,4,.8]]:kind==='fold'?[[.068,8.4,0,.4],[.012,0,5.5,.2]]:kind==='cross'?[[.055,9.1,2.3,.3],[.048,-2.8,8.7,1.5],[.015,11.2,-5.1,.4]]:kind==='grazing'?[[.034,7,2,.4],[.025,-3,6.5,1.3]]:[[.053,8.5,1.8,.5],[.038,-1.7,7.4,1.2]];
 return {kind,t,waves:waves.map(([a,kx,ky,p],i)=>[a,kx,ky,p+t*(.7+i*.2)]),I:unit(kind==='grazing'?[.54+.03*t,.17,-.83]:[.12*Math.sin(t*.5),.08*Math.cos(t*.7),-1]),depth:kind==='mild'?1.25:1.65,eta:1/1.333,nonplanar:kind==='nonplanar'};
}
function water(x,y,C){let h=C.depth,gx=0,gy=0;for(let [a,kx,ky,p] of C.waves){let z=kx*x+ky*y+p;h+=a*Math.cos(z);gx-=a*kx*Math.sin(z);gy-=a*ky*Math.sin(z);}return {h,gx,gy};}
function floor(x,y){return .14*Math.sin(1.7*x+.3)*Math.cos(1.4*y-.4)+.05;}
function map(x,y,C){
 let {h,gx,gy}=water(x,y,C),N=unit([-gx,-gy,1]),ci=-dot(C.I,N),eta=C.eta,k=1-eta*eta*(1-ci*ci);
 if(ci<=0||k<=0)return {P:[NaN,NaN],w:0,valid:false};
 let ct=Math.sqrt(k),T=add(mul(C.I,eta),mul(N,eta*ci-ct));if(T[2]>=-1e-8)return {P:[NaN,NaN],w:0,valid:false};
 let rs=(eta*ci-ct)/(eta*ci+ct),rp=(ci-eta*ct)/(ci+eta*ct),F=.5*(rs*rs+rp*rp),w=(1-F)*ci*Math.sqrt(1+gx*gx+gy*gy);
 let t=-h/T[2];if(C.nonplanar){let L=0,R=(h+.3)/(-T[2]);for(let i=0;i<28;i++){let m=(L+R)/2,z=h+T[2]*m-floor(x+T[0]*m,y+T[1]*m);if(z>0)L=m;else R=m;}t=(L+R)/2;}
 return {P:[x+T[0]*t,y+T[1]*t],w,valid:true,T,h};
}
function image(){return {a:new Float64Array(IMG*IMG),mass:0,out:0,clips:0,leaves:0,collapsed:0,fold:0,trace:0,sub:0}}
function deposit(I,x,y,m){if(x>=0&&x<IMG&&y>=0&&y<IMG)I.a[y*IMG+x]+=m;else I.out+=m;I.mass+=m;}
function bbox(P){return [Math.min(...P.map(q=>q[0])),Math.max(...P.map(q=>q[0])),Math.min(...P.map(q=>q[1])),Math.max(...P.map(q=>q[1]))]}
function pix(p){return [Math.floor((p[0]-BOX[0])/DX),Math.floor((p[1]-BOX[2])/DY)]}
function boundsPix(B){return [Math.floor((B[0]-BOX[0])/DX),Math.floor((B[1]-BOX[0])/DX),Math.floor((B[2]-BOX[2])/DY),Math.floor((B[3]-BOX[2])/DY)]}
function clipPre(P,A,B,C){let Q=[];for(let i=0;i<P.length;i++){let a=P[i],b=P[(i+1)%P.length],u=A*a[0]+B*a[1]+C,v=A*b[0]+B*b[1]+C;
 if(u>=0)Q.push(a);if((u>=0)!==(v>=0)){let t=u/(u-v);Q.push(add(a,mul(sub(b,a),t)));}}return Q;}
function baryEval(W,u,v){let a=1-u-v;return W.length===3?a*W[0]+u*W[1]+v*W[2]:a*a*W[0]+u*u*W[1]+v*v*W[2]+2*a*u*W[3]+2*u*v*W[4]+2*v*a*W[5]}
function massPoly(P,W,srcArea){
 if(P.length<3)return 0;let m=0;for(let i=1;i<P.length-1;i++){let a=P[0],b=P[i],c=P[i+1],ar=Math.abs(cross2(sub(b,a),sub(c,a)))*srcArea; // canonical triangle area .5; scale actual area
  if(W.length===3)m+=ar*baryEval(W,(a[0]+b[0]+c[0])/3,(a[1]+b[1]+c[1])/3);
  else{let s=0;for(let q of [[2/3,1/6,1/6],[1/6,2/3,1/6],[1/6,1/6,2/3]]){let p=add(add(mul(a,q[0]),mul(b,q[1])),mul(c,q[2]));s+=baryEval(W,...p);}m+=ar*s/3;}}
 return m;
}
function affineDeposit(I,P,W,srcArea){
 I.leaves++;let B=bbox(P),[x0,x1,y0,y1]=boundsPix(B),mass=srcArea*W.reduce((s,x)=>s+x,0)/W.length,used=0;
 if(x0===x1&&y0===y1){deposit(I,x0,y0,mass);I.collapsed++;return}
 let d1=sub(P[1],P[0]),d2=sub(P[2],P[0]);if(cross2(d1,d2)<0)I.fold++;
 // iterate only pixels inside target crop; track all omitted mass separately.
 for(let y=Math.max(0,y0);y<=Math.min(IMG-1,y1);y++)for(let x=Math.max(0,x0);x<=Math.min(IMG-1,x1);x++){
  let loX=BOX[0]+x*DX,hiX=BOX[0]+(x+1)*DX,loY=BOX[2]+y*DY,hiY=BOX[2]+(y+1)*DY,Q=[[0,0],[1,0],[0,1]];
  // Half-open boundary rule for a component identically on cell edge.
  if(d1[0]===0&&d2[0]===0&&(P[0][0]<loX||P[0][0]>=hiX))continue;
  if(d1[1]===0&&d2[1]===0&&(P[0][1]<loY||P[0][1]>=hiY))continue;
  for(let [a,b,c] of [[d1[0],d2[0],P[0][0]-loX],[-d1[0],-d2[0],hiX-P[0][0]],[d1[1],d2[1],P[0][1]-loY],[-d1[1],-d2[1],hiY-P[0][1]]]){I.clips++;Q=clipPre(Q,a,b,c);if(Q.length<3)break;}
  let m=massPoly(Q,W,srcArea);if(m){I.a[y*IMG+x]+=m;used+=m;}
 }let crop=[[0,0],[1,0],[0,1]];for(let [a,b,c] of [[d1[0],d2[0],P[0][0]-BOX[0]],[-d1[0],-d2[0],BOX[1]-P[0][0]],[d1[1],d2[1],P[0][1]-BOX[2]],[-d1[1],-d2[1],BOX[3]-P[0][1]]])crop=clipPre(crop,a,b,c);let expected=(d1[0]===0&&d2[0]===0&&(P[0][0]<BOX[0]||P[0][0]>=BOX[1])||d1[1]===0&&d2[1]===0&&(P[0][1]<BOX[2]||P[0][1]>=BOX[3]))?0:massPoly(crop,W,srcArea);I.cropError=Math.max(I.cropError||0,Math.abs(used-expected));I.mass+=mass;I.out+=mass-expected;
}
function sampleGrid(C,N,center=false){let a=[];let n=center?N:N+1;for(let y=0;y<n;y++)for(let x=0;x<n;x++)a.push(map(-1+2*(x+(center?.5:0))/N,-1+2*(y+(center?.5:0))/N,C));return {a,n,N};}
function linear(grid){let {a,n,N}=grid,I=image();I.trace=a.length;for(let y=0;y<N;y++)for(let x=0;x<N;x++){let A=a[y*n+x],B=a[y*n+x+1],C=a[(y+1)*n+x],D=a[(y+1)*n+x+1];for(let t of [[A,B,C],[D,C,B]])if(t.every(p=>p.valid))affineDeposit(I,t.map(p=>p.P),t.map(p=>p.w),2/N**2);}return I;}
function bezier(V){return [V[0],V[1],V[2],...[[0,1,3],[1,2,4],[2,0,5]].map(([a,b,c])=>typeof V[a]==='number'?2*V[c]-.5*(V[a]+V[b]):sub(mul(V[c],2),mul(add(V[a],V[b]),.5)))];}
function evalB(B,u,v){let a=1-u-v,ws=[a*a,u*u,v*v,2*a*u,2*u*v,2*v*a];return typeof B[0]==='number'?B.reduce((s,x,i)=>s+x*ws[i],0):B.reduce((s,x,i)=>add(s,mul(x,ws[i])),[0,0]);}
const mid=(a,b)=>mul(add(a,b),.5);
function childB(B,A,C,D){let pts=[A,C,D,mid(A,C),mid(C,D),mid(D,A)].map(p=>evalB(B,...p));return bezier(pts)}
function splitB(B){let A=[0,0],C=[1,0],D=[0,1],ab=[.5,0],bc=[.5,.5],ca=[0,.5];return [[A,ab,ca],[ab,C,bc],[ca,bc,D],[ab,bc,ca]].map(t=>childB(B,...t));}
function nonlinear(B){let d=0;for(let [i,j,k] of [[0,1,3],[1,2,4],[2,0,5]])d=Math.max(d,norm(sub(B[k],mid(B[i],B[j]))));return d*2/3;}
function quadDeposit(I,B,W,srcArea,eps,level=0){
 let BB=bbox(B),[x0,x1,y0,y1]=boundsPix(BB),mass=srcArea*W.reduce((s,x)=>s+x,0)/6;
 if(x0===x1&&y0===y1){deposit(I,x0,y0,mass);I.collapsed++;I.leaves++;return;}
 if(nonlinear(B)<=eps*DX||level>=8){affineDeposit(I,B.slice(0,3),W,srcArea);return;}
 let bs=splitB(B),ws=splitB(W);I.sub++;for(let j=0;j<4;j++)quadDeposit(I,bs[j],ws[j],srcArea/4,eps,level+1);
}
function quadratic(grid,eps){let {a,n,N}=grid,I=image();I.trace=a.length;if(N%2)throw Error("even grid required");for(let y=0;y<N;y+=2)for(let x=0;x<N;x+=2){let P=(i,j)=>a[(y+j)*n+x+i],tri=[[P(0,0),P(2,0),P(0,2),P(1,0),P(1,1),P(0,1)],[P(2,2),P(0,2),P(2,0),P(1,2),P(1,1),P(2,1)]];
 for(let t of tri)if(t.every(p=>p.valid)){let B=bezier(t.map(p=>p.P)),W=bezier(t.map(p=>p.w));if(W.some(x=>x<0))throw Error("negative flux controls");quadDeposit(I,B,W,8/N**2,eps);}}
 return I;
}
function photons(grid,mode,sigma=.65){let {a,n,N}=grid,I=image();I.trace=a.length;for(let j=0;j<n;j++)for(let i=0;i<n;i++){let p=a[j*n+i];if(!p.valid)continue;let mass=4/(N*N)*p.w,P=p.P;if(mode==='point'){let [x,y]=pix(P);deposit(I,x,y,mass);continue;}
 let X=sub(a[j*n+Math.min(n-1,i+1)].P,a[j*n+Math.max(0,i-1)].P),Y=sub(a[Math.min(n-1,j+1)*n+i].P,a[Math.max(0,j-1)*n+i].P);
 X=mul(X,i===0||i===n-1?1:.5);Y=mul(Y,j===0||j===n-1?1:.5);
 if(mode==='parallelogram'){let A=sub(sub(P,mul(X,.5)),mul(Y,.5)),B=add(A,X),C=add(A,Y),D=add(B,Y);affineDeposit(I,[A,B,C],[1,1,1],mass/2);affineDeposit(I,[D,C,B],[1,1,1],mass/2);continue;}
 // Adaptive Gaussian ellipse from mapped source square covariance plus controllable pixel reconstruction floor.
 let s2=(sigma*DX)**2,xx=s2,yy=s2,xy=0;if(mode==='ellipse'){xx+=(X[0]**2+Y[0]**2)/12;yy+=(X[1]**2+Y[1]**2)/12;xy+=(X[0]*X[1]+Y[0]*Y[1])/12;}
 let det=xx*yy-xy*xy,rx=3*Math.sqrt(xx),ry=3*Math.sqrt(yy),[x0,x1,y0,y1]=boundsPix([P[0]-rx,P[0]+rx,P[1]-ry,P[1]+ry]),weights=[],sum=0;
 for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++){let u=BOX[0]+(x+.5)*DX-P[0],v=BOX[2]+(y+.5)*DY-P[1],z=(yy*u*u-2*xy*u*v+xx*v*v)/det;if(z<=9){let w=Math.exp(-.5*z);sum+=w;weights.push([x,y,w]);}}
 if(!sum){let [x,y]=pix(P);deposit(I,x,y,mass);}else for(let [x,y,w] of weights)deposit(I,x,y,mass*w/sum);
 }return I;}
function metrics(I,R,prev,pr){let e2=0,ma=0,te=0,tmax=0,peak=0,refPeak=0,total=0;
 for(let i=0;i<I.a.length;i++){let q=I.a[i]/(DX*DY),r=R.a[i]/(DX*DY),e=q-r;e2+=e*e;ma=Math.max(ma,Math.abs(e));peak=Math.max(peak,q);refPeak=Math.max(refPeak,r);total+=I.a[i];if(prev){let a=(I.a[i]-prev.a[i]-R.a[i]+pr.a[i])/(DX*DY);te+=a*a;tmax=Math.max(tmax,Math.abs(a));}}
 let rms=Math.sqrt(e2/I.a.length);return {rms,max:ma,temporal:prev?Math.sqrt(te/I.a.length):0,tmax,peak,refPeak,energy:I.mass,inside:total,out:I.out,massErr:Math.abs(I.mass-total-I.out),trace:I.trace,leaves:I.leaves,clips:I.clips,collapsed:I.collapsed,fold:I.fold,sub:I.sub};
}

const polyAdd=(a,b,s=1)=>Array.from({length:Math.max(a.length,b.length)},(_,i)=>(a[i]||0)+s*(b[i]||0)),polyMul=(a,b)=>{let c=Array(a.length+b.length-1).fill(0);for(let i=0;i<a.length;i++)for(let j=0;j<b.length;j++)c[i+j]+=a[i]*b[j];return c;},polyScale=(a,s)=>a.map(x=>x*s),peval=(p,x)=>p.reduceRight((a,b)=>a*x+b,0);
function roots01(P,st){
 let scale=Math.max(...P.map(Math.abs));if(scale<1e-14){st.zeroPoly++;return []}let p=P.map(x=>x/scale);while(p.length>1&&Math.abs(p.at(-1))<1e-12)p.pop();if(p.length===1)return [];
 if(p.length===2){let r=-p[0]/p[1];return r>1e-10&&r<1-1e-10?[r]:[];}
 let d=p.slice(1).map((x,i)=>x*(i+1)),crit=[0,...roots01(d,st),1],out=[];
 for(let x of crit.slice(1,-1))if(Math.abs(peval(p,x))<1e-10)out.push(x);
 for(let i=1;i<crit.length;i++){let lo=crit[i-1],hi=crit[i],a=peval(p,lo),b=peval(p,hi);if(a*b>=0)continue;
  for(let j=0;j<45;j++){let m=(lo+hi)/2,z=peval(p,m);if((z>0)===(a>0)){lo=m;a=z;}else hi=m;}
  let r=(lo+hi)/2;if(r>1e-10&&r<1-1e-10)out.push(r);
 }return out.sort((a,b)=>a-b).filter((x,i,a)=>!i||x-a[i-1]>1e-9);
}
function coeff(B){return [B[0],2*(B[3]-B[0]),2*(B[5]-B[0]),B[0]+B[1]-2*B[3],2*(B[0]-B[3]+B[4]-B[5]),B[0]+B[2]-2*B[5]]}
function boundary(C,k){return {a:[C[5]],b:[C[2],C[4]],c:[C[0]-k,C[1],C[3]]};}
function boundaryEvents(p,st){
 let v=[1,-1],out=[...roots01(p.c,st),...roots01(polyAdd(polyAdd(polyMul(p.a,polyMul(v,v)),polyMul(p.b,v)),p.c),st)];
 if(Math.abs(p.a[0])>1e-13)out.push(...roots01(polyAdd(polyMul(p.b,p.b),polyScale(polyMul(p.a,p.c),-4)),st).filter(u=>{let v=-peval(p.b,u)/(2*p.a[0]);return v>=-1e-6&&v<=1-u+1e-6;}));
 else out.push(...roots01(p.b,st));return out;
}
function resultant(p,q){
 if(Math.abs(p.a[0])<1e-13&&Math.abs(q.a[0])<1e-13)return polyAdd(polyMul(p.b,q.c),polyMul(p.c,q.b),-1);
 let afcd=polyAdd(polyMul(p.a,q.c),polyMul(p.c,q.a),-1),aebd=polyAdd(polyMul(p.a,q.b),polyMul(p.b,q.a),-1),bfce=polyAdd(polyMul(p.b,q.c),polyMul(p.c,q.b),-1);
 return polyAdd(polyMul(afcd,afcd),polyMul(aebd,bfce),-1);
}
function qroots(a,b,c){if(Math.abs(a)<1e-13){if(Math.abs(b)<1e-13)return [];return [-c/b];}let D=b*b-4*a*c;if(D<-1e-13)return [];let q=-.5*(b+(b>=0?1:-1)*Math.sqrt(Math.max(0,D)));if(Math.abs(q)<1e-15)return [-b/(2*a)];return [q/a,c/q];}
const GL2=[[-.5773502691896257,1],[.5773502691896257,1]];
const GL4=[[-.8611363115940526,.3478548451374538],[-.3399810435848563,.6521451548625461],[.3399810435848563,.6521451548625461],[.8611363115940526,.3478548451374538]];
const GL8=[[-.9602898564975363,.1012285362903763],[-.7966664774136267,.2223810344533745],[-.525532409916329,.3137066458778873],[-.1834346424956498,.362683783378362],[.1834346424956498,.362683783378362],[.525532409916329,.3137066458778873],[.7966664774136267,.2223810344533745],[.9602898564975363,.1012285362903763]];
function scanDeposit(I,B,W,srcArea,nq=4){
 I.leaves++;let box=bbox(B),[x0,x1,y0,y1]=boundsPix(box),mass=srcArea*W.reduce((s,x)=>s+x,0)/6;
 if(x0===x1&&y0===y1){deposit(I,x0,y0,mass);I.collapsed++;return}
 let X=coeff(B.map(p=>p[0])),Y=coeff(B.map(p=>p[1])),Z=coeff(W),px=[],py=[];
 for(let i=Math.max(0,x0+1);i<=Math.min(IMG,x1);i++)px.push(boundary(X,BOX[0]+i*DX));
 for(let i=Math.max(0,y0+1);i<=Math.min(IMG,y1);i++)py.push(boundary(Y,BOX[2]+i*DY));
 let all=[...px,...py],cuts=[0,1];for(let p of all)cuts.push(...boundaryEvents(p,I.scan));for(let p of px)for(let q of py){I.scan.resultants++;let roots=roots01(resultant(p,q),I.scan);for(let u of roots){let pv=qroots(p.a[0],peval(p.b,u),peval(p.c,u)),qv=qroots(q.a[0],peval(q.b,u),peval(q.c,u));if(pv.some(v=>v>=-1e-6&&v<=1-u+1e-6&&qv.some(w=>Math.abs(w-v)<1e-5)))cuts.push(u);else if(!pv.length||!qv.length){/* conservatively retain degenerate constant-in-v roots */cuts.push(u);}else I.scan.filtered++;}}
 cuts.sort((a,b)=>a-b);cuts=cuts.filter((x,i,a)=>!i||x-a[i-1]>1e-9);
 let acc=new Map(),sum=0;function addMass(k,m){acc.set(k,(acc.get(k)||0)+m);sum+=m;}
 for(let j=1;j<cuts.length;j++){
  let a=cuts[j-1],b=cuts[j];if(b-a<1e-10)continue;I.scan.uIntervals++;
  for(let [q,w] of (nq===2?GL2:nq===4?GL4:GL8)){let u=a+(b-a)*(q+1)/2,du=(b-a)*w/2,V=[0,1-u];I.scan.uSamples++;
   for(let p of all){I.scan.qroots++;for(let v of qroots(p.a[0],peval(p.b,u),peval(p.c,u)))if(v>0&&v<1-u)V.push(v);}
   V.sort((a,b)=>a-b);let A=Z[0]+Z[1]*u+Z[3]*u*u,C=Z[2]+Z[4]*u,D=Z[5];
   const ant=v=>A*v+C*v*v/2+D*v*v*v/3;
   for(let k=1;k<V.length;k++){let lo=V[k-1],hi=V[k];if(hi-lo<1e-14)continue;let v=(lo+hi)/2,[x,y]=pix(evalB(B,u,v)),m=2*srcArea*du*(ant(hi)-ant(lo));if(m<-1e-12)throw Error("negative flux");if(m<0)m=0;I.scan.vPieces++;addMass(x>=0&&x<IMG&&y>=0&&y<IMG?y*IMG+x:-1,m);}
  }
 }
 if(!sum)throw Error("no quadrature mass");I.scan.maxRelMass=Math.max(I.scan.maxRelMass,Math.abs(sum-mass)/mass);
 let scale=mass/sum;for(let [k,m] of acc)if(k<0)I.out+=m*scale;else I.a[k]+=m*scale;I.mass+=mass;
}
function quadraticScan(grid,nq){let {a,n,N}=grid,I=image();I.trace=a.length;I.scan={zeroPoly:0,resultants:0,filtered:0,uIntervals:0,uSamples:0,qroots:0,vPieces:0,maxRelMass:0};for(let y=0;y<N;y+=2)for(let x=0;x<N;x+=2){let P=(i,j)=>a[(y+j)*n+x+i],tri=[[P(0,0),P(2,0),P(0,2),P(1,0),P(1,1),P(0,1)],[P(2,2),P(0,2),P(2,0),P(1,2),P(1,1),P(2,1)]];
 for(let t of tri)if(t.every(p=>p.valid)){let B=bezier(t.map(p=>p.P)),W=bezier(t.map(p=>p.w));if(W.some(x=>x<0))throw Error("negative flux controls");scanDeposit(I,B,W,8/N**2,nq);}}return I;}


let controls=[];
for(let kind of ['point','line','fold','complexSquare','nearlyCollapsed','cropLine']){
 let I=image(),R=image();I.scan={zeroPoly:0,resultants:0,filtered:0,uIntervals:0,uSamples:0,qroots:0,vPieces:0,maxRelMass:0};let fn;
 // Choose exact pixel boundary x=0, y=0 in 96-grid.
 if(kind==='point')fn=(u,v)=>[0,0];
 if(kind==='line')fn=(u,v)=>[0,-.5+u];
 if(kind==='fold')fn=(u,v)=>[(u-.5)**2,v-.4];
 if(kind==='complexSquare')fn=(u,v)=>[(u-.25)**2-(v-.25)**2,2*(u-.25)*(v-.25)];
 if(kind==='nearlyCollapsed')fn=(u,v)=>[.000000000001*(u-v),-.5+u];if(kind==='cropLine')fn=(u,v)=>[-3+6*u,0];
 let nodes=[[0,0],[1,0],[0,1],[.5,0],[.5,.5],[0,.5]],B=bezier(nodes.map(p=>fn(...p))),W=[1,1,1,1,1,1];
 if(kind==='point'||kind==='line'||kind==='nearlyCollapsed'||kind==='cropLine')affineDeposit(I,B.slice(0,3),W,.5);else scanDeposit(I,B,W,.5,4);
 let M=512;for(let i=0;i<M;i++)for(let j=0;j<M-i;j++){let a=fn(i/M,j/M),b=fn((i+1)/M,j/M),c=fn(i/M,(j+1)/M);affineDeposit(R,[a,b,c],[1,1,1],.5/(M*M));if(i+j+1<M)affineDeposit(R,[fn((i+1)/M,(j+1)/M),c,b],[1,1,1],.5/(M*M));}
 controls.push({kind,...metrics(I,R,null,null),cropError:I.cropError||0,occupied:I.a.filter(x=>x>1e-12).length,scan:I.scan,pointPixel:kind==='point'?I.a[48*IMG+48]:null});
}console.log(JSON.stringify(controls));
