import numpy as np,json,subprocess
from study import *
from adaptive import affine,facebound,projected,build,adaptive_mesh
def cone_bound(P,Q,T0):
 C,A,J=Q;w,V=np.linalg.eigh(A);Ah=(V*np.sqrt(w))@V.T;Y=(P-C)@Ah;g=np.linalg.norm(Y,axis=1)
 y=T0@Y;gg=np.linalg.norm(y,axis=-1);z=y/gg[...,None];W=T0@g;rat=gg/W
 n=unit(z.mean(1));m=np.min(np.sum(z*n[:,None,:],axis=-1),axis=1)
 D=np.max(np.linalg.norm(z[:,:,None]-z[:,None,:],axis=-1),axis=(1,2));rmin=np.min(rat,axis=1);rmax=np.max(rat,axis=1);wmax=np.max(W,axis=1)
 E=wmax*(D*D/(3*(1+m))+(rmax-rmin)*D/(3*rmin*m))/np.sqrt(w[0])
 assert np.all(m>0)
 return E
def projected_bound(P,Q,T0,cameras,E=None):
 if E is None:E=cone_bound(P,Q,T0)
 Y=radial(P,T0.reshape(-1,3),Q)[0].reshape(-1,3,3)
 z=[]
 for eye,B,T in cameras:
  X=(Y@T.T-eye)@B;R=E*np.linalg.norm(T,2);d=X[:,:,2].min(1)-R;rho=np.max(np.linalg.norm(X[:,:,:2],axis=-1),axis=1)+R
  z.append(np.where(d>.08,300*(1/d+rho/d**2)*R,np.inf))
 return np.max(z,axis=0)
def choose(F,table,budget):
 # Each face n among dyadic factors; finite threshold search across per-level exact bound maxima.
 vals=np.sort(np.unique(table.ravel()));lo=0;hi=len(vals)-1
 def get(th):
  n=np.array([2**int(np.flatnonzero(row<=th)[0])if (row<=th).any() else 16 for row in table]);T=build(F,n);return n,T,sum(map(len,T))
 while lo<hi:
  j=(lo+hi)//2;n,T,count=get(vals[j])
  if count>budget:lo=j+1
  else:hi=j
 n,T,cnt=get(vals[hi]);return n,T,float(vals[hi])
def run():
 for k in ['sphere','ellipsoid']:
  P,F,N,G,pa=make(k);H=incidence(P,F,N);Q,st=fit(P[F].reshape(-1,3),N.reshape(-1,3));b=[facebound(P[f],Q)for f in F]
  cameras=[(*camera(t,i),affine(t))for i in range(3)for t in np.linspace(0,1,5)]
  table=[]
  for f in F:
   row=[]
   for lv in range(5):
    B,T=bary(2**lv);row.append(float(projected_bound(P[f],Q,B[T],cameras).max()))
   table.append(row)
  table=np.array(table)
  for budget in [2880,5120]:
   n,T,tau=choose(F,table,budget);M=adaptive_mesh(P,F,Q,T);assert len(M[2])<=budget
   # shared-edge exact barycentric sample set
   edge={}
   for i,(f,T0)in enumerate(zip(F,T)):
    for a,c in [(0,1),(0,2),(1,2)]:
     z=3-a-c;pt=T0.reshape(-1,3);pt=pt[pt[:,z]==0];par=pt[:,c]if f[a]<f[c]else pt[:,a];edge.setdefault(tuple(sorted([f[a],f[c]])),[]).append(np.unique(np.round(par,12)))
   assert all(len(x)==2 and np.array_equal(x[0],x[1])for x in edge.values())
   rng=np.random.default_rng(781);queries=viol=0;worst=0;worstbound=0;ratios=[];worldworst=0
   for i,(f,T0,bb)in enumerate(zip(F,T,b)):
    E=cone_bound(P[f],Q,T0);upper=projected_bound(P[f],Q,T0,cameras,E);worstbound=max(worstbound,float(upper.max()))
    diam=np.max(np.linalg.norm((T0@P[f])[:,:,None]-(T0@P[f])[:,None,:],axis=-1),axis=(1,2));ratio=E/(bb['K']*diam**2/6);ratios.extend(ratio)
    V=radial(P[f],T0.reshape(-1,3),Q)[0].reshape(-1,3,3)
    for _ in range(8):
     w=rng.dirichlet(np.ones(3),len(T0));q=np.einsum('ni,nij->nj',w,T0);p=radial(P[f],q,Q)[0];r=np.einsum('ni,nij->nj',w,V);e=np.linalg.norm(p-r,axis=1);worldworst=max(worldworst,float(e.max()));assert np.all(e<=E+1e-12)
     for ci,t in [(0,.25),(1,.5),(2,.75)]:
      eye,B=camera(t,ci);Z=affine(t)
      def pr(u):u=(u@Z.T-eye)@B;return 300*u[:,:2]/u[:,2:]
      e=np.linalg.norm(pr(p)-pr(r),axis=1);worst=max(worst,float(e.max()));viol+=int((e>upper+1e-8).sum());queries+=len(e)
   assert viol==0
   X=M[0][M[2]];G0=np.cross(X[:,1]-X[:,0],X[:,2]-X[:,0]);N0=unit(np.mean(M[1][M[2]],axis=1));assert np.all(np.sum(G0*N0,axis=1)>0)
   print(json.dumps(dict(k=k,budget=budget,nlevels={str(x):int((n==x).sum())for x in np.unique(n)},tris=len(M[2]),shared_edges=len(edge),threshold=tau,screen_bound=worstbound,screen_observed=worst,world_observed=worldworst,queries=queries,viol=viol,ratio_to_hessian_median=float(np.median(ratios)),ratio_to_hessian_max=float(np.max(ratios)))),flush=True)
   R=mesh(k,P,F,N,G,pa,H,Q,True,24,'ref');fac=int(np.sqrt(budget/len(F)));U=mesh(k,P,F,N,G,pa,H,Q,True,fac,'candidate');PN=mesh(k,P,F,N,G,pa,H,Q,True,fac,'pn');nativeM=native(R,budget,k+'.cone'+str(budget))
   for i in range(3):
    for j,t in enumerate(np.linspace(0,1,5)):
     eye,B=camera(t,i)
     with open(f'{k}.{budget}.{i}.{j}.cone.txt','w')as f:
      f.write(' '.join(map(str,eye))+'\n'+' '.join(map(str,B.ravel()))+'\n')
      for lab,V in [('ref',R),('adaptive_cone',M),('uniform_quadric',U),('uniform_pn',PN),('native_dense',nativeM)]:
       pp,nn,ff=transform(V,t);f.write(f'{lab} {len(pp)} {len(ff)}\n');np.savetxt(f,np.c_[pp,nn],fmt='%.10g');np.savetxt(f,ff[:,[0,2,1]],fmt='%d')
if __name__=='__main__':run()
