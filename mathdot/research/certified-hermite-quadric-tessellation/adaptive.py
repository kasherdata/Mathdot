import numpy as np,json,subprocess
from study import *
def affine(t):
 ang=.24*np.sin(2*PI*t);A=np.array([[1,.15*t,0],[0,.95+.14*t,.07*t],[.05*t,0,1.12-.12*t]]);R=np.array([[np.cos(ang),-np.sin(ang),0],[np.sin(ang),np.cos(ang),0],[0,0,1]]);return R@A
def facebound(P,fit):
 C,A,J=fit;y=P-C;g=np.sqrt(np.einsum('ni,ij,nj->n',y,A,y));w,V=np.linalg.eigh(A);Ahalf=(V*np.sqrt(w))@V.T;Y=y@Ahalf;plane=unit(Y.mean(0));m=float(np.min(Y@plane));M=float(np.max(np.linalg.norm(y,axis=1)));alpha=np.sqrt(w[-1]);d=np.max(np.linalg.norm(P[:,None]-P[None,:],axis=-1));G=np.max(g)
 if m<=0:return None
 # Tangent gradient of interpolated vertex gauge; exact represented continuous model.
 D=np.stack([P[1]-P[0],P[2]-P[0]],0);dw=np.array([g[1]-g[0],g[2]-g[0]]);l=np.linalg.norm(np.linalg.pinv(D)@dw)
 K=G*(2*alpha/m**2+3*M*alpha**2/m**3)+2*l*(1/m+M*alpha/m**2)
 disp=M*(G/m-1);return dict(K=float(K),diam=float(d),m=m,disp=float(disp),gauge_max=float(G),grad=float(l))
def projected(P,b,eye,B,T):
 Q=(P@T.T-eye)@B;radius=np.linalg.norm(T,2)*b['disp'];z=float(Q[:,2].min()-radius);rho=float(np.max(np.linalg.norm(Q[:,:2],axis=1))+radius)
 if z<=.08:return np.inf
 lip=300*(1/z+rho/z**2)*np.linalg.norm(T,2)
 return b['K']*b['diam']**2/6*lip
def edge_levels(F,n):
 E={}
 for f,m in zip(F,n):
  for a,b in [(0,1),(0,2),(1,2)]:k=tuple(sorted([f[a],f[b]]));E[k]=max(m,E.get(k,0))
 return E
