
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
  let loX=BOX[0]+x*DX,hiX=loX+DX,loY=BOX[2]+y*DY,hiY=loY+DY,Q=[[0,0],[1,0],[0,1]];
  // Half-open boundary rule for a component identically on cell edge.
  if(d1[0]===0&&d2[0]===0&&(P[0][0]<loX||P[0][0]>=hiX))continue;
  if(d1[1]===0&&d2[1]===0&&(P[0][1]<loY||P[0][1]>=hiY))continue;
  for(let [a,b,c] of [[d1[0],d2[0],P[0][0]-loX],[-d1[0],-d2[0],hiX-P[0][0]],[d1[1],d2[1],P[0][1]-loY],[-d1[1],-d2[1],hiY-P[0][1]]]){I.clips++;Q=clipPre(Q,a,b,c);if(Q.length<3)break;}
  let m=massPoly(Q,W,srcArea);if(m){I.a[y*IMG+x]+=m;used+=m;}
 }I.mass+=mass;I.out+=mass-used;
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

const pad=(a,b)=>[a-2e-14*(1+Math.abs(a)),b+2e-14*(1+Math.abs(b))],iv=x=>[x,x],ia=(a,b)=>pad(a[0]+b[0],a[1]+b[1]),isub=(a,b)=>pad(a[0]-b[1],a[1]-b[0]),im=(a,b)=>{let q=[a[0]*b[0],a[0]*b[1],a[1]*b[0],a[1]*b[1]];return pad(Math.min(...q),Math.max(...q));},iscale=(a,s)=>im(a,[s,s]),isq=a=>pad(a[0]<=0&&a[1]>=0?0:Math.min(a[0]**2,a[1]**2),Math.max(a[0]**2,a[1]**2)),idiv=(a,b)=>{if(b[0]<=0&&b[1]>=0)throw Error("interval pole");return im(a,pad(1/b[1],1/b[0]));},irt=a=>{if(a[0]<=0)throw Error("sqrt domain");return pad(Math.sqrt(a[0]),Math.sqrt(a[1]));},imax=a=>Math.max(Math.abs(a[0]),Math.abs(a[1]));
function icos(a){if(a[1]-a[0]>=2*Math.PI)return [-1,1];let p=[Math.cos(a[0]),Math.cos(a[1])];for(let k=Math.ceil(a[0]/Math.PI);k<=Math.floor(a[1]/Math.PI);k++)p.push(k%2?-1:1);return pad(Math.min(...p),Math.max(...p));}
const ids=[];for(let d=0;d<=3;d++)for(let i=0;i<=d;i++)ids.push([i,d-i]);const ID=new Map(ids.map((p,i)=>[p.join(','),i])),at=(a,i,j)=>a[ID.get(i+','+j)];
function jet0(x){return ids.map((p,i)=>i===0?iv(x):iv(0))}
const ja=(a,b)=>a.map((x,i)=>ia(x,b[i])),js=(a,b)=>a.map((x,i)=>isub(x,b[i])),jk=(a,s)=>a.map(x=>iscale(x,s));
function jm(a,b){return ids.map(([i,j],idx)=>{if(idx===0&&a===b)return isq(a[0]);let s=iv(0);for(let k=0;k<=i;k++)for(let l=0;l<=j;l++)s=ia(s,im(at(a,k,l),at(b,i-k,j-l)));return s;});}
function jr(a){let b=[idiv(iv(1),a[0])];for(let idx=1;idx<ids.length;idx++){let [i,j]=ids[idx],s=iv(0);for(let k=0;k<=i;k++)for(let l=0;l<=j;l++)if(k+l)s=ia(s,im(at(a,k,l),at(b,i-k,j-l)));b.push(idiv(iscale(s,-1),a[0]));}return b;}
const jd=(a,b)=>jm(a,jr(b));
function jq(a){let b=[irt(a[0])];for(let idx=1;idx<ids.length;idx++){let [i,j]=ids[idx],s=iv(0);for(let k=0;k<=i;k++)for(let l=0;l<=j;l++)if(k+l&&(k!==i||l!==j))s=ia(s,im(at(b,k,l),at(b,i-k,j-l)));b.push(idiv(isub(a[idx],s),iscale(b[0],2)));}return b;}
const fact=[1,1,2,6];
function waveJet(C,B,dx,dy){return ids.map(([i,j])=>{let s=iv(i+j+dx+dy===0?C.depth:0);for(let [a,kx,ky,p] of C.waves){let theta=ia(ia(iscale(B.slice(0,2),kx),iscale(B.slice(2,4),ky)),iv(p+(i+j+dx+dy)*Math.PI/2)),w=a*kx**(i+dx)*ky**(j+dy)/(fact[i]*fact[j]);s=ia(s,iscale(icos(theta),w));}return s;})}
function jetMap(C,B){
 let h=waveJet(C,B,0,0),gx=waveJet(C,B,1,0),gy=waveJet(C,B,0,1),L=jq(ja(jet0(1),ja(jm(gx,gx),jm(gy,gy)))),Q=[jk(gx,-1),jk(gy,-1),jet0(1)],ci=jk(jd(Q.reduce((s,q,i)=>ja(s,jk(q,C.I[i])),jet0(0)),L),-1);ci[0]=[Math.max(-1,ci[0][0]),Math.min(1,ci[0][1])];if(ci[0][0]<=0)throw Error("grazing");
 let K=ja(jet0(1-C.eta**2),jk(jm(ci,ci),C.eta**2));K[0][0]=Math.max(K[0][0],1-C.eta**2);let ct=jq(K),D=js(jk(ci,C.eta),ct),T=Q.map((q,i)=>ja(jet0(C.eta*C.I[i]),jd(jm(D,q),L)));
 if(T[2][0][1]>=0)throw Error("up ray");
 let rs=jd(js(jk(ci,C.eta),ct),ja(jk(ci,C.eta),ct)),rp=jd(js(ci,jk(ct,C.eta)),ja(ci,jk(ct,C.eta))),F=jk(ja(jm(rs,rs),jm(rp,rp)),.5),W=jm(jm(js(jet0(1),F),ci),L),x=jet0(0),y=jet0(0);x[0]=B.slice(0,2);y[0]=B.slice(2,4);x[ID.get('1,0')]=iv(1);y[ID.get('0,1')]=iv(1);
 let P=[js(x,jd(jm(h,T[0]),T[2])),js(y,jd(jm(h,T[1]),T[2]))];
 return {P,W,T,h};
}
function supBound(J,d){return 2.75*d**3*J.slice(6).reduce((s,q)=>s+imax(q),0)} // ids indices for degree3 start6
function candidates(){
 let out=[];
 for(let kind of ['mild','fold','cross','grazing'])for(let N of [32,64,128]){
 let C=config(kind,0),st={kind,N,cells:0,refused:0,accept01:0,accept05:0,maxBound:0,maxObs:0,viol:0,wBound:0,wObs:0,wViol:0,reentryRefuse:0,query:0};
 // 64 representative macro squares across domain, each with both P2 triangles.
 for(let j=0;j<8;j++)for(let i=0;i<8;i++){
  let x=-1+Math.floor((i+.27)*(N/2)/8)*4/N,y=-1+Math.floor((j+.61)*(N/2)/8)*4/N,d=4/N,B=[x,x+d,y,y+d];st.cells++;let J;
  try{J=jetMap(C,B)}catch(e){st.refused++;continue}
  let PB=Math.sqrt(supBound(J.P[0],d)**2+supBound(J.P[1],d)**2),WB=supBound(J.W,d);st.maxBound=Math.max(st.maxBound,PB/DX);st.wBound=Math.max(st.wBound,WB);if(PB<=.1*DX)st.accept01++;if(PB<=.5*DX)st.accept05++;
  let Pmax=C.waves.reduce((s,[a,kx,ky])=>s+Math.abs(a)*Math.hypot(kx,ky),0);if(-J.T[2][0][1]<=Pmax*Math.hypot(imax(J.T[0][0]),imax(J.T[1][0])))st.reentryRefuse++;
  for(let T of [[[x,y],[x+d,y],[x,y+d]],[[x+d,y+d],[x,y+d],[x+d,y]]]){
   let pts=[...T,mid(T[0],T[1]),mid(T[1],T[2]),mid(T[2],T[0])],Q=pts.map(p=>map(...p,C)),bp=bezier(Q.map(p=>p.P)),bw=bezier(Q.map(p=>p.w));
   for(let a=0;a<=8;a++)for(let b=0;b<=8-a;b++){let u=a/8,v=b/8,p=add(add(mul(T[0],1-u-v),mul(T[1],u)),mul(T[2],v)),q=map(...p,C),e=norm(sub(q.P,evalB(bp,u,v))),we=Math.abs(q.w-evalB(bw,u,v));st.query++;st.maxObs=Math.max(st.maxObs,e/DX);st.wObs=Math.max(st.wObs,we);if(e>PB+1e-10)st.viol++;if(we>WB+1e-10)st.wViol++;}
  }
 }out.push(st);
 }return out;
}
function rayBox(C,B){let wave=(dx,dy)=>{let s=iv(dx+dy===0?C.depth:0);for(let [a,kx,ky,p] of C.waves){let theta=ia(ia(iscale(B.slice(0,2),kx),iscale(B.slice(2,4),ky)),iv(p+(dx+dy)*Math.PI/2));s=ia(s,iscale(icos(theta),a*kx**dx*ky**dy));}return s;};let h=wave(0,0),gx=wave(1,0),gy=wave(0,1),L=irt(ia(iv(1),ia(isq(gx),isq(gy)))),Q=[iscale(gx,-1),iscale(gy,-1),iv(1)],N=Q.map(q=>idiv(q,L)),ci=iscale(N.reduce((s,q,i)=>ia(s,iscale(q,C.I[i])),iv(0)),-1);ci=[Math.max(-1,ci[0]),Math.min(1,ci[1])];if(ci[0]<=0)throw Error('grazing');let ct=irt(ia(iv(1-C.eta**2),iscale(isq(ci),C.eta**2))),D=isub(iscale(ci,C.eta),ct),T=N.map((q,i)=>ia(iv(C.eta*C.I[i]),im(D,q)));if(T[2][1]>=0)throw Error('up ray');return {h,T};}
function tube(C,B,boxes){let J;try{J=rayBox(C,B)}catch(e){return 2}let h=J.h,T=J.T,Pmax=C.waves.reduce((s,[a,kx,ky])=>s+Math.abs(a)*Math.hypot(kx,ky),0);if(-T[2][1]<=Pmax*Math.hypot(imax(T[0]),imax(T[1])))return 2;
 let clear=true;
 for(let q of boxes){let t=idiv(isub([q[4],q[5]],h),T[2]),X=ia(B.slice(0,2),im(T[0],t)),Y=ia(B.slice(2,4),im(T[1],t));if(X[1]<q[0]||X[0]>q[1]||Y[1]<q[2]||Y[0]>q[3])continue;clear=false;
  let z=(q[4]+q[5])/2,tt=idiv(isub(iv(z),h),T[2]),XX=ia(B.slice(0,2),im(T[0],tt)),YY=ia(B.slice(2,4),im(T[1],tt));
  if(h[0]>z&&z>.2&&XX[0]>=q[0]&&XX[1]<=q[1]&&YY[0]>=q[2]&&YY[1]<=q[3])return 0;
 }return clear?1:2;}
