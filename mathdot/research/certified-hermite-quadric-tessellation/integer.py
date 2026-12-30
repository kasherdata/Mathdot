import numpy as np,json
from fractions import Fraction as QF
from study import *
from adaptive import affine,adaptive_mesh
from cone import cone_bound,projected_bound
def edgemap(F,n):
 E={}
 for f,m in zip(F,n):
  for a,b in [(0,1),(0,2),(1,2)]:
   k=tuple(sorted([f[a],f[b]]));E.setdefault(k,set()).update(QF(i,int(m))for i in range(m+1))
 return {k:sorted(v)for k,v in E.items()}
def triangulate(f,n,E):
 B,T=bary(int(n));out=[]
 for q in T:
  A=B[q];poly=[];parts=[]
  for i in range(3):
   a=A[i];b=A[(i+1)%3];poly.append(a);insert=[]
   z=np.flatnonzero((a==0)&(b==0))
   if len(z):
    ids=[x for x in range(3)if x!=z[0]];i0,i1=ids if f[ids[0]]<f[ids[1]]else ids[::-1];e=tuple(sorted([f[i0],f[i1]]))
    t0=QF(int(round(a[i1]*n)),int(n));t1=QF(int(round(b[i1]*n)),int(n));ff=[r for r in E[e]if min(t0,t1)<r<max(t0,t1)]
    if t1<t0:ff=ff[::-1]
    for r in ff:
     p=np.zeros(3);p[i1]=float(r);p[i0]=float(1-r);insert.append(p);poly.append(p)
   parts.append(insert)
  extra=[j for j,v in enumerate(parts)if len(v)]
  if not extra:out.append(A)
  elif len(extra)==1:
   j=extra[0];points=[A[j]]+parts[j]+[A[(j+1)%3]];c=A[(j+2)%3]
   for h in range(len(points)-1):out.append(np.array([points[h],points[h+1],c]))
  else:
   c=A.mean(0)
   for j,p in enumerate(poly):out.append(np.array([p,poly[(j+1)%len(poly)],c]))
 return np.array(out)
def build(F,n):
 E=edgemap(F,n);return [triangulate(f,m,E)for f,m in zip(F,n)]
def choose(F,table,budget):
 vals=np.sort(np.unique(table.ravel()));lo=0;hi=len(vals)-1
 def get(th):
  n=np.array([int(np.flatnonzero(row<=th)[0])+1 if (row<=th).any() else len(row) for row in table]);T=build(F,n);return n,T,sum(map(len,T))
 while lo<hi:
  j=(lo+hi)//2;n,T,count=get(vals[j])
  if count>budget:lo=j+1
  else:hi=j
 # Actual count can be nonmonotone due extra edges; verify and move to looser threshold if needed.
 for j in range(hi,len(vals)):
  n,T,count=get(vals[j])
  if count<=budget:return n,T,float(vals[j])
 raise RuntimeError
def run():
 for k in ['sphere','ellipsoid']:
  P,F,N,G,pa=make(k);H=incidence(P,F,N);Q,_=fit(P[F].reshape(-1,3),N.reshape(-1,3))
  cameras=[(*camera(t,i),affine(t))for i in range(3)for t in np.linspace(0,1,5)]
  table=[]
  for f in F:
   row=[]
   for n in range(1,13):
    B,T=bary(n);row.append(float(projected_bound(P[f],Q,B[T],cameras).max()))
   table.append(row)
  table=np.array(table);budget=2880;n,T,tau=choose(F,table,budget);M=adaptive_mesh(P,F,Q,T);assert len(M[2])<=budget
  edge={}
  for i,(f,T0)in enumerate(zip(F,T)):
   for a,c in [(0,1),(0,2),(1,2)]:
    z=3-a-c;pt=T0.reshape(-1,3);pt=pt[pt[:,z]==0];par=pt[:,c]if f[a]<f[c]else pt[:,a];edge.setdefault(tuple(sorted([f[a],f[c]])),[]).append(np.unique(np.round(par,12)))
  assert all(len(x)==2 and np.array_equal(x[0],x[1])for x in edge.values())
  X=M[0][M[2]];D=np.cross(X[:,1]-X[:,0],X[:,2]-X[:,0]);assert np.all(np.sum(D*unit(M[1][M[2]].mean(1)),axis=1)>0)
  upper=[];rng=np.random.default_rng(889);obs=0;queries=0;viol=0
  for f,T0 in zip(F,T):
   E=cone_bound(P[f],Q,T0);Z=projected_bound(P[f],Q,T0,cameras,E);upper.extend(Z);V=radial(P[f],T0.reshape(-1,3),Q)[0].reshape(-1,3,3)
   for _ in range(6):
    w=rng.dirichlet(np.ones(3),len(T0));p=radial(P[f],np.einsum('ni,nij->nj',w,T0),Q)[0];q=np.einsum('ni,nij->nj',w,V)
    assert np.all(np.linalg.norm(p-q,axis=1)<=E+1e-12)
    for i,t in [(0,.25),(1,.5),(2,.75)]:
     eye,B=camera(t,i);Y=affine(t)
     def pr(x):x=(x@Y.T-eye)@B;return 300*x[:,:2]/x[:,2:]
     e=np.linalg.norm(pr(p)-pr(q),axis=1);obs=max(obs,float(e.max()));viol+=int((e>Z+1e-8).sum());queries+=len(e)
  assert not viol
  B0,F0=bary(6);uniform=np.concatenate([projected_bound(P[f],Q,B0[F0],cameras)for f in F])
  print(json.dumps(dict(k=k,budget=budget,tri=len(M[2]),levels={str(x):int((n==x).sum())for x in np.unique(n)},screen_bound_max=float(max(upper)),screen_bound95=float(np.percentile(upper,95)),uniform_bound_max=float(uniform.max()),uniform_bound95=float(np.percentile(uniform,95)),observed=obs,queries=queries,viol=int(viol),shared_edges=len(edge))),flush=True)
  R=mesh(k,P,F,N,G,pa,H,Q,True,24,'ref');U=mesh(k,P,F,N,G,pa,H,Q,True,6,'candidate')
  for ci in range(3):
   for fr,t in enumerate(np.linspace(0,1,5)):
    eye,B=camera(t,ci)
    with open(f'{k}.{ci}.{fr}.integer.txt','w')as f:
     f.write(' '.join(map(str,eye))+'\n'+' '.join(map(str,B.ravel()))+'\n')
     for label,V in [('ref',R),('integer_adaptive',M),('uniform_quadric',U)]:
      pp,nn,ff=transform(V,t);f.write(f'{label} {len(pp)} {len(ff)}\n');np.savetxt(f,np.c_[pp,nn],fmt='%.10g');np.savetxt(f,ff[:,[0,2,1]],fmt='%d')
if __name__=='__main__':run()
