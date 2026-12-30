
const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,s)=>a.map(x=>x*s),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>Math.sqrt(dot(a,a)),unit=a=>mul(a,1/norm(a)),cross2=(a,b)=>a[0]*b[1]-a[1]*b[0];
const H=2.7,L=[-1.1,1.1,-.75,.75],AREA=(L[1]-L[0])*(L[3]-L[2]),E=1e-10;
function box(x,y,z,w,d,h,angle=0){let c=Math.cos(angle),s=Math.sin(angle),p=[];for(let i=0;i<8;i++){let X=(i&1?.5:-.5)*w,Y=(i&2?.5:-.5)*d;p.push([x+X*c-Y*s,y+X*s+Y*c,z+(i&4?h:0)]);}return [[0,2,3,1],[4,5,7,6],[0,1,5,4],[2,6,7,3],[0,4,6,2],[1,3,7,5]].map(f=>f.map(i=>p[i]));}
function cylinder(x,y,z,r,h,N=12,tilt=0){let p=[],q=[];for(let i=0;i<N;i++){let a=i*2*Math.PI/N;p.push([x+r*Math.cos(a),y+r*Math.sin(a),z]);q.push([x+r*.8*Math.cos(a)+tilt,y+r*.8*Math.sin(a),z+h]);}return [p.slice().reverse(),q,...p.map((a,i)=>[a,p[(i+1)%N],q[(i+1)%N],q[i]])];}
function scene(kind,f){
 let faces=[];
 if(kind==='furnished'){faces.push(...box(-.4,.05,.67,1.15,.77,.09,.16),...box(-.8,-.25,.03,.08,.08,.64),...box(-.02,-.25,.03,.08,.08,.64),...box(-.8,.33,.03,.08,.08,.64),...box(-.02,.33,.03,.08,.08,.64),...box(.68,.32,.38,.48,.45,.07,-.2),...box(.68,.55,.42,.48,.07,.52,-.2),...box(.52,.18,.03,.065,.065,.35),...box(.82,.18,.03,.065,.065,.35),...cylinder(-.37,-.25,.76,.12,.27,10,.05));}
 if(kind==='curved'){faces.push(...cylinder(-.25,.07,.08,.24,.96,14,.15),...cylinder(.48,-.18,.26,.19,.62,12,-.12),...box(.22,.35,.6,.92,.07,.78,.68),...box(-.66,-.33,.24,.65,.055,.07,-.4));}
 if(kind==='thin'){faces.push(...box(-.36+.09*f,-.09,.12,.025,1.2,1.25,.4),...box(.42-.06*f,.17,.34,1.0,.025,.63,-.4),...box(.18,.21,.035,.025,.8,.2,.2),...cylinder(-.14,.43,.84,.13,.42,10,.04),...box(-.45,.5,1.18,.72,.08,.08,.22));}
 return faces;
}
function proj(P,R){return [R[0]+(P[0]-R[0])*H/P[2],R[1]+(P[1]-R[1])*H/P[2]]}
function rectCorners(B){return [[B[0],B[2]],[B[1],B[2]],[B[1],B[3]],[B[0],B[3]]]}
function area(P){return .5*P.reduce((s,p,i)=>s+cross2(p,P[(i+1)%P.length]),0)}
function clipPoly(P,B){for(let [axis,val,sign] of [[0,B[0],1],[0,B[1],-1],[1,B[2],1],[1,B[3],-1]]){let out=[];for(let i=0;i<P.length;i++){let a=P[i],b=P[(i+1)%P.length],u=sign*(a[axis]-val),v=sign*(b[axis]-val);if(u>=0)out.push(a);if((u>=0)!==(v>=0)){let t=u/(u-v);out.push(add(a,mul(sub(b,a),t)))}}P=out;if(P.length<3)return [];}return P;}
function irradiance(P,R){if(P.length<3)return 0;let q=P.map(p=>unit([p[0]-R[0],p[1]-R[1],H])),sum=0;for(let i=0;i<q.length;i++){let a=q[i],b=q[(i+1)%q.length],v=cross(a,b),l=norm(v);if(l>1e-14)sum+=Math.atan2(l,dot(a,b))*v[2]/l;}return Math.abs(sum)*.5;}
function K(x,y,R){let q=(x-R[0])**2+(y-R[1])**2+H*H;return H*H/(q*q)}
function polyRef(F,R){
 let P=F.map(p=>clipPoly(p.map(a=>proj(a,R)),L)).filter(p=>p.length>=3&&Math.abs(area(p))>1e-12),xs=[L[0],L[1]],edges=[];
 for(let Q of P)for(let i=0;i<Q.length;i++){let a=Q[i],b=Q[(i+1)%Q.length];xs.push(a[0]);if(Math.abs(a[0]-b[0])>1e-13){let m=(b[1]-a[1])/(b[0]-a[0]);edges.push({a,b,m,c:a[1]-m*a[0],l:Math.min(a[0],b[0]),r:Math.max(a[0],b[0])});}}
 for(let i=0;i<edges.length;i++)for(let j=0;j<i;j++){let a=edges[i],b=edges[j];if(Math.abs(a.m-b.m)<1e-13)continue;let x=(b.c-a.c)/(a.m-b.m);if(x>Math.max(a.l,b.l)&&x<Math.min(a.r,b.r))xs.push(x);}
 xs.sort((a,b)=>a-b);let vis=0,visibleArea=0,traps=0;
 for(let i=1;i<xs.length;i++){let l=xs[i-1],r=xs[i];if(r-l<1e-10)continue;let x=(l+r)/2,intervals=[];
  for(let Q of P){let hit=[];for(let j=0;j<Q.length;j++){let a=Q[j],b=Q[(j+1)%Q.length];if(x<=Math.min(a[0],b[0])||x>=Math.max(a[0],b[0]))continue;let m=(b[1]-a[1])/(b[0]-a[0]),c=a[1]-m*a[0];hit.push({m,c,y:m*x+c});}if(hit.length>=2){hit.sort((a,b)=>a.y-b.y);intervals.push([hit[0],hit.at(-1)]);}}
  intervals.sort((a,b)=>a[0].y-b[0].y);let low={m:0,c:L[2],y:L[2]};
  function emit(a,b){if(b.y-a.y<1e-11)return;let Q=[[l,a.m*l+a.c],[r,a.m*r+a.c],[r,b.m*r+b.c],[l,b.m*l+b.c]];vis+=irradiance(Q,R);visibleArea+=(r-l)*(b.y-a.y);traps++;}
  for(let [a,b] of intervals){if(a.y>low.y)emit(low,a);if(b.y>low.y)low=b;}
  emit(low,{m:0,c:L[3],y:L[3]});
 }return {vis,visibleArea,traps,polys:P.length,edges:edges.length};
}
function triangles(F){return F.flatMap((p,id)=>p.slice(1,-1).map((_,j)=>({p:[p[0],p[j+1],p[j+2]],id})));}
function intersect(o,d,p){let e1=sub(p[1],p[0]),e2=sub(p[2],p[0]),h=cross(d,e2),a=dot(e1,h);if(Math.abs(a)<1e-13)return -1;let s=sub(o,p[0]),f=1/a,u=f*dot(s,h);if(u<-1e-10||u>1+1e-10)return -1;let q=cross(s,e1),v=f*dot(d,q);if(v<-1e-10||u+v>1+1e-10)return -1;let t=f*dot(e2,q);return t>1e-10&&t<1-1e-10?t:-1;}
function ray(T,R,x,y,depth=false,ids=null){let o=[...R,0],d=[x-R[0],y-R[1],H],q=-1,tests=0;for(let tr of T){if(ids&&!ids.has(tr.id))continue;tests++;let z=intersect(o,d,tr.p);if(z>=0){if(!depth)return {v:0,tests};q=Math.max(q,z*H);}}return {v:depth?q:1,tests};}
function prep(F,B){
 let corners=rectCorners(B),P=[];for(let i=0;i<F.length;i++){
  let Q=corners.map(r=>F[i].map(p=>proj(p,r))),flat=Q.flat(),bb=[Math.min(...flat.map(p=>p[0])),Math.max(...flat.map(p=>p[0])),Math.min(...flat.map(p=>p[1])),Math.max(...flat.map(p=>p[1]))];
  if(bb[1]<L[0]-E||bb[0]>L[1]+E||bb[3]<L[2]-E||bb[2]>L[3]+E)continue;
  let a=Q.map(area),sign=a.every(x=>x>E)?1:a.every(x=>x<-E)?-1:0;
  let edges=sign?F[i].map((_,j)=>Q.map(q=>{let p=q[j],e=sub(q[(j+1)%q.length],p);return [-sign*e[1],sign*e[0],sign*(e[1]*p[0]-e[0]*p[1])];})):null;
  P.push({id:i,bb,edges});
 }return P;
}
function classify(P,B,stats){let candidates=new Set();for(let p of P){
 stats.face++;let a=p.bb;if(a[1]<B[0]-E||a[0]>B[1]+E||a[3]<B[2]-E||a[2]>B[3]+E)continue;
 if(!p.edges){candidates.add(p.id);continue}let inside=true,out=false;
 for(let edge of p.edges){let lo=Infinity,hi=-Infinity;stats.edges++;for(let [A,C,D] of edge){let x=A*B[0],xx=A*B[1],y=C*B[2],yy=C*B[3];lo=Math.min(lo,Math.min(x,xx)+Math.min(y,yy)+D);hi=Math.max(hi,Math.max(x,xx)+Math.max(y,yy)+D);}if(hi<-E){out=true;break;}if(lo<E)inside=false;}
 if(out)continue;if(inside)return {type:0,ids:new Set([p.id])};candidates.add(p.id);
 }return candidates.size?{type:2,ids:candidates}:{type:1,ids:candidates};}
