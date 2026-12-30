
const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,s)=>a.map(x=>x*s),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>Math.sqrt(dot(a,a)),unit=a=>mul(a,1/norm(a));
const randMaker=s=>()=>((s=Math.imul(s,1664525)+1013904223|0)>>>0)/4294967296;
function geom(kind,frame,n=18){
 let r=randMaker(717+n),strands=[];
 for(let i=0;i<n;i++){
  let x=(r()-.5)*1.35,z=(r()-.5)*.40,y=(r()-.5)*.15,len=.95+.4*r(),rad=.012+.012*r(),sig=35+30*r(),phase=6.28*r(),col=i%5===0?[.42,.20,.07]:[.25,.10,.035],pts=[];
  for(let j=0;j<=8;j++){let t=j/8,Y=y+(t-.5)*len,X=x+.02*Math.sin(t*8+phase),Z=z+.025*Math.sin(t*6+phase);
    if(kind==="curl"){X=x+.12*Math.sin(t*6.2+phase)+.07*Math.sin(t*12+phase*.3);Z=z+.07*Math.cos(t*6.2+phase);}
    if(kind==="cross"){X=x+(i%2?1:-1)*.52*(t-.5)+.07*Math.sin(t*6+phase);Z=z+.06*Math.sin(t*4+phase);}
    if(kind==="grazing" ){X=x+.1*Math.sin(t*7+phase);Y=y+(t-.5)*len*.30;Z=z+(t-.5)*len*.9;}
    X+=.024*Math.sin(frame*.23+phase+t*5);Z+=.016*Math.cos(frame*.31+phase+t*5);
    pts.push([X,Y,Z]);
  }
  let seg=[];for(let j=0;j<8;j++){let A=pts[j],B=pts[j+1],d=sub(B,A),l=norm(d);seg.push({A,B,u:mul(d,1/l),l,rad,sig,col,id:i,j});}
  const lo=[0,1,2].map(k=>Math.min(...pts.map(p=>p[k]))-rad),hi=[0,1,2].map(k=>Math.max(...pts.map(p=>p[k]))+rad);strands.push({seg,lo,hi,id:i});
 }return strands;
}
function box(o,d,lo,hi,tmax=Infinity){let a=0,b=tmax;for(let k=0;k<3;k++){if(Math.abs(d[k])<1e-14){if(o[k]<lo[k]||o[k]>hi[k])return false;continue;}let x=(lo[k]-o[k])/d[k],y=(hi[k]-o[k])/d[k];if(x>y)[x,y]=[y,x];a=Math.max(a,x);b=Math.min(b,y);if(a>b)return false;}return true;}
function sphere(o,d,c,r){let x=sub(o,c),b=dot(x,d),D=b*b-dot(x,x)+r*r;if(D<0)return null;let q=Math.sqrt(D);return [-b-q,-b+q]}
function capsule(o,d,p){
 // exact union of closed finite cylinder plus endpoint spheres for unit ray direction.
 let q=sub(o,p.A),du=dot(d,p.u),qu=dot(q,p.u),v=sub(d,mul(p.u,du)),w=sub(q,mul(p.u,qu)),aa=dot(v,v),bb=dot(v,w),cc=dot(w,w)-p.rad*p.rad;
 let c=null;if(aa>1e-14){let D=bb*bb-aa*cc;if(D>=0){let r=Math.sqrt(D);c=[(-bb-r)/aa,(-bb+r)/aa]}}else if(cc<=0)c=[-Infinity,Infinity];
 if(c){if(Math.abs(du)>1e-14){let a=-qu/du,b=(p.l-qu)/du;if(a>b)[a,b]=[b,a];c=[Math.max(a,c[0]),Math.min(b,c[1])];if(c[0]>c[1])c=null}else if(qu<0||qu>p.l)c=null;}
 let ranges=[c,sphere(o,d,p.A,p.rad),sphere(o,d,p.B,p.rad)].filter(Boolean);if(!ranges.length)return null;return [Math.min(...ranges.map(x=>x[0])),Math.max(...ranges.map(x=>x[1]))];
}
function events(geom,o,d,maxT=Infinity){
 let e=[];for(let S of geom){if(!box(o,d,S.lo,S.hi,maxT))continue;for(let p of S.seg){let t=capsule(o,d,p);if(!t)continue;let lo=Math.max(0,t[0]),hi=Math.min(maxT,t[1]);if(lo<hi){e.push([lo,1,p],[hi,-1,p]);}}}e.sort((a,b)=>a[0]-b[0]);return e;
}
function integrate(geom,o,d,maxT=Infinity,makeWeights=false){
 let es=events(geom,o,d,maxT),a=new Map(),T=1,con=[],tau=0;
 for(let k=0;k<es.length;){let t=es[k][0];while(k<es.length&&es[k][0]===t){let [_,sign,p]=es[k++];if(sign===1)a.set(p.id*8+p.j,p);else a.delete(p.id*8+p.j);}
  if(k===es.length||!a.size)continue;let next=es[k][0],dt=next-t;if(dt<=0)continue;
  // Union overlapping capsules of same strand to avoid duplicate extinction; deterministic lowest segment index selects tangent.
  let active=new Map();for(let p of a.values())if(!active.has(p.id)||active.get(p.id).j>p.j)active.set(p.id,p);
  let s=0;for(let p of active.values())s+=p.sig;
  let mass=T*(-Math.expm1(-s*dt));tau+=s*dt;T*=Math.exp(-s*dt);
  if(makeWeights&&mass>1e-12){let pos=add(o,mul(d,(t+next)/2));for(let p of active.values())con.push({t:p.u,w:mass*p.sig/s,col:p.col,pos,z:(t+next)/2,id:p.id,j:p.j});}
 }
 return {T,tau,con,events:es.length};
}
function f(x,s){return Math.exp(-.5*(x/s)**2)}
function lighting(con,H,s){let out=0;for(let p of con)out+=p.w*f(dot(p.t,H),s);return out;}
function moment(rows){
 let W=rows.reduce((s,p)=>s+p.w,0),m=[0,0,0],M=Array(6).fill(0),radius=0;
 for(let p of rows){let t=p.t,w=p.w/W;m=add(m,mul(t,w));M=add(M,mul([t[0]*t[0],t[1]*t[1],t[2]*t[2],t[0]*t[1],t[0]*t[2],t[1]*t[2]],w))}
 for(let p of rows)radius=Math.max(radius,norm(sub(p.t,m)));
 return {W,m,M,radius};
}
function build(rows){
 let n=moment(rows);n.size=rows.length;if(rows.length>4){let vari=[n.M[0]-n.m[0]**2,n.M[1]-n.m[1]**2,n.M[2]-n.m[2]**2],axis=vari.indexOf(Math.max(...vari));let s=rows.slice().sort((a,b)=>a.t[axis]-b.t[axis]),mid=s.length>>1;n.children=[build(s.slice(0,mid)),build(s.slice(mid))];}
 else n.rows=rows;return n;
}
function variance(n,H){return Math.max(0,n.M[0]*H[0]**2+n.M[1]*H[1]**2+n.M[2]*H[2]**2+2*(n.M[3]*H[0]*H[1]+n.M[4]*H[0]*H[2]+n.M[5]*H[1]*H[2])-dot(n.m,H)**2)}
function derivative3(lo,hi,s){let a=lo/s,b=hi/s,pts=[a,b];for(let z of [-Math.sqrt(3+Math.sqrt(6)),-Math.sqrt(3-Math.sqrt(6)),Math.sqrt(3-Math.sqrt(6)),Math.sqrt(3+Math.sqrt(6))])if(z>=a&&z<=b)pts.push(z);
 return Math.max(...pts.map(z=>Math.abs((3*z-z*z*z)*Math.exp(-z*z/2))))/s**3;}
