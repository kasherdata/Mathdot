const g=9.81, dt=1/60, NFRAME=18, NX=8, NY=6, PI=Math.PI;
const waves=a=>a.map(([lambda,deg,slope,ph])=>{let r=deg*PI/180,k=2*PI/lambda;return {kx:k*Math.cos(r),ky:k*Math.sin(r),wx:slope*Math.cos(r),wy:slope*Math.sin(r),om:Math.sqrt(g*k),ph}});
const configs=[['coherent-packet',waves([[.082,5,.085,0],[.087,8,.075,2.8],[.29,70,.035,.8]])],['standing-pair',waves([[.11,0,.08,0],[.11,180,.08,.3],[.37,40,.04,1.3]])],['crossing',waves([[.09,0,.08,0],[.14,75,.07,2.3],[.23,-60,.035,.8]])],['wind-six',waves([[.075,15,.045,.2],[.11,60,.04,2.2],[.16,-65,.04,.5],[.21,125,.035,1.3],[.28,25,.045,2.6],[.37,-15,.03,.8]])]];
const footprints=[[.008,.022],[.02,.06]],cams=[[.8,.15],[-1.6,.25]],sigmas=[.035,.08];
const gauss8=[[-.9602898564975363,.1012285362903763],[-.7966664774136267,.2223810344533745],[-.525532409916329,.3137066458778873],[-.1834346424956498,.362683783378362],[.1834346424956498,.362683783378362],[.525532409916329,.3137066458778873],[.7966664774136267,.2223810344533745],[.9602898564975363,.1012285362903763]];
const gauss12=[[-.9815606342467192,.04717533638651183],[-.9041172563704749,.1069393259953184],[-.7699026741943047,.1600783285433462],[-.5873179542866175,.2031674267230659],[-.3678314989981802,.2334925365383548],[-.1252334085114689,.2491470458134028],[.1252334085114689,.2491470458134028],[.3678314989981802,.2334925365383548],[.5873179542866175,.2031674267230659],[.7699026741943047,.1600783285433462],[.9041172563704749,.1069393259953184],[.9815606342467192,.04717533638651183]];
const gauss4=[[-.8611363115940526,.3478548451374538],[-.3399810435848563,.6521451548625461],[.3399810435848563,.6521451548625461],[.8611363115940526,.3478548451374538]],gauss2=[[-.5773502691896257,1],[.5773502691896257,1]];
const mid=n=>Array.from({length:n},(_,i)=>[-1+2*(i+.5)/n,2/n]),m4=mid(4),m2=mid(2),m1=[[0,2]];
const sinc=x=>Math.abs(x)<1e-6?1-x*x/6:Math.sin(x)/x,prod=b=>sinc(b[0])*sinc(b[1])*sinc(b[2]);
const normalize=x=>{x=Math.max(0,Math.min(1,x));return x<=.0031308?12.92*x:1.055*x**(1/2.4)-.055;};
function setup(ws,hx,hy,vx,vy){return ws.map(w=>({...w,b:[w.kx*hx,w.ky*hy,(w.kx*vx+w.ky*vy-w.om)*dt/2]}))}
function precompute(ws,ax,ay,at){const ox=[],oy=[],weight=[];for(const [x,wx] of ax)for(const [y,wy] of ay)for(const [t,wt] of at){ox.push(ws.map(w=>Math.cos(w.b[0]*x+w.b[1]*y+w.b[2]*t)));oy.push(ws.map(w=>Math.sin(w.b[0]*x+w.b[1]*y+w.b[2]*t)));weight.push(wx*wy*wt/8);}return{ox,oy,weight}}
function reference(ws,grid,ct,st,qx,qy){let a=0,b=0,cx=0,cy=0,mxx=0,mxy=0,myy=0;for(let j=0;j<grid.weight.length;j++){let sx=0,sy=0;const cw=grid.ox[j],sw=grid.oy[j],wv=grid.weight[j];for(let i=0;i<ws.length;i++){let c=ct[i]*cw[i]-st[i]*sw[i];sx+=c*ws[i].wx;sy+=c*ws[i].wy;}const d=(sx-qx)**2+(sy-qy)**2;a+=wv*Math.exp(-d/(2*sigmas[0]**2));b+=wv*Math.exp(-d/(2*sigmas[1]**2));cx+=wv*sx;cy+=wv*sy;mxx+=wv*sx*sx;mxy+=wv*sx*sy;myy+=wv*sy*sy;}return[a,b,cx,cy,mxx-cx*cx,mxy-cx*cy,myy-cy*cy]}
function momentBasis(ws){const singles=ws.map(w=>prod(w.b)),pair=[];for(let i=0;i<ws.length;i++)for(let j=i;j<ws.length;j++){const b=ws[i].b,c=ws[j].b;pair.push({i,j,mi:prod(b.map((x,k)=>x-c[k])),pl:prod(b.map((x,k)=>x+c[k]))})}return{singles,pair}}
function moments(ws,mb,ct,st){let mx=0,my=0,dxx=0,dxy=0,dyy=0,cxx=0,cxy=0,cyy=0;const mi=ct.map((v,i)=>v*mb.singles[i]);for(let i=0;i<ws.length;i++){mx+=mi[i]*ws[i].wx;my+=mi[i]*ws[i].wy;}for(const p of mb.pair){const i=p.i,j=p.j,a=ws[i],b=ws[j],e=.5*((ct[i]*ct[j]+st[i]*st[j])*p.mi+(ct[i]*ct[j]-st[i]*st[j])*p.pl)-mi[i]*mi[j];if(i===j){dxx+=e*a.wx*a.wx;dxy+=e*a.wx*a.wy;dyy+=e*a.wy*a.wy;}else{cxx+=2*e*a.wx*b.wx;cxy+=e*(a.wx*b.wy+a.wy*b.wx);cyy+=2*e*a.wy*b.wy;}}return[mx,my,dxx,dxy,dyy,dxx+cxx,dxy+cxy,dyy+cyy]}
function gauss(mu,cov,qx,qy,s){const z=s*s,x=cov[0]+z,y=cov[2]+z,w=cov[1],det=x*y-w*w,dx=qx-mu[0],dy=qy-mu[1];if(!(det>0))throw Error('nonpositive broadened covariance');return z/Math.sqrt(det)*Math.exp(-.5*(y*dx*dx-2*w*dx*dy+x*dy*dy)/det)}
const names=['normal_center','independent_wave_moments','joint_wave_moments','ordinary_32_box_taps','ordinary_16_temporal_history','ordinary_32_gauss_taps']; const rows=[];let sampledChecks=0,maxRefDrift=[0,0],maxMuDrift=0,maxCovDrift=0;
for(const [name,ww] of configs)for(const [vx,vy] of cams)for(const [hx,hy] of footprints){
 const ws=setup(ww,hx,hy,vx,vy),g8=precompute(ws,gauss8,gauss8,gauss8),g12=precompute(ws,gauss12,gauss12,gauss12),gmid=precompute(ws,m4,m4,m2),gg4=precompute(ws,gauss4,gauss4,gauss2),gsp=precompute(ws,m4,m4,m1),mb=momentBasis(ws);
 const stats=sigmas.map(()=>Array.from({length:names.length},()=>({d2:0,l2:0,temporal:0,gt8:0,gt32:0,maxCode:0,energy:0,count:0})));
 const history=Array.from({length:NX*NY},()=>[NaN,NaN]),prev=Array.from({length:NX*NY},()=>Array.from({length:2},()=>Array(names.length).fill(0)));
 let refenergy=[0,0],momentsCross=0,count=0;
 for(let f=0;f<NFRAME;f++)for(let iy=0;iy<NY;iy++)for(let ix=0;ix<NX;ix++){
  const t=(f+.5)*dt,x=2*hx*(ix+.5-NX/2)+vx*t,y=2*hy*(iy+.5-NY/2)+vy*t;
  const qx=.04+.045*Math.sin(.63*f*dt+iy*.21),qy=-.02+.025*Math.cos(.75*f*dt+ix*.19);
  const th=ws.map(w=>w.kx*x+w.ky*y-w.om*t+w.ph),ct=th.map(Math.cos),st=th.map(Math.sin),m=moments(ws,mb,ct,st);
  const r=reference(ws,g8,ct,st,qx,qy),d32=reference(ws,gmid,ct,st,qx,qy),g32=reference(ws,gg4,ct,st,qx,qy),sp=reference(ws,gsp,ct,st,qx,qy),pid=iy*NX+ix;
  let sx=0,sy=0;for(let i=0;i<ws.length;i++){sx+=ct[i]*ws[i].wx;sy+=ct[i]*ws[i].wy;}
  if(f===5&&ix===3&&iy===2||f===13&&ix===6&&iy===4){const r12=reference(ws,g12,ct,st,qx,qy);sampledChecks++;for(let i=0;i<2;i++)maxRefDrift[i]=Math.max(maxRefDrift[i],Math.abs(r12[i]-r[i])); maxMuDrift=Math.max(maxMuDrift,Math.abs(r12[2]-m[0]),Math.abs(r12[3]-m[1]));for(let i=0;i<3;i++)maxCovDrift=Math.max(maxCovDrift,Math.abs(r12[4+i]-m[5+i]));}
  count++;momentsCross+=Math.hypot(m[5]-m[2],Math.SQRT2*(m[6]-m[3]),m[7]-m[4]);
  for(let j=0;j<2;j++){
   let sigma=sigmas[j],s2=sigma*sigma;history[pid][j]=f===0?sp[j]:.5*sp[j]+.5*history[pid][j];
   const vals=[Math.exp(-((sx-qx)**2+(sy-qy)**2)/(2*s2)),gauss(m,m.slice(2,5),qx,qy,sigma),gauss(m,m.slice(5,8),qx,qy,sigma),d32[j],history[pid][j],g32[j]];
   refenergy[j]+=r[j];for(let k=0;k<names.length;k++){let z=stats[j][k],e=vals[k]-r[j],de=255*(normalize(vals[k])-normalize(r[j]));z.d2+=e*e;z.l2+=de*de;z.gt8+=Math.abs(de)>8;z.gt32+=Math.abs(de)>32;z.maxCode=Math.max(z.maxCode,Math.abs(de));z.energy+=vals[k];if(f>0)z.temporal+=(e-prev[pid][j][k])**2;prev[pid][j][k]=e;z.count++;}
  }
 }
 for(let j=0;j<2;j++)rows.push({name,vx,vy,hx,hy,sigma:sigmas[j],count,covarianceCrossMean:momentsCross/count,referenceMean:refenergy[j]/count,methods:Object.fromEntries(names.map((k,i)=>{const a=stats[j][i];return[k,{linearRMS:Math.sqrt(a.d2/a.count),codeRMS:Math.sqrt(a.l2/a.count),temporalRMS:Math.sqrt(a.temporal/(a.count-NX*NY)),fraction8:a.gt8/a.count,fraction32:a.gt32/a.count,maxCode:a.maxCode,mean:a.energy/a.count}]}))});
}
console.log(JSON.stringify({rows,sampledChecks,maxRefDrift,maxMuDrift,maxCovDrift},null,2));