function cellTree(P,depth){
 let cells=[],stats={face:0,edges:0,ambig:0,visible:0,blocked:0};
 function rec(A,d){let c=classify(P,A,stats);if(c.type!==2||d===depth){cells.push({B:A,...c});stats[c.type===0?"blocked":c.type===1?"visible":"ambig"]++;return}
 let x=(A[0]+A[1])/2,y=(A[2]+A[3])/2,subP=P.filter(p=>c.ids.has(p.id));for(let B of [[A[0],x,A[2],y],[x,A[1],A[2],y],[A[0],x,y,A[3]],[x,A[1],y,A[3]]])rec2(subP,B,d+1);
 }
 function rec2(Ap,A,d){let c=classify(Ap,A,stats);if(c.type!==2||d===depth){cells.push({B:A,...c});stats[c.type===0?"blocked":c.type===1?"visible":"ambig"]++;return}
 let x=(A[0]+A[1])/2,y=(A[2]+A[3])/2,subP=Ap.filter(p=>c.ids.has(p.id));for(let B of [[A[0],x,A[2],y],[x,A[1],A[2],y],[A[0],x,y,A[3]],[x,A[1],y,A[3]]])rec2(subP,B,d+1);}
 rec(L,0);return {cells,stats};
}
function halton(i,b){let q=0,f=1;while(i){f/=b;q+=(i%b)*f;i=Math.floor(i/b)}return q}
function seq(i,s){return [(halton(i+1,2)+s*.61803398875)%1,(halton(i+1,3)+s*.41421356237)%1]}
function sampleRect(B,u,v){return [B[0]+(B[1]-B[0])*u,B[2]+(B[3]-B[2])*v]}
function direct(T,R,N,s){let sum=0,tests=0;for(let i=0;i<N;i++){let [x,y]=sampleRect(L,...seq(i,s)),r=ray(T,R,x,y);sum+=r.v*K(x,y,R);tests+=r.tests;}return {val:AREA*sum/N,tests,rays:N}}
function hybrid(T,R,cache,N,s){
 let V=cache.cells.filter(a=>a.type===1),B=cache.cells.filter(a=>a.type===0),A=cache.cells.filter(a=>a.type===2),invert=B.length+1<V.length,base=invert?irradiance(rectCorners(L),R):0,count=invert?1:0;
 for(let a of (invert?B:V)){base+=(invert?-1:1)*irradiance(rectCorners(a.B),R);count++;}
 if(!A.length)return {val:base,tests:0,rays:0,ltc:count,area:0};
 let cum=[],tot=0;for(let a of A){tot+=(a.B[1]-a.B[0])*(a.B[3]-a.B[2]);cum.push(tot)}
 let sum=0,tests=0;for(let i=0;i<N;i++){let u=(i+(halton(i+1,5)+s*.2718281828)%1)/N*tot,k=0;while(cum[k]<u)k++;let p=A[k], [x,y]=sampleRect(p.B,...seq(i,s));let r=ray(T,R,x,y,false,p.ids);tests+=r.tests;sum+=(invert?1-r.v:r.v)*K(x,y,R);}
 // Equal-area leaf cells at max depth, sample allocation stratified: N may not divide count, use area-bin random offset for unbiased selection.
 return {val:base+(invert?-1:1)*tot*sum/N,tests,rays:N,ltc:count,area:tot/AREA};
}
function pcss(T,R,N,s,maxZ){let ns=Math.max(4,Math.floor(N/4)),sum=0,n=0,tests=0,rays=0,ratio=maxZ/(H-maxZ);
 for(let i=0;i<ns;i++){let [x,y]=sampleRect(L,...seq(i,s)),p=[R[0]+x*ratio,R[1]+y*ratio],z=ray(T,p,0,0,true);tests+=z.tests;rays++;if(z.v>=0){sum+=z.v;n++;}}
 if(!n)return {val:irradiance(rectCorners(L),R),tests,rays};
 let mean=sum/n,scale=mean/(H-mean),v=0;for(let i=0;i<N-ns;i++){let [x,y]=sampleRect(L,...seq(i+ns,s)),p=[R[0]+x*scale,R[1]+y*scale],r=ray(T,p,0,0);tests+=r.tests;rays++;v+=r.v*K(x,y,R);}
 return {val:AREA*v/(N-ns),tests,rays};
}
function run(){
 let rows=[];
 for(let kind of ['furnished','curved','thin']){
 let st=Object.fromEntries(['direct16','direct32','pcss32','hybrid16','hybrid32'].map(k=>[k,{sq:0,max:0,n:0,tsq:0,tmax:0,tests:0,rays:0,ltc:0,area:0}])),refStats={traps:0,polys:0,edges:0,n:0},cacheStats={face:0,edges:0,ambig:0,visible:0,blocked:0,tiles:0,certChecks:0,viol:0},prev=null,brute={n:0,max:0};
 for(let frame=0;frame<3;frame++){let F=scene(kind,frame),T=triangles(F),maxZ=Math.max(...F.flat().map(p=>p[2])),grid=[],nx=20,ny=16,step=.14,startX=-1.4,startY=-1.12;
  for(let ty=0;ty<ny;ty+=4)for(let tx=0;tx<nx;tx+=4){
   let tile=[startX+tx*step,startX+(tx+4)*step,startY+ty*step,startY+(ty+4)*step],P=prep(F,tile),cache=cellTree(P,3);cacheStats.tiles++;for(let k of ['face','edges','ambig','visible','blocked'])cacheStats[k]+=cache.stats[k];
   // Held-out exact ray tests of certified cells at interior tile positions.
   let rr=[tile[0]+.371*(tile[1]-tile[0]),tile[2]+.629*(tile[3]-tile[2])];
   for(let cell of cache.cells){let p=sampleRect(cell.B,.273,.681),q=ray(T,rr,...p);cacheStats.certChecks++;if(cell.type!==2&&q.v!==cell.type)cacheStats.viol++;if(cell.type===2&&q.v!==ray(T,rr,...p,false,cell.ids).v)cacheStats.viol++;}
   for(let j=0;j<4;j++)for(let i=0;i<4;i++){
    let px=tx+i,py=ty+j,R=[startX+(px+.5)*step,startY+(py+.5)*step],full=irradiance(rectCorners(L),R),ref=polyRef(F,R),seed=(px+1)*.731+(py+1)*.417;
    refStats.n++;for(let k of ['traps','polys','edges'])refStats[k]+=ref[k];
    if(px%7===0&&py%5===0){let S=direct(T,R,1024,seed);brute.n++;brute.max=Math.max(brute.max,Math.abs(S.val-ref.vis)/full);}
    let methods={direct16:direct(T,R,16,seed),direct32:direct(T,R,32,seed),pcss32:pcss(T,R,32,seed,maxZ),hybrid16:hybrid(T,R,cache,16,seed),hybrid32:hybrid(T,R,cache,32,seed)},idx=py*nx+px;
    grid[idx]={ref:ref.vis/full,vals:Object.fromEntries(Object.entries(methods).map(([k,v])=>[k,v.val/full]))};
    for(let [k,v] of Object.entries(methods)){let a=st[k],e=Math.abs(v.val-ref.vis)/full;a.sq+=e*e;a.max=Math.max(a.max,e);a.n++;a.tests+=v.tests;a.rays+=v.rays;a.ltc+=v.ltc||0;a.area+=v.area||0;if(prev){let q=Math.abs((grid[idx].vals[k]-prev[idx].vals[k])-(grid[idx].ref-prev[idx].ref));a.tsq+=q*q;a.tmax=Math.max(a.tmax,q);}}
   }
  }prev=grid;
 }
 for(let a of Object.values(st)){a.rms=Math.sqrt(a.sq/a.n);a.temporal=Math.sqrt(a.tsq/(2*320));a.avgRays=a.rays/a.n;a.avgLTC=a.ltc/a.n;a.avgAmbigArea=a.area/a.n;}
 rows.push({kind,st,refStats,cacheStats,brute});
 }return rows;
}
console.log(JSON.stringify(run()));