function approxNode(n,H,s){let m=dot(n.m,H),v=variance(n,H),d=Math.sqrt(v),rho=n.radius,R=Math.max(rho,d),M=derivative3(m-R,m+R,s);
 let val=n.W*.5*(f(m-d,s)+f(m+d,s)),err=n.W*M*(rho*v+d*v)/6;return {val,err};}
function evalTree(n,H,s,eps,stats){
 stats.nodes++;let A=approxNode(n,H,s);
 if(A.err<=eps&&n.size>=4){stats.evals+=2;stats.accept++;return A;}
 if(n.children){let z=n.children.map(c=>evalTree(c,H,s,eps*c.W/n.W,stats));return {val:z[0].val+z[1].val,err:z[0].err+z[1].err};}
 stats.evals+=n.rows.length;return {val:lighting(n.rows,H,s),err:0};
}
function gaussian(n,H,s){let m=dot(n.m,H),v=variance(n,H);return n.W*s/Math.sqrt(s*s+v)*Math.exp(-.5*m*m/(s*s+v));}
function bins(rows){let groups=new Map();for(let p of rows){let t=p.t,k=[Math.round(t[0]*4),Math.round(t[1]*4),Math.round(t[2]*4)].join(',');if(!groups.has(k))groups.set(k,[]);groups.get(k).push(p)}return Array.from(groups.values()).map(moment)}
function weightedOIT(con,H,s){ // standard common depth weight approximation, using independent opacity per event
 // Since con.w are actual visible weights, reconstruct alpha from residual T front-to-back.
 let T=1,num=0,den=0;for(let p of con){let a=Math.min(1,p.w/Math.max(1e-12,T)),w=a*Math.exp(-.8*p.z);num+=w*f(dot(p.t,H),s);den+=w;T=Math.max(0,T-p.w)}return den?(1-T)*num/den:0;
}

