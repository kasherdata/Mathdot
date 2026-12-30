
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
 let W=rows.reduce((s,p)=>s+p.w,0),m=[0,0,0],M=Array(6).fill(0),radius=0,lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];
 for(let p of rows){let t=p.t,w=p.w/W;m=add(m,mul(t,w));M=add(M,mul([t[0]*t[0],t[1]*t[1],t[2]*t[2],t[0]*t[1],t[0]*t[2],t[1]*t[2]],w))}
 for(let p of rows){radius=Math.max(radius,norm(sub(p.t,m)));for(let i=0;i<3;i++){lo[i]=Math.min(lo[i],p.t[i]);hi[i]=Math.max(hi[i],p.t[i]);}}
 return {W,m,M,radius,lo,hi};
}
function build(rows){
 let n=moment(rows);n.size=rows.length;if(rows.length>4){let vari=[n.M[0]-n.m[0]**2,n.M[1]-n.m[1]**2,n.M[2]-n.m[2]**2],axis=vari.indexOf(Math.max(...vari));let s=rows.slice().sort((a,b)=>a.t[axis]-b.t[axis]),mid=s.length>>1;n.children=[build(s.slice(0,mid)),build(s.slice(mid))];}
 else n.rows=rows;return n;
}
function variance(n,H){return Math.max(0,n.M[0]*H[0]**2+n.M[1]*H[1]**2+n.M[2]*H[2]**2+2*(n.M[3]*H[0]*H[1]+n.M[4]*H[0]*H[2]+n.M[5]*H[1]*H[2])-dot(n.m,H)**2)}
function derivative3(lo,hi,s){let a=lo/s,b=hi/s,pts=[a,b];for(let z of [-Math.sqrt(3+Math.sqrt(6)),-Math.sqrt(3-Math.sqrt(6)),Math.sqrt(3-Math.sqrt(6)),Math.sqrt(3+Math.sqrt(6))])if(z>=a&&z<=b)pts.push(z);
 return Math.max(...pts.map(z=>Math.abs((3*z-z*z*z)*Math.exp(-z*z/2))))/s**3;}
function support(n,H){let l=0,h=0;for(let i=0;i<3;i++){let a=n.lo[i]*H[i],b=n.hi[i]*H[i];l+=Math.min(a,b);h+=Math.max(a,b);}let m=dot(n.m,H);return [Math.max(l,m-n.radius),Math.min(h,m+n.radius)];}
function approxNode(n,H,s){let m=dot(n.m,H),v=variance(n,H),d=Math.sqrt(v),[l,h]=support(n,H),rho=Math.max(m-l,h-m),R=Math.max(rho,d),M=derivative3(m-R,m+R,s);
 let val=n.W*.5*(f(m-d,s)+f(m+d,s)),err=n.W*M*(rho*v+d*v)/6;return {val,err};}