def triangulate(f,n,E):
 B,T=bary(int(n));out=[]
 for q in T:
  A=B[q];poly=[];extra=0
  for i in range(3):
   a=A[i];b=A[(i+1)%3];poly.append(a)
   z=np.flatnonzero((a==0)&(b==0))
   if len(z):
    ids=[x for x in range(3)if x!=z[0]];e=tuple(sorted([f[ids[0]],f[ids[1]]]))
    ratio=int(E[e]//n)
    for j in range(1,ratio):poly.append(a+(b-a)*(j/ratio));extra+=1
  if extra==0:out.append(A)
  elif extra and len(poly)==3+extra:
   # Fan from one non-subdivided opposite vertex if only one original edge split.
   split=[]
   for j in range(3):
    a=A[j];b=A[(j+1)%3];z=np.flatnonzero((a==0)&(b==0))
    if len(z):
     ids=[x for x in range(3)if x!=z[0]]
     if E[tuple(sorted([f[ids[0]],f[ids[1]]]))]>n:split.append(j)
   if len(split)==1:
    j=split[0];a=A[j];b=A[(j+1)%3];c=A[(j+2)%3];r=extra+1
    for h in range(r):out.append(np.array([a+(b-a)*(h/r),a+(b-a)*((h+1)/r),c]))
   else:
    c=np.mean(A,axis=0)
    for j,a in enumerate(poly):out.append(np.array([a,poly[(j+1)%len(poly)],c]))
 return np.array(out)
def build(F,n):
 E=edge_levels(F,n);return [triangulate(f,m,E)for f,m in zip(F,n)]
def choose(F,err,budget):
 lo=0.;hi=float(err.max()*2)
 for _ in range(32):
  mid=(lo+hi)/2;n=2**np.clip(np.ceil(.5*np.log2(np.maximum(err/mid,1))).astype(int),0,4)
  T=build(F,n);cnt=sum(len(t)for t in T)
  if cnt>budget:lo=mid
  else:hi=mid
 n=2**np.clip(np.ceil(.5*np.log2(np.maximum(err/hi,1))).astype(int),0,4);T=build(F,n)
 return n,T,hi
def adaptive_mesh(P,F,Q,T):
 pp=[];nn=[];ff=[];off=0
 for f,B in zip(F,T):
  Qp,Qn=radial(P[f],B.reshape(-1,3),Q);pp.append(Qp);nn.append(Qn);ff.append(np.arange(len(Qp)).reshape(-1,3)+off);off+=len(Qp)
 return np.concatenate(pp),np.concatenate(nn),np.concatenate(ff)
def edge_audit(k,P,F,N,G,params,hard,Q,allow):
 E={};B=np.linspace(0,1,33)
 for i,f in enumerate(F):
  H=np.zeros((3,3),bool)
  for a,b in [(0,1),(0,2),(1,2)]:H[a,b]=hard[tuple(sorted([f[a],f[b]]))]
  for a,b in [(0,1),(0,2),(1,2)]:
   x,y=f[a],f[b];k0=tuple(sorted([x,y]));L=np.zeros((len(B),3));L[:,a]=1-B if x<y else B;L[:,b]=B if x<y else 1-B
   for m in ['pn','phong1','nagata','candidate']:
    pp,nn=evalpatch(k,P[f],unit(N[i]),H,L,Q,G[i],allow,m);E.setdefault((k0,m),[]).append(pp)
 for m in ['pn','phong1','nagata','candidate']:
  z=[np.max(np.linalg.norm(v[0]-v[1],axis=1))for (k0,a),v in E.items()if a==m and len(v)==2]
  print(json.dumps(dict(kind='edge',k=k,method=m,edges=len(z),max=float(max(z)if z else 0))),flush=True)
def run():
 for k in ['sphere','ellipsoid','lobed','hidden','torus','cylinder']:
  P,F,N,G,pa=make(k);H=incidence(P,F,N);Q,st=fit(P[F[G==0]].reshape(-1,3),N[G==0].reshape(-1,3),2 if k=='cylinder'else 3);allow=k in ['sphere','ellipsoid','cylinder']and Q is not None
  edge_audit(k,P,F,N,G,pa,H,Q,allow)
  for m in ['linear','pn','phong1','nagata','candidate']:
   M=mesh(k,P,F,N,G,pa,H,Q,allow,8,m);X=M[0][M[2]];A=np.cross(X[:,1]-X[:,0],X[:,2]-X[:,0]);n=unit(np.mean(M[1][M[2]],axis=1));dot=np.sum(A*n,axis=1)
   print(json.dumps(dict(kind='orientation',k=k,method=m,tri=len(dot),nonpositive=int((dot<=0).sum()),min_dot=float(dot.min()))),flush=True)
  if k not in ['sphere','ellipsoid']:continue
  # Check author coarse convex cage topology and strict common hemisphere; fitted quadric is not inferred unseen detail.
  hull=ConvexHull(P);F0={tuple(sorted(f))for f in F};F1={tuple(sorted(f))for f in hull.simplices};C=Q[0];margin=-np.max(hull.equations[:,:3]@C+hull.equations[:,3]);assert F0==F1 and margin>0
  b=[facebound(P[f],Q)for f in F];print(json.dumps(dict(kind='convex',k=k,faces=len(F),min_center_margin=float(margin),min_gauge=float(min(x['m']for x in b)))))
  camera_bounds=[]
  for i in range(3):
   for t in np.linspace(0,1,5):
    eye,B=camera(t,i);T=affine(t);camera_bounds.append([projected(P[f],z,eye,B,T)for f,z in zip(F,b)])
  bounds=np.max(camera_bounds,axis=0)
  for budget in [1280,5120]:
   n,tr,tau=choose(F,bounds,budget);M=adaptive_mesh(P,F,Q,tr);actual=len(M[2]);assert actual<=budget
   # Check exact parameter-edge samples match incidence for all adjacent original face seams.
   edge={}
   for i,(f,T0)in enumerate(zip(F,tr)):
    for a,c in [(0,1),(0,2),(1,2)]:
     z=3-a-c;pts=T0.reshape(-1,3);pt=pts[pts[:,z]==0];par=pt[:,c]if f[a]<f[c]else pt[:,a];edge.setdefault(tuple(sorted([f[a],f[c]])),[]).append(np.unique(np.round(par,12)))
   assert all(len(x)==2 and np.array_equal(x[0],x[1])for x in edge.values())
   # continuous bound for actual green subtriangles (diam never bigger than parent regular triangle)
   maxbound=0;obsmax=0;viol=0;queries=0;local=[]
   rng=np.random.default_rng(742)
   for i,(f,T0,bb) in enumerate(zip(F,tr,b)):
    diam=np.max(np.linalg.norm((T0@P[f])[:,:,None]- (T0@P[f])[:,None,:],axis=-1),axis=(1,2))
    raw=bb['K']*diam**2/6;ratio=diam**2/bb['diam']**2;upper=bounds[i]*ratio;maxbound=max(maxbound,float(upper.max()));local.append(upper)
    for ci,t in [(0,.25),(1,.5),(2,.75)]:
     eye,B=camera(t,ci);T=affine(t);V=radial(P[f],T0.reshape(-1,3),Q)[0].reshape(-1,3,3)
     for _ in range(4):
      w=rng.dirichlet(np.ones(3),len(T0));q=np.einsum('ni,nij->nj',w,T0);p=radial(P[f],q,Q)[0];r=np.einsum('ni,nij->nj',w,V)
      def pr(u):u=(u@T.T-eye)@B;return 300*u[:,:2]/u[:,2:]
      e=np.linalg.norm(pr(p)-pr(r),axis=1);obsmax=max(obsmax,float(e.max()));viol+=int((e>upper+1e-8).sum());queries+=len(e)
   assert viol==0
   print(json.dumps(dict(kind='adaptive',k=k,budget=budget,tri=actual,levels={str(x):int((n==x).sum())for x in np.unique(n)},shared_edges=len(edge),threshold=float(tau),screen_bound=maxbound,screen_observed=obsmax,queries=queries,viol=viol)),flush=True)
   # same or slightly higher submitted conventional uniform benchmark, plus exact dense reference.
   R=mesh(k,P,F,N,G,pa,H,Q,allow,24,'ref');m=int(np.sqrt(budget/len(F)));U=mesh(k,P,F,N,G,pa,H,Q,allow,m,'candidate');PN=mesh(k,P,F,N,G,pa,H,Q,allow,m,'pn')
   # same stored geometry, same ordinary fixed triangle cap; adaptive fixed across camera path prevents LOD popping.
   for i in range(3):
    for j,t in enumerate(np.linspace(0,1,5)):
     eye,B=camera(t,i)
     with open(f'{k}.{budget}.{i}.{j}.adaptive.txt','w')as f0:
      f0.write(' '.join(map(str,eye))+'\n'+' '.join(map(str,B.ravel()))+'\n')
      for label,Z in [('ref',R),('adaptive',M),('uniform_quadric',U),('uniform_pn',PN)]:
       p,n,ff=transform(Z,t);f0.write(f'{label} {len(p)} {len(ff)}\n');np.savetxt(f0,np.c_[p,n],fmt='%.10g');np.savetxt(f0,ff[:,[0,2,1]],fmt='%d')
if __name__=='__main__':run()
