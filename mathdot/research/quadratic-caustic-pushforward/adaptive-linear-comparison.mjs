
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

function adaptiveLinear(C,budget,focus=false){
 const U=512,cache=new Map(),key=(x,y)=>x+','+y;
 function get(x,y){let k=key(x,y);if(!cache.has(k))cache.set(k,map(-1+2*x/U,-1+2*y/U,C));return cache.get(k);}
 function points(x,y,d){let h=d/2,Q=[];for(let j=0;j<3;j++)for(let i=0;i<3;i++)Q.push(get(x+i*h,y+j*h));return Q;}
 function score(x,y,d){let Q=points(x,y,d);if(Q.some(q=>!q.valid))return Infinity;let dev=0;for(let [a,b,c] of [[0,2,1],[0,6,3],[2,8,5],[6,8,7],[0,8,4],[2,6,4]])dev=Math.max(dev,norm(sub(Q[c].P,mid(Q[a].P,Q[b].P))));
  let density=0;for(let [a,b,c] of [[0,1,3],[4,3,1],[1,2,4],[5,4,2],[3,4,6],[7,6,4],[4,5,7],[8,7,5]])density=Math.max(density,((d/U)**2)/(Math.abs(cross2(sub(Q[b].P,Q[a].P),sub(Q[c].P,Q[a].P)))+.0004));
  return dev/DX*(focus?Math.min(100,density):1);
 }
 let cells=[];for(let j=0;j<8;j++)for(let i=0;i<8;i++){let d=U/8,x=i*d,y=j*d;cells.push({x,y,d,s:score(x,y,d)});}
 while(true){cells.sort((a,b)=>b.s-a.s||a.x-b.x||a.y-b.y);let found=-1;
  for(let i=0;i<cells.length;i++){let {x,y,d}=cells[i];if(d<=2)continue;let cnt=0;for(let b=0;b<5;b++)for(let a=0;a<5;a++)if(!cache.has(key(x+a*d/4,y+b*d/4)))cnt++;if(cache.size+cnt<=budget){found=i;break}}
  if(found<0)break;let {x,y,d}=cells.splice(found,1)[0],h=d/2;for(let j=0;j<2;j++)for(let i=0;i<2;i++)cells.push({x:x+i*h,y:y+j*h,d:h,s:score(x+i*h,y+j*h,h)});
 }
 // Stitch all sampled source edge points of every leaf half-square, then triangulate convex polygon.
 let byX=new Map(),byY=new Map();for(let k of cache.keys()){let [x,y]=k.split(',').map(Number);if(!byX.has(x))byX.set(x,[]);if(!byY.has(y))byY.set(y,[]);byX.get(x).push(y);byY.get(y).push(x);}
 for(let a of [...byX.values(),...byY.values()])a.sort((a,b)=>a-b);
 let I=image();I.trace=cache.size;I.adaptive={cells:cells.length,triangles:0};
 function tri(a,b,c){let p=[a,b,c].map(q=>get(...q)),area=Math.abs(cross2(sub(b,a),sub(c,a)))*2/U**2;if(area>0&&p.every(q=>q.valid)){affineDeposit(I,p.map(q=>q.P),p.map(q=>q.w),area);I.adaptive.triangles++;}}
 function square(x,y,d){let P=[...(byY.get(y)||[]).filter(a=>a>=x&&a<x+d).map(a=>[a,y]),...(byX.get(x+d)||[]).filter(a=>a>=y&&a<y+d).map(a=>[x+d,a]),...(byY.get(y+d)||[]).filter(a=>a>x&&a<=x+d).slice().reverse().map(a=>[a,y+d]),...(byX.get(x)||[]).filter(a=>a>y&&a<=y+d).slice().reverse().map(a=>[x,a])];
  while(P.length>3){let cut=false;for(let k=0;k<P.length;k++){let a=P[(k+P.length-1)%P.length],b=P[k],c=P[(k+1)%P.length],ar=cross2(sub(b,a),sub(c,a));if(ar<=0)continue;let Q=P.filter((_,i)=>i!==k),area=Q.reduce((s,p,i)=>s+cross2(p,Q[(i+1)%Q.length]),0);if(area<=0)continue;tri(a,b,c);P=Q;cut=true;break;}if(!cut)throw Error("stitch");}tri(...P);
 }
 for(let {x,y,d} of cells){let h=d/2;for(let j=0;j<2;j++)for(let i=0;i<2;i++)square(x+i*h,y+j*h,h);}
 if(I.trace!==cache.size)throw Error("unexpected trace");return I;
}
let out=[];
for(let kind of ['mild','fold','cross','grazing','nonplanar']){
 let frames=[];for(let frame=0;frame<2;frame++){let C=config(kind,frame*.13),R=linear(sampleGrid(C,256)),G=sampleGrid(C,32),methods={uniform:linear(G),adaptiveCurvature:adaptiveLinear(C,1089,false),adaptiveFocus:adaptiveLinear(C,1089,true),quad15:quadratic(G,.15)};let o={frame,methods:{}};for(let [k,I] of Object.entries(methods))o.methods[k]={...metrics(I,R,null,null),adaptive:I.adaptive};frames.push(o);}out.push({kind,frames});
}console.log(JSON.stringify(out));
