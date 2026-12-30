
const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,s)=>a.map(x=>x*s),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>Math.sqrt(dot(a,a)),unit=a=>mul(a,1/norm(a)),cross2=(a,b)=>a[0]*b[1]-a[1]*b[0];
const H=2.7,L=[-1.1,1.1,-.75,.75],AREA=(L[1]-L[0])*(L[3]-L[2]),E=1e-10;
let gid=0;function tagged(F){let id=gid++;for(let p of F)p.g=id;return F;}
function box(x,y,z,w,d,h,angle=0){let c=Math.cos(angle),s=Math.sin(angle),p=[];for(let i=0;i<8;i++){let X=(i&1?.5:-.5)*w,Y=(i&2?.5:-.5)*d;p.push([x+X*c-Y*s,y+X*s+Y*c,z+(i&4?h:0)]);}return tagged([[0,2,3,1],[4,5,7,6],[0,1,5,4],[2,6,7,3],[0,4,6,2],[1,3,7,5]].map(f=>f.map(i=>p[i])));}
function cylinder(x,y,z,r,h,N=12,tilt=0){let p=[],q=[];for(let i=0;i<N;i++){let a=i*2*Math.PI/N;p.push([x+r*Math.cos(a),y+r*Math.sin(a),z]);q.push([x+r*.8*Math.cos(a)+tilt,y+r*.8*Math.sin(a),z+h]);}return tagged([p.slice().reverse(),q,...p.map((a,i)=>[a,p[(i+1)%N],q[(i+1)%N],q[i]])]);}
function scene(kind,f){
 gid=0;let faces=[];
 if(kind==='furnished'){faces.push(...box(-.4,.05,.67,1.15,.77,.09,.16),...box(-.8,-.25,.03,.08,.08,.64),...box(-.02,-.25,.03,.08,.08,.64),...box(-.8,.33,.03,.08,.08,.64),...box(-.02,.33,.03,.08,.08,.64),...box(.68,.32,.38,.48,.45,.07,-.2),...box(.68,.55,.42,.48,.07,.52,-.2),...box(.52,.18,.03,.065,.065,.35),...box(.82,.18,.03,.065,.065,.35),...cylinder(-.37,-.25,.76,.12,.27,10,.05));}
 if(kind==='curved'){faces.push(...cylinder(-.25,.07,.08,.24,.96,14,.15),...cylinder(.48,-.18,.26,.19,.62,12,-.12),...box(.22,.35,.6,.92,.07,.78,.68),...box(-.66,-.33,.24,.65,.055,.07,-.4));}
 if(kind==='dense'){for(let i=0;i<5;i++)for(let j=0;j<4;j++){let x=(i-2)*.48+.06*Math.sin(j*4+f*.2),y=(j-1.5)*.44;faces.push(...box(x,y,.08+.12*((i+j)%3),.06+.04*(i%2),.15+.09*(j%2),.35+.21*((i*3+j)%5),.27*i-.31*j));}for(let i=0;i<6;i++)faces.push(...cylinder((i%3-1)*.66,(Math.floor(i/3)-.5)*.74,.55+.1*(i%2),.11+.015*(i%3),.52,8,.05));}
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

function hull(P){P=P.slice().sort((a,b)=>a[0]-b[0]||a[1]-b[1]);let U=[],D=[];for(let q of P){while(U.length>1&&cross2(sub(U.at(-1),U.at(-2)),sub(q,U.at(-1)))<=1e-12)U.pop();U.push(q);}for(let q of P.slice().reverse()){while(D.length>1&&cross2(sub(D.at(-1),D.at(-2)),sub(q,D.at(-1)))<=1e-12)D.pop();D.push(q);}return [...U.slice(0,-1),...D.slice(0,-1)];}
function intersection(P,Q){for(let i=0;i<Q.length;i++){let a=Q[i],b=Q[(i+1)%Q.length],e=sub(b,a),out=[];for(let j=0;j<P.length;j++){let u=P[j],v=P[(j+1)%P.length],x=cross2(e,sub(u,a)),y=cross2(e,sub(v,a));if(x>=0)out.push(u);if((x>=0)!==(y>=0))out.push(add(u,mul(sub(v,u),x/(x-y))));}P=out;if(P.length<3)return [];}return P;}
function groups(F){let gs=new Map();for(let P of F){if(!gs.has(P.g))gs.set(P.g,[]);gs.get(P.g).push(P);}return [...gs.entries()].map(([id,faces])=>{let v=[...new Map(faces.flat().map(p=>[p.join(','),p])).values()],center=mul(v.reduce(add,[0,0,0]),1/v.length),planes=[];
 for(let f of faces){let n=unit(cross(sub(f[1],f[0]),sub(f[2],f[0])));if(dot(n,sub(center,f[0]))>0)n=mul(n,-1);let c=-dot(n,f[0]);if(f.some(q=>Math.abs(dot(n,q)+c)>1e-8)||v.some(q=>dot(n,q)+c>1e-8)||v.some(q=>q[2]<=0||q[2]>=H))throw Error("nonconvex");planes.push([n,c]);}
 return {id,v,planes};});}
function groupRay(G,R,x,y,ids=null,depth=false){let o=[...R,0],d=[x-R[0],y-R[1],H],tests=0,hit=-1;for(let g of G){if(ids&&!ids.has(g.id))continue;let lo=0,hi=1;for(let [n,c] of g.planes){tests++;let p=dot(n,o)+c,q=dot(n,d);if(Math.abs(q)<1e-13){if(p>E){lo=1;hi=0;break;}continue}let t=-p/q;if(q>0)hi=Math.min(hi,t);else lo=Math.max(lo,t);if(lo>hi)break;}
 if(lo<=hi&&hi>=0&&lo<=1){if(!depth)return {v:0,tests};hit=Math.max(hit,hi*H);}}
 return {v:depth?hit:1,tests};}
function prepG(G,tile){return G.map(g=>{let h=rectCorners(tile).map(r=>hull(g.v.map(p=>proj(p,r)))),outer=hull(h.flat()),inner=h.reduce((a,b)=>intersection(a,b),rectCorners(L));
 let bb=[Math.min(...outer.map(p=>p[0])),Math.max(...outer.map(p=>p[0])),Math.min(...outer.map(p=>p[1])),Math.max(...outer.map(p=>p[1]))],edges=P=>P.map((p,i)=>{let e=sub(P[(i+1)%P.length],p);return [-e[1],e[0],e[1]*p[0]-e[0]*p[1]];});
 return {id:g.id,bb,outer:edges(outer),inner:inner.length>=3?edges(inner):[]};
 }).filter(p=>p.bb[1]>=L[0]-E&&p.bb[0]<=L[1]+E&&p.bb[3]>=L[2]-E&&p.bb[2]<=L[3]+E)}
function classG(P,B,st){let ids=new Set(),loHi=([a,b,c])=>[Math.min(a*B[0],a*B[1])+Math.min(b*B[2],b*B[3])+c,Math.max(a*B[0],a*B[1])+Math.max(b*B[2],b*B[3])+c];
 for(let p of P){st.face++;if(p.bb[1]<B[0]-E||p.bb[0]>B[1]+E||p.bb[3]<B[2]-E||p.bb[2]>B[3]+E)continue;let out=false;for(let e of p.outer){st.edges++;if(loHi(e)[1]<-E){out=true;break}}if(out)continue;let inAll=p.inner.length>0;for(let e of p.inner){st.edges++;if(loHi(e)[0]<E){inAll=false;break}}if(inAll)return {type:0,ids:new Set([p.id])};ids.add(p.id);}
 return {type:ids.size?2:1,ids};
}
function cacheG(P,depth,analytic){
 let cells=[],stats={face:0,edges:0,ambig:0,visible:0,blocked:0,analytic:0,ids:0};
 function rec(Ap,A,d){let c=classG(Ap,A,stats);if(c.type===2&&analytic&&c.ids.size<=analytic)c.type=3;
 if(c.type!==2||d===depth){cells.push({B:A,...c});stats[c.type===0?'blocked':c.type===1?'visible':c.type===3?'analytic':'ambig']++;stats.ids+=c.ids.size;return}
 let x=(A[0]+A[1])/2,y=(A[2]+A[3])/2,Q=Ap.filter(p=>c.ids.has(p.id));for(let B of [[A[0],x,A[2],y],[x,A[1],A[2],y],[A[0],x,y,A[3]],[x,A[1],y,A[3]]])rec(Q,B,d+1);}
 rec(P,L,0);return {cells,stats};
}
function directG(G,R,N,s,cache=null){let sum=0,tests=0,rays=0,look=0;for(let i=0;i<N;i++){let [x,y]=sampleRect(L,...seq(i,s)),cell=null;if(cache){for(let q of cache.cells){look++;if(x>=q.B[0]&&x<=q.B[1]&&y>=q.B[2]&&y<=q.B[3]){cell=q;break}}}
 let r=cell&&cell.type<2?{v:cell.type,tests:0}:groupRay(G,R,x,y,cell?.ids);tests+=r.tests;if(!cell||cell.type>=2)rays++;sum+=r.v*K(x,y,R);}return {val:AREA*sum/N,tests,rays,look,ltc:0,area:0,hulls:0};}
function hybridG(G,R,cache,N,s,eps=0){
 let V=cache.cells.filter(a=>a.type===1),B=cache.cells.filter(a=>a.type===0),A=cache.cells.filter(a=>a.type===2),C=cache.cells.filter(a=>a.type===3),invert=B.length+1<V.length,base=invert?irradiance(rectCorners(L),R):0,ltc=invert?1:0,hulls=0,clipOps=0,hm=new Map();
 for(let a of (invert?B:V)){base+=(invert?-1:1)*irradiance(rectCorners(a.B),R);ltc++;}
 for(let a of C){let Q=[];for(let id of a.ids){if(!hm.has(id)){hm.set(id,hull(G.find(g=>g.id===id).v.map(p=>proj(p,R))));hulls++;}let p=hm.get(id);clipOps+=p.length*4;Q.push(clipPoly(p,a.B));}
 let blocked=0;for(let p of Q)if(p.length>=3){blocked+=irradiance(p,R);ltc++;}
 if(Q.length===2&&Q[0].length>=3&&Q[1].length>=3){let q=intersection(Q[0],Q[1]);clipOps+=Q[0].length*Q[1].length;if(q.length>=3){blocked-=irradiance(q,R);ltc++;}}
 if(invert)base-=blocked;else{base+=irradiance(rectCorners(a.B),R)-blocked;ltc++;}
 }
 if(!A.length)return {val:base,tests:0,rays:0,ltc,area:0,hulls,clipOps,bound:0,cert:1};
 let bound=A.reduce((acc,p)=>{let b=p.B,dx=Math.max(0,b[0]-R[0],R[0]-b[1]),dy=Math.max(0,b[2]-R[1],R[1]-b[3]);return acc+(b[1]-b[0])*(b[3]-b[2])*H*H/(H*H+dx*dx+dy*dy)**2;},0),full=irradiance(rectCorners(L),R);if(eps&&bound/(2*full)<=eps)return {val:Math.max(0,Math.min(full,base+(invert?-1:1)*bound/2)),tests:0,rays:0,ltc,area:0,hulls,clipOps,bound:bound/(2*full),cert:1};
 let cum=[],tot=0;for(let a of A){tot+=(a.B[1]-a.B[0])*(a.B[3]-a.B[2]);cum.push(tot)}
 let sum=0,tests=0;for(let i=0;i<N;i++){let u=(i+(halton(i+1,5)+s*.2718281828)%1)/N*tot,k=0;while(cum[k]<u)k++;let p=A[k],[x,y]=sampleRect(p.B,...seq(i,s)),r=groupRay(G,R,x,y,p.ids);tests+=r.tests;sum+=(invert?1-r.v:r.v)*K(x,y,R);}
 return {val:base+(invert?-1:1)*tot*sum/N,tests,rays:N,ltc,area:tot/AREA,hulls,clipOps,bound:bound/(2*full),cert:0};
}
function pcssG(G,R,N,s,maxZ,oracle=false){let ns=Math.max(4,Math.floor(N/4)),sum=0,n=0,tests=0,rays=0,ratio=maxZ/(H-maxZ);
 for(let i=0;i<ns;i++){let [x,y]=sampleRect(L,...seq(i,s)),p=oracle?R:[R[0]+x*ratio,R[1]+y*ratio],z=oracle?groupRay(G,R,x,y,null,true):groupRay(G,p,0,0,null,true);tests+=z.tests;rays++;if(z.v>=0){sum+=z.v;n++;}}
 if(!n)return {val:irradiance(rectCorners(L),R),tests,rays,ltc:1};
 let mean=sum/n,scale=mean/(H-mean),v=0;for(let i=0;i<N-ns;i++){let [x,y]=sampleRect(L,...seq(i+ns,s)),p=[R[0]+x*scale,R[1]+y*scale],r=groupRay(G,p,0,0);tests+=r.tests;rays++;v+=r.v*K(x,y,R);}
 return {val:AREA*v/(N-ns),tests,rays};
}

function hullIdx(g,R){let P=g.v.map((p,i)=>({q:proj(p,R),i})).sort((a,b)=>a.q[0]-b.q[0]||a.q[1]-b.q[1]),U=[],D=[];for(let p of P){while(U.length>1&&cross2(sub(U.at(-1).q,U.at(-2).q),sub(p.q,U.at(-1).q))<=1e-12)U.pop();U.push(p);}for(let p of P.slice().reverse()){while(D.length>1&&cross2(sub(D.at(-1).q,D.at(-2).q),sub(p.q,D.at(-1).q))<=1e-12)D.pop();D.push(p);}return [...U.slice(0,-1),...D.slice(0,-1)].map(p=>p.i);}
const orient=(a,b,c)=>cross2(sub(b,a),sub(c,a));
const pointAt=(p,r)=>p.fixed?p.q:proj(p.q,r);
const lineAt=(e,r)=>[pointAt(e.a,r),pointAt(e.b,r)];
function ibox(E,corners){let P=corners.flatMap(r=>lineAt(E,r));return [Math.min(...P.map(p=>p[0])),Math.max(...P.map(p=>p[0])),Math.min(...P.map(p=>p[1])),Math.max(...P.map(p=>p[1]))];}
function overlap(a,b){return a[0]<=b[1]+E&&a[1]>=b[0]-E&&a[2]<=b[3]+E&&a[3]>=b[2]-E}
function crossParams(e,f,r){let [a,b]=lineAt(e,r),[c,d]=lineAt(f,r),u=sub(b,a),v=sub(d,c),den=cross2(u,v);return {N:cross2(sub(c,a),v),D:den,t:cross2(sub(c,a),v)/den,s:cross2(sub(c,a),u)/den};}
function bernsteinMin(fn,B){
 let V=[0,.5,1].map(y=>[0,.5,1].map(x=>fn([B[0]+x*(B[1]-B[0]),B[2]+y*(B[3]-B[2])])));
 let conv=a=>[a[0],2*a[1]-.5*(a[0]+a[2]),a[2]];V=V.map(conv);let A=[0,1,2].map(i=>conv(V.map(v=>v[i])));return Math.min(...A.flat());
}
function cacheTopology(G,tile){
 let corners=rectCorners(tile),R=[(tile[0]+tile[1])/2,(tile[2]+tile[3])/2],st={hull:0,pairs:0,pairCorners:0,order:0,edges:0,crosses:0,segments:0};
 let candidates=prepG(G,tile),polys=[{id:-1,V:rectCorners(L).map(q=>({q,fixed:true}))}],fail=reason=>({ok:false,reason,st,candidates:candidates.length});
 for(let p of candidates){let g=G.find(x=>x.id===p.id),ix=hullIdx(g,R);if(ix.length<3)return fail("degenerate hull");
  for(let [n,d] of g.planes){let v=corners.map(r=>dot(n,[...r,0])+d);st.hull+=4;if(!(v.every(x=>x>1e-9)||v.every(x=>x<-1e-9)))return fail("hull event");}
  polys.push({id:g.id,V:ix.map(i=>({q:g.v[i],fixed:false}))});
 }
 let edges=[];for(let p of polys){let V=p.V;for(let i=0;i<V.length;i++){let e={id:edges.length,g:p.id,a:V[i],b:V[(i+1)%V.length],cuts:[]};e.bb=ibox(e,corners);if(overlap(e.bb,L))edges.push(e);}}
 st.edges=edges.length;
 function signs(v){return v.every(x=>x>1e-9)?1:v.every(x=>x<-1e-9)?-1:0}
 for(let i=0;i<edges.length;i++)for(let j=0;j<i;j++){
  let e=edges[i],f=edges[j];if(e.g===f.g||!overlap(e.bb,f.bb))continue;let joint=[Math.max(e.bb[0],f.bb[0]),Math.min(e.bb[1],f.bb[1]),Math.max(e.bb[2],f.bb[2]),Math.min(e.bb[3],f.bb[3])];if(!overlap(joint,L))continue;st.pairs++;
  let A=[[],[],[],[]];for(let r of corners){let [a,b]=lineAt(e,r),[c,d]=lineAt(f,r);A[0].push(orient(a,b,c));A[1].push(orient(a,b,d));A[2].push(orient(c,d,a));A[3].push(orient(c,d,b));}st.pairCorners+=16;
  let s=A.map(signs);if(s[0]&&s[0]===s[1]||s[2]&&s[2]===s[3])continue;
  if(s.some(x=>!x))return fail("edge event");
  if(s[0]!==s[1]&&s[2]!==s[3]){let q=crossParams(e,f,R);if(!(q.t>1e-9&&q.t<1-1e-9&&q.s>1e-9&&q.s<1-1e-9))return fail("cross invalid");e.cuts.push({other:f.id,t:q.t});f.cuts.push({other:e.id,t:q.s});st.crosses++;}
 }
 for(let e of edges){e.cuts.sort((a,b)=>a.t-b.t);for(let j=1;j<e.cuts.length;j++){let f=edges[e.cuts[j-1].other],g=edges[e.cuts[j].other],d=Math.sign(crossParams(e,f,R).D*crossParams(e,g,R).D);
  let fn=r=>{let p=crossParams(e,f,r),q=crossParams(e,g,r);return d*(q.N*p.D-p.N*q.D);};st.order++;if(bernsteinMin(fn,tile)<=1e-10)return fail("cross order");}}
 let anchor=polys.map(p=>({id:p.id,V:p.V.map(v=>pointAt(v,R))})),segments=[];
 const inPoly=(P,p)=>P.every((a,i)=>orient(a,P[(i+1)%P.length],p)>-1e-9);
 for(let e of edges){let cuts=[{t:0,end:0},...e.cuts,{t:1,end:1}],[a,b]=lineAt(e,R);for(let i=1;i<cuts.length;i++){let p=add(a,mul(sub(b,a),(cuts[i-1].t+cuts[i].t)/2));
   let vis=e.g===-1?!anchor.some(x=>x.id!==-1&&inPoly(x.V,p)):inPoly(anchor[0].V,p)&&!anchor.some(x=>x.id!==-1&&x.id!==e.g&&inPoly(x.V,p));
   if(vis){segments.push({edge:e.id,a:cuts[i-1],b:cuts[i],sign:e.g===-1?1:-1});}
 }}
 st.segments=segments.length;
 return {ok:true,st,edges,segments,candidates:candidates.length};
}
function evalTopo(C,R){let pos=C.edges.map(e=>lineAt(e,R)),sum=0,ops=0,roots=new Map();
 function pt(e,ref){if(ref.end!==undefined)return pos[e][ref.end];let a=Math.min(e,ref.other),b=Math.max(e,ref.other),k=a+","+b;if(roots.has(k))return roots.get(k);let [x,y]=pos[a],[z,w]=pos[b],u=sub(y,x),v=sub(w,z),t=cross2(sub(z,x),v)/cross2(u,v),p=add(x,mul(u,t));roots.set(k,p);ops++;return p;}
 for(let s of C.segments){let p=pt(s.edge,s.a),q=pt(s.edge,s.b),a=unit([p[0]-R[0],p[1]-R[1],H]),b=unit([q[0]-R[0],q[1]-R[1],H]),v=cross(a,b),l=norm(v);if(l>1e-14)sum+=s.sign*Math.atan2(l,dot(a,b))*v[2]/l*.5;}
 return {val:sum,ops,segments:C.segments.length};
}


function stats0(){return {hull:0,pairs:0,pairCorners:0,order:0,edges:0,crosses:0,segments:0}}
function sumStats(dst,src,point=false){for(let k of Object.keys(dst))dst[k]+=point&&(k==='hull'||k==='pairCorners')?src[k]/4:point&&k==='order'?0:src[k];}
let out=[];
for(let kind of ['furnished','curved','thin','dense']){
 let R={kind,tiles:0,pointPixels:0,pointRefuse:0,accepted:0,constant:0,precandidateSkip:0,viol:0,max:0,pointBuild:stats0(),tileBuild:stats0(),guardedBuild:stats0(),pointEval:0,tileEval:0,guardedEval:0,acceptedPointBuild:stats0(),acceptedTileBuild:stats0(),acceptedEval:0,acceptedRef:0};
 for(let f=0;f<2;f++){let G=groups(scene(kind,f)),nx=8,ny=5,width=.015;
 for(let ty=0;ty<ny;ty++)for(let tx=0;tx<nx;tx++){let x=-1.35+(tx+.371)/nx*2.7,y=-1.05+(ty+.629)/ny*2.1,B=[x-width/2,x+width/2,y-width/2,y+width/2],P=prepG(G,B),cl=classG(P,L,{face:0,edges:0}),C=cl.type<2?{ok:true,constant:cl.type,st:stats0()}:cacheTopology(G,B),tryGuard=P.length<=4||cl.type<2;
 R.tiles++;if(C.ok){R.accepted++;sumStats(R.acceptedTileBuild,C.st);}if(C.constant!==undefined)R.constant++;sumStats(R.tileBuild,C.st);if(tryGuard)sumStats(R.guardedBuild,C.st);else R.precandidateSkip++;
 for(let j=0;j<4;j++)for(let i=0;i<4;i++){let p=sampleRect(B,(i+.5)/4,(j+.5)/4),Q=G.map(g=>hull(g.v.map(q=>proj(q,p))).map(q=>[...q,H])),ref=polyRef(Q,p),PB=[p[0],p[0],p[1],p[1]],cp=classG(prepG(G,PB),L,{face:0,edges:0}),pc=cp.type<2?{ok:true,constant:cp.type,st:stats0()}:cacheTopology(G,PB);R.pointPixels++;sumStats(R.pointBuild,pc.st,true);let pv=pc.ok?(pc.constant!==undefined?{val:pc.constant*irradiance(rectCorners(L),p),segments:pc.constant?4:0}:evalTopo(pc,p)):{val:ref.vis,ops:0,segments:ref.traps*4};if(!pc.ok)R.pointRefuse++;R.pointEval+=pv.segments;
 if(C.ok){sumStats(R.acceptedPointBuild,pc.st,true);let z=C.constant!==undefined?{val:C.constant*irradiance(rectCorners(L),p),segments:C.constant?4:0}:evalTopo(C,p);R.tileEval+=z.segments;R.acceptedEval+=z.segments;R.acceptedRef+=pv.segments;let err=Math.abs(z.val-ref.vis)/irradiance(rectCorners(L),p);R.max=Math.max(R.max,err);if(err>1e-8)R.viol++;if(tryGuard)R.guardedEval+=z.segments;else{sumStats(R.guardedBuild,pc.st,true);R.guardedEval+=pv.segments;}}
 else{sumStats(R.tileBuild,pc.st,true);R.tileEval+=pv.segments;sumStats(R.guardedBuild,pc.st,true);R.guardedEval+=pv.segments;}
 }
 }
 }out.push(R)
}console.log(JSON.stringify(out));