function blocked(C,x,y,boxes){let p=map(x,y,C),o=[x,y,p.h],d=p.T,tmax=-p.h/d[2];for(let q of boxes){let lo=0,hi=tmax;for(let k=0;k<3;k++){let a=q[k*2],b=q[k*2+1];if(Math.abs(d[k])<1e-13){if(o[k]<a||o[k]>b){lo=1;hi=0;break}}else{let u=(a-o[k])/d[k],v=(b-o[k])/d[k];if(u>v)[u,v]=[v,u];lo=Math.max(lo,u);hi=Math.min(hi,v);if(lo>hi)break;}}if(lo<=hi&&hi>0)return true;}return false;}
function occ(){
 let out=[];
 for(let kind of ['mild','fold','cross','grazing']){
 let C=config(kind,.13),boxes=[[-.33,-.07,-.18,.14,.48,.78],[.39,.42,-.46,.43,.35,.95]],hiddenSource=[.03125,.03125],p=map(...hiddenSource,C),t=(.9-p.h)/p.T[2],xx=hiddenSource[0]+t*p.T[0],yy=hiddenSource[1]+t*p.T[1];boxes.push([xx-.002,xx+.002,yy-.002,yy+.002,.899,.901]);
 let st={kind,boxes,cells:0,clear:0,blocked:0,unknown:0,checks:0,viol:0,hiddenNaive:0,hiddenCaught:0,refined:{clear:0,blocked:0,unknown:0,nodes:0},area:{clear:0,blocked:0,unknown:0},maxDepth:4};
 function rec(B,depth){let q=tube(C,B,boxes);st.refined.nodes++;let area=(B[1]-B[0])*(B[3]-B[2]);if(q!==2||depth===4){let name=q===0?'blocked':q===1?'clear':'unknown';st.refined[name]++;st.area[name]+=area;return}
 let x=(B[0]+B[1])/2,y=(B[2]+B[3])/2;for(let b of [[B[0],x,B[2],y],[x,B[1],B[2],y],[B[0],x,y,B[3]],[x,B[1],y,B[3]]])rec(b,depth+1);}
 for(let j=0;j<16;j++)for(let i=0;i<16;i++){let x=-1+i/8,y=-1+j/8,d=.125,B=[x,x+d,y,y+d],q=tube(C,B,boxes);st.cells++;st[q===0?'blocked':q===1?'clear':'unknown']++;
  let samples=[[0,0],[1,0],[0,1],[1,1],[.5,0],[.5,1],[0,.5],[1,.5],[.5,.5]],naive=samples.every(([a,b])=>!blocked(C,x+a*d,y+b*d,boxes)),has=false;
  for(let a=0;a<=12;a++)for(let b=0;b<=12;b++){let hit=blocked(C,x+a*d/12,y+b*d/12,boxes);st.checks++;has||=hit;if(q===1&&hit||q===0&&!hit)st.viol++;}
  if(naive&&has){st.hiddenNaive++;if(q===2)st.hiddenCaught++;}
  rec(B,0);
 }
 out.push(st);
 }return out;
}
console.log(JSON.stringify({bounds:candidates(),occlusion:occ()}));