function opticalProfile(G,o,d){
 let es=events(G,o,d),active=new Map(),pts=[],tau=0,tprev=0;
 for(let k=0;k<es.length;){let t=es[k][0],s=0,by=new Map();for(let p of active.values())if(!by.has(p.id)||by.get(p.id).j>p.j)by.set(p.id,p);
  for(let p of by.values())s+=p.sig;tau+=s*(t-tprev);tprev=t;pts.push([t,tau]);
  while(k<es.length&&es[k][0]===t){let [_,sign,p]=es[k++];if(sign===1)active.set(p.id*8+p.j,p);else active.delete(p.id*8+p.j);}
 }
 if(!pts.length)return [[0,0],[1,0]];
 return pts;
}
function tauAt(P,t){if(t<=P[0][0])return P[0][1];if(t>=P.at(-1)[0])return P.at(-1)[1];let a=0,b=P.length-1;while(a+1<b){let m=(a+b)>>1;if(P[m][0]<=t)a=m;else b=m;}let q=(t-P[a][0])/(P[b][0]-P[a][0]);return P[a][1]+q*(P[b][1]-P[a][1]);}
function errEdge(P,i,j){
 let [l,u]=P[i],[r,v]=P[j],a=(v-u)/(r-l),max=0;
 for(let k=i;k<j;k++){let [x,y]=P[k],[xx,yy]=P[k+1],m=(yy-y)/(xx-x);
  let ap=u+a*(x-l),app=u+a*(xx-l);max=Math.max(max,Math.abs(Math.exp(-y)-Math.exp(-ap)),Math.abs(Math.exp(-yy)-Math.exp(-app)));
  if(m>0&&a>0&&Math.abs(m-a)>1e-14){let t=x+(Math.log(m/a)-(y-ap))/(m-a);
   if(t>x&&t<xx){let z=y+m*(t-x),w=ap+a*(t-x);max=Math.max(max,Math.abs(Math.exp(-z)-Math.exp(-w)));}}
 }return max;
}
function compress(P,tol){let N=P.length,cost=Array(N).fill(Infinity),prev=Array(N).fill(-1),ops=0;cost[0]=1;for(let j=1;j<N;j++)for(let i=0;i<j;i++){if(cost[i]+1>=cost[j])continue;let e=errEdge(P,i,j);ops+=j-i;if(e<=tol){cost[j]=cost[i]+1;prev[j]=i;}}
 let js=[];for(let j=N-1;j>=0;j=prev[j]){js.push(j);if(j===0)break;}js.reverse();if(js[0]!==0)throw Error("disconnected");return {P:js.map(i=>P[i]),js,ops,max:Math.max(...js.slice(1).map((j,k)=>errEdge(P,js[k],j)),0)};}
function uniform(P,K,growth=1){let l=P[0][0],r=P.at(-1)[0],out=[];for(let i=0;i<K;i++){let u=(i/(K-1))**growth,t=l+(r-l)*u;out.push([t,tauAt(P,t)])}return out;}
function transAt(P,t){return Math.exp(-tauAt(P,t))}
function linT(P,t){if(t<=P[0][0])return Math.exp(-P[0][1]);if(t>=P.at(-1)[0])return Math.exp(-P.at(-1)[1]);let i=1;while(P[i][0]<t)i++;let a=P[i-1],b=P[i],q=(t-a[0])/(b[0]-a[0]);return (1-q)*Math.exp(-a[1])+q*Math.exp(-b[1]);}
function tauDP(P,tol){let N=P.length,cost=Array(N).fill(Infinity),prev=Array(N).fill(-1);cost[0]=1;for(let j=1;j<N;j++)for(let i=0;i<j;i++){if(cost[i]+1>=cost[j])continue;let [l,u]=P[i],[r,v]=P[j],a=(v-u)/(r-l),max=0;for(let k=i+1;k<j;k++)max=Math.max(max,Math.abs(P[k][1]-(u+a*(P[k][0]-l))));if(max<=tol){cost[j]=cost[i]+1;prev[j]=i;}}
 let Q=[];for(let j=N-1;j>=0;j=prev[j]){Q.push(P[j]);if(j===0)break;}return Q.reverse();}
