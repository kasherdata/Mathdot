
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
function profileStudy(){
 let out=[];
 for(let kind of ['straight','curl','cross','grazing']){
  let R={kind,profiles:0,empty:0,orig:0,viols:0,ops:0,methods:Object.fromEntries(['adaptive','tauBound','uniformTau','uniformT','frontTau','frontT'].map(k=>[k,{knots:0,max:0,sq:0,n:0,profileMaxSum:0}]))};
  for(let frame=0;frame<3;frame++){
   let G=geom(kind,frame,128),d=unit([.40+.14*frame,.26,.85-.11*frame]),right=unit(cross([0,1,0],d)),up=unit(cross(d,right)),origin=mul(d,-2);
   for(let py=0;py<14;py++)for(let px=0;px<20;px++){
    let o=add(origin,add(mul(right,(px+.23-10)*.074),mul(up,(py+.37-7)*.086))),P=opticalProfile(G,o,d);
    if(P.at(-1)[1]===0){R.empty++;continue}R.profiles++;R.orig+=P.length;
    for(let tol of [.01]){let z=compress(P,tol),K=z.P.length,U=uniform(P,K),F=uniform(P,K,1.8),Q=tauDP(P,-Math.log1p(-tol));R.ops+=z.ops;if(z.max>tol+1e-10)R.viols++;
     let M={adaptive:z.P,tauBound:Q,uniformTau:U,uniformT:U,frontTau:F,frontT:F};for(let k of Object.keys(M))R.methods[k].knots+=M[k].length;
     let pmax=Object.fromEntries(Object.keys(M).map(k=>[k,0]));
     for(let j=0;j<=128;j++){let t=P[0][0]+(P.at(-1)[0]-P[0][0])*j/128,ref=transAt(P,t);for(let k of Object.keys(M)){let val=k.endsWith("T")?linT(M[k],t):transAt(M[k],t),e=Math.abs(ref-val),s=R.methods[k];s.max=Math.max(s.max,e);s.sq+=e*e;s.n++;pmax[k]=Math.max(pmax[k],e);if(k==="adaptive"&&e>tol+1e-10)R.viols++;}}
     for(let k of Object.keys(M))R.methods[k].profileMaxSum+=pmax[k];
    }
   }
  }
  for(let s of Object.values(R.methods)){s.rms=Math.sqrt(s.sq/s.n);s.avgProfileMax=s.profileMaxSum/R.profiles;}out.push(R);
 }return out;
}
function rgbStudy(){
 let result=[];
 for(let kind of ['straight','curl','cross','grazing']){
  let stats=Object.fromEntries(['deepAdaptive','deepUniformTau','deepUniformT','deepFrontTau','deepFrontT','oit','noShadow','factorized','jointMoment'].map(k=>[k,{e2:0,max:0,n:0,t2:0,tmax:0}]));
  let totals={ray:0,events:0,profiles:0,knots:0,originalKnots:0,maxMassError:0,opacityErr:0,jointViol:0},prev=null;
  for(let frame=0;frame<3;frame++){
    let G=geom(kind,frame,48),d=unit([.14*frame,0,1]),right=unit(cross([0,1,0],d)),origin=mul(d,-2),L=unit([-.42,-.23,-.85]),H=unit(add(L,mul(d,-1))),width=.07,all=[];
    for(let py=0;py<8;py++)for(let px=0;px<10;px++){
     let sums=Object.fromEntries(['ref',...Object.keys(stats)].map(k=>[k,[0,0,0]])),weighted=[[],[],[]],unlit=[[],[],[]],vTotals=[0,0,0],massTotals=[0,0,0];
     for(let sy=0;sy<6;sy++)for(let sx=0;sx<6;sx++){
      let o=add(origin,add(mul(right,(px+(sx+.5)/6-5)*.145),[0,(py+(sy+.5)/6-4)*.17,0])),r=integrate(G,o,d,Infinity,true);totals.ray++;totals.events+=r.con.length;
      let T=1,W=0,C=[0,0,0];for(let j=0;j<r.con.length;){let p=r.con[j],group=[];while(j<r.con.length&&r.con[j].z===p.z)group.push(r.con[j++]);
       let maxT=3,lo=add(p.pos,mul(L,maxT)),ld=mul(L,-1),P=opticalProfile(G,lo,ld),V=transAt(P,maxT),z=compress(P,.01),K=z.P.length,U=uniform(P,K),F=uniform(P,K,1.8),Va=transAt(z.P,maxT),Vu=transAt(U,maxT),Vt=linT(U,maxT),Vf=transAt(F,maxT),Vft=linT(F,maxT);
       totals.profiles++;totals.knots+=K;totals.originalKnots+=P.length;
       // independent direct chord integral to same receiver
       let check=integrate(G,lo,ld,maxT,false).T;totals.opacityErr=Math.max(totals.opacityErr,Math.abs(check-V));
       let mass=0,src=[0,0,0];
       for(let q of group){let S=f(dot(q.t,H),width),base=.08+.92*S;mass+=q.w;
        for(let k=0;k<3;k++){let w=q.w*q.col[k],v=w*base;src[k]+=v*V;for(let [key,vis] of [['ref',V],['deepAdaptive',Va],['deepUniformTau',Vu],['deepUniformT',Vt],['deepFrontTau',Vf],['deepFrontT',Vft],['noShadow',1]])sums[key][k]+=v*vis/36;
         weighted[k].push({...q,w:w*V/36});unlit[k].push({...q,w:w/36});vTotals[k]+=w*V/36;massTotals[k]+=w/36;}
       }
       let alpha=Math.min(1,mass/Math.max(1e-14,T)),zWeight=Math.max(.01,Math.min(3000,.03/(1e-5+(p.z/3)**4)));
       // weighted blended OIT with exact event source and exact background coverage.
       if(mass>0){for(let k=0;k<3;k++)C[k]+=src[k]/mass*alpha*zWeight;W+=alpha*zWeight;}T=Math.max(0,T-mass);
      }
      for(let k=0;k<3;k++)sums.oit[k]+=W?C[k]/W*(1-r.T)/36:0;
      totals.maxMassError=Math.max(totals.maxMassError,Math.abs(T-r.T));
     }
     for(let k=0;k<3;k++){
      if(massTotals[k]>0)sums.factorized[k]=vTotals[k]/massTotals[k]*(.08*massTotals[k]+.92*lighting(unlit[k],H,width));
      if(vTotals[k]>1e-12){
       let rows=weighted[k].filter(p=>p.w>1e-16),tree=build(rows),st={nodes:0,evals:0,accept:0},q=evalTree(tree,H,width,vTotals[k]*.005,st);
       sums.jointMoment[k]=.08*vTotals[k]+.92*q.val;if(Math.abs(sums.jointMoment[k]-sums.ref[k])>.92*q.err+1e-9)totals.jointViol++;
      }
     }
     all.push(sums);for(let key of Object.keys(stats)){let st=stats[key],e=Math.max(...sub(sums[key],sums.ref).map(Math.abs));st.e2+=e*e;st.max=Math.max(st.max,e);st.n++;
      if(prev){let er=Math.max(...sub(sub(sums[key],prev[all.length-1][key]),sub(sums.ref,prev[all.length-1].ref)).map(Math.abs));st.t2+=er*er;st.tmax=Math.max(st.tmax,er);}}
    }prev=all;
  }
  for(let s of Object.values(stats)){s.rms=Math.sqrt(s.e2/s.n);s.temporalRms=Math.sqrt(s.t2/160);}result.push({kind,totals,stats});
 }return result;
}
console.log(JSON.stringify({profiles:profileStudy(),rgb:rgbStudy()}));