function evalTree(n,H,s,eps,stats){
 stats.nodes++;let [l,h]=support(n,H),min=l<=0&&h>=0?0:Math.min(Math.abs(l),Math.abs(h));
 if(min>=s*Math.sqrt(2*Math.log(n.W/eps))){stats.skip++;return {val:0,err:eps};}
 let A=approxNode(n,H,s);
 if(A.err<=eps&&n.size>=4){stats.evals+=2;stats.accept++;return A;}
 if(n.children){let z=n.children.map(c=>evalTree(c,H,s,eps*c.W/n.W,stats));return {val:z[0].val+z[1].val,err:z[0].err+z[1].err};}
 let val=0,err=0;for(let p of n.rows){let x=dot(p.t,H);if(Math.abs(x)>=s*Math.sqrt(2*Math.log(n.W/eps)))err+=eps*p.w/n.W;else{stats.evals++;val+=p.w*f(x,s);}}return {val,err};
}
function directGuard(rows,H,s){let val=0,evals=0;for(let p of rows){let x=dot(p.t,H);if(Math.abs(x)<s*Math.sqrt(2*Math.log(200))){val+=p.w*f(x,s);evals++;}}return {val,evals};}
function gaussian(n,H,s){let m=dot(n.m,H),v=variance(n,H);return n.W*s/Math.sqrt(s*s+v)*Math.exp(-.5*m*m/(s*s+v));}
function bins(rows){let groups=new Map();for(let p of rows){let t=p.t,k=[Math.round(t[0]*4),Math.round(t[1]*4),Math.round(t[2]*4)].join(',');if(!groups.has(k))groups.set(k,[]);groups.get(k).push(p)}return Array.from(groups.values()).map(moment)}
function weightedOIT(con,H,s){ // standard common depth weight approximation, using independent opacity per event
 // Since con.w are actual visible weights, reconstruct alpha from residual T front-to-back.
 let T=1,num=0,den=0;for(let p of con){let a=Math.min(1,p.w/Math.max(1e-12,T)),w=a*Math.exp(-.8*p.z);num+=w*f(dot(p.t,H),s);den+=w;T=Math.max(0,T-p.w)}return den?(1-T)*num/den:0;
}
function run(){
 let res=[];
 for(let kind of ['straight','curl','cross','grazing']){
  let stats=Object.fromEntries([.025,.08,.18].map(s=>[s,{n:0,mean2:0,meanMax:0,gauss2:0,gaussMax:0,bins2:0,binsMax:0,tree2:0,treeMax:0,treeBound:0,viol:0,evalExact:0,evalTree:0,evalBins:0,nodes:0,accept:0,skip:0,directEval:0,directMax:0,oit2:0,oitMax:0}])),rays=0,conCount=0,hit=0,tau=0,eventsCount=0,maxMassError=0,empty=0;
  for(let frame=0;frame<2;frame++){
   let G=geom(kind,frame,128),angle=.24*frame,d=unit([Math.sin(angle),0,Math.cos(angle)]),right=unit(cross([0,1,0],d)),up=[0,1,0],origin=mul(d,-2);
   for(let py=0;py<12;py++)for(let px=0;px<14;px++){
    let rows=[],rayOIT=[],mass=0;
    for(let sy=0;sy<4;sy++)for(let sx=0;sx<4;sx++){
      let x=(px+(sx+.5)/4-7)/14*1.7,y=(py+(sy+.5)/4-6)/12*1.5,o=add(origin,add(mul(right,x),mul(up,y))),r=integrate(G,o,d,Infinity,true);rays++;hit+=r.con.length>0;tau+=r.tau;eventsCount+=r.events;mass+=(1-r.T)/16;
      maxMassError=Math.max(maxMassError,Math.abs(r.con.reduce((s,p)=>s+p.w,0)-(1-r.T)));
      rayOIT.push(r.con);for(let p of r.con){rows.push({...p,w:p.w/16});}
    }
    if(!rows.length){empty++;continue}
    conCount+=rows.length;
    // Combine identical strand-segment tangent weights exactly before moments.
    let same=new Map();for(let p of rows){let k=p.id*8+p.j;if(!same.has(k))same.set(k,{...p});else same.get(k).w+=p.w;}let merged=[...same.values()],m=moment(merged),tree=build(merged),bb=bins(merged);
    for(let a=0;a<24;a++){
      let phi=2*Math.PI*(a+.21)/24,H=unit([Math.cos(phi)*.93,Math.sin(phi)*.36+.16,Math.sin(phi)*.76]);
      for(let s of [.025,.08,.18]){
       let z=stats[s],ref=lighting(merged,H,s),M=m.W*f(dot(m.m,H),s),ga=gaussian(m,H,s),bin=bb.reduce((sum,b)=>sum+b.W*f(dot(b.m,H),s),0),st={nodes:0,evals:0,accept:0,skip:0},q=evalTree(tree,H,s,m.W*.005,st),oit=rayOIT.reduce((sum,c)=>sum+weightedOIT(c,H,s),0)/16;
       let dg=directGuard(merged,H,s);z.directEval+=dg.evals;z.directMax=Math.max(z.directMax,Math.abs(dg.val-ref));z.skip+=st.skip;z.n++;for(let [name,val] of [['mean',M],['gauss',ga],['bins',bin],['tree',q.val],['oit',oit]]){let e=Math.abs(val-ref);z[name+'2']+=e*e;z[name+'Max']=Math.max(z[name+'Max'],e);}
       if(Math.abs(q.val-ref)>q.err+1e-10)z.viol++;z.treeBound=Math.max(z.treeBound,q.err);z.evalExact+=merged.length;z.evalTree+=st.evals;z.evalBins+=bb.length;z.nodes+=st.nodes;z.accept+=st.accept;
      }
    }
   }
  }
  for(let s of Object.values(stats)){for(let k of ['mean','gauss','bins','tree','oit'])s[k+'Rms']=Math.sqrt(s[k+'2']/s.n);}
  res.push({kind,rays,conCount,hit,tau,eventsCount,maxMassError,empty,stats});
 }return res;
}
console.log(JSON.stringify(run()));