function coneCompress(P,tol){let N=P.length,i=0,js=[0],ops=0;while(i<N-1){let lo=-Infinity,hi=Infinity,last=i+1;for(let j=i+1;j<N;j++){ops++;let a=P[j-1][1]+Math.log(tol),delta=a>36?a:Math.log1p(Math.exp(a));let dt=P[j][0]-P[i][0],s=(P[j][1]-P[i][1])/dt;
 lo=Math.max(lo,s-delta/dt);hi=Math.min(hi,s+delta/dt);if(lo>hi)break;if(s>=lo&&s<=hi)last=j;}
 js.push(last);i=last;}let max=Math.max(...js.slice(1).map((j,k)=>errEdge(P,js[k],j)),0);return {P:js.map(i=>P[i]),ops,max};}
function profileStudy(){
 let out=[];
 for(let kind of ['straight','curl','cross','grazing']){
  let R={kind,profiles:0,empty:0,orig:0,viols:0,ops:0,coneOps:0,coneViol:0,methods:Object.fromEntries(['adaptive','tauBound','cone','uniformTau','uniformT','frontTau','frontT','equalBytesUniformTau','equalBytesUniformT','equalBytesFrontTau','equalBytesFrontT'].map(k=>[k,{knots:0,max:0,sq:0,n:0,profileMaxSum:0}]))};
  for(let frame=0;frame<3;frame++){
   let G=geom(kind,frame,128),d=unit([.40+.14*frame,.26,.85-.11*frame]),right=unit(cross([0,1,0],d)),up=unit(cross(d,right)),origin=mul(d,-2);
   for(let py=0;py<14;py++)for(let px=0;px<20;px++){
    let o=add(origin,add(mul(right,(px+.23-10)*.074),mul(up,(py+.37-7)*.086))),P=opticalProfile(G,o,d);
    if(P.at(-1)[1]===0){R.empty++;continue}R.profiles++;R.orig+=P.length;
    for(let tol of [.01]){let z=compress(P,tol),K=z.P.length,U=uniform(P,K),F=uniform(P,K,1.8),Q=tauDP(P,-Math.log1p(-tol));R.ops+=z.ops;if(z.max>tol+1e-10)R.viols++;let C=coneCompress(P,tol);R.coneOps+=C.ops;if(C.max>tol+1e-10)R.coneViol++;let U2=uniform(P,2*K),F2=uniform(P,2*K,1.8);
     let M={adaptive:z.P,tauBound:Q,cone:C.P,uniformTau:U,uniformT:U,frontTau:F,frontT:F,equalBytesUniformTau:U2,equalBytesUniformT:U2,equalBytesFrontTau:F2,equalBytesFrontT:F2};for(let k of Object.keys(M))R.methods[k].knots+=M[k].length;
     let pmax=Object.fromEntries(Object.keys(M).map(k=>[k,0]));
     for(let j=0;j<=128;j++){let t=P[0][0]+(P.at(-1)[0]-P[0][0])*j/128,ref=transAt(P,t);for(let k of Object.keys(M)){let val=k.endsWith("T")?linT(M[k],t):transAt(M[k],t),e=Math.abs(ref-val),s=R.methods[k];s.max=Math.max(s.max,e);s.sq+=e*e;s.n++;pmax[k]=Math.max(pmax[k],e);if(k==="adaptive"&&e>tol+1e-10)R.viols++;}}
     for(let k of Object.keys(M))R.methods[k].profileMaxSum+=pmax[k];
    }
   }
  }
  for(let s of Object.values(R.methods)){s.rms=Math.sqrt(s.sq/s.n);s.avgProfileMax=s.profileMaxSum/R.profiles;}out.push(R);
 }return out;
}
console.log(JSON.stringify(profileStudy()));