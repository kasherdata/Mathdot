import numpy as np,json
from fractions import Fraction as QF
from study import *
from metadata import packfit
from adaptive import affine
def exactcage(P,F,Q):
 C,A,J=Q;Aq=[[QF(float(x))for x in row]for row in A];Pq=[[QF(float(x))for x in row]for row in P];cq=[QF(float(x))for x in C]
 def dot(a,b):return sum(x*y for x,y in zip(a,b))
 def sub(a,b):return [x-y for x,y in zip(a,b)]
 def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
 a=Aq;d1=a[0][0];d2=a[0][0]*a[1][1]-a[0][1]*a[1][0];d3=dot(a[0],cross(a[1],a[2]));assert d1>0 and d2>0 and d3>0
 assert all(a[i][j]==a[j][i] for i in range(3)for j in range(3))
 edge={};queries=0
 for f in F:
  x,y,z=[Pq[i]for i in f];n=cross(sub(y,x),sub(z,x));assert dot(n,sub(cq,x))<0
  for p in Pq:assert dot(n,sub(p,x))<=0;queries+=1
  for i,j in zip(f,np.roll(f,-1)):edge.setdefault(tuple(sorted((i,j))),[]).append((i,j))
 assert all(len(v)==2 and v[0]==v[1][::-1]for v in edge.values())
 # Exact Gershgorin lower bound, conservative but positive for these fitted metadata.
 lo=min(a[i][i]-sum(abs(a[i][j])for j in range(3)if j!=i)for i in range(3));assert lo>0
 lam=np.nextafter(float(lo),-np.inf);assert QF(float(lam))<=lo
 return lam,queries
def dn(x):return np.nextafter(x,-np.inf)
def up(x):return np.nextafter(x,np.inf)
def point(x):x=np.asarray(x,float);return x,x
def add(a,b):return dn(a[0]+b[0]),up(a[1]+b[1])
def sub(a,b):return dn(a[0]-b[1]),up(a[1]-b[0])
def mul(a,b):
 v=np.array([a[0]*b[0],a[0]*b[1],a[1]*b[0],a[1]*b[1]]);return dn(np.min(v,axis=0)),up(np.max(v,axis=0))
def div(a,b):
 assert np.all(b[0]>0);return mul(a,(dn(1/b[1]),up(1/b[0])))
def sq(a):
 l,u=a;return np.where((l<=0)&(u>=0),0,dn(np.minimum(l*l,u*u))),up(np.maximum(l*l,u*u))
def sqrt(a):return dn(np.sqrt(np.maximum(a[0],0))),up(np.sqrt(np.maximum(a[1],0)))
def slic(a,i):return a[0][...,i],a[1][...,i]
def sumlast(a):
 z=point(np.zeros(a[0].shape[:-1]))
 for i in range(a[0].shape[-1]):z=add(z,slic(a,i))
 return z
def normsq(a):return sumlast(sq(a))
def mat(a,M):
 cols=[sumlast(mul(a,point(M[:,j])))for j in range(M.shape[1])]
 return np.stack([z[0]for z in cols],-1),np.stack([z[1]for z in cols],-1)
def metric(a,A):return sumlast(mul(a,mat(a,A)))
def barycomb(B,Y):
 a=(B[0][...,None],B[1][...,None]);b=(Y[0][None,None],Y[1][None,None]);c=mul(a,b)
 z=point(np.zeros(c[0].shape[:-2]+(c[0].shape[-1],)))
 for i in range(3):z=add(z,(c[0][...,i,:],c[1][...,i,:]))
 return z
def certificate(P,Q,B,lam,cameras):
 C,A,J=Q;Y=sub(point(P),point(C));g0=sqrt(metric(Y,A));pad=2**-44;Bi=(np.maximum(0,dn(B-pad)),np.minimum(1,up(B+pad)))
 q=barycomb(Bi,Y);g=sqrt(metric(q,A));W=sumlast(mul(Bi,g0));assert np.min(g[0])>0 and np.min(W[0])>0
 z=div(q,(g[0][...,None],g[1][...,None]));rat=div(g,W);rlo=np.min(rat[0],1);rhi=np.max(rat[1],1);wm=np.max(W[1],1)
 d2=np.zeros(len(B))
 for i,j in [(0,1),(0,2),(1,2)]:d2=np.maximum(d2,metric(sub((z[0][:,i],z[1][:,i]),(z[0][:,j],z[1][:,j])),A)[1])
 m=dn(1-up(d2*.5));assert np.min(m)>0
 D=up(np.sqrt(np.maximum(d2,0)))
 sag=up(d2/dn(3*dn(1+m)));spread=up(up(up(rhi-rlo)*D)/dn(dn(3*rlo)*m));E=up(up(wm*up(sag+spread))/dn(np.sqrt(lam)))
 V=add(point(C),mul(z,(W[0][...,None],W[1][...,None])));bound=[]
 for eye,Bc,T in cameras:
  # Exact represented transform/camera coefficient enclosure; use Frobenius norm of combined transform as safe Lipschitz operator bound.
  X=mat(sub(mat(V,T.T),point(eye)),Bc)
  M=mat(point(T.T),Bc);scale=up(np.sqrt(np.sum(up(np.maximum(abs(M[0]),abs(M[1]))**2))*(1+2**-45)))
  r=up(E*scale);depth=dn(np.min(X[0][...,2],axis=1)-r);rho=up(np.max(up(np.sqrt(np.sum(up(np.maximum(abs(X[0][...,:2]),abs(X[1][...,:2]))**2),axis=-1)*(1+2**-45))),axis=1)+r)
  u=np.full_like(depth,np.inf);ok=depth>.08
  u[ok]=up(up(300*up(up(1/depth[ok])+up(rho[ok]/dn(depth[ok]*depth[ok]))))*r[ok]);bound.append(u)
 return E,np.max(bound,axis=0)
def run():
 for k in ['sphere','ellipsoid']:
  P,F,N,G,pa=make(k);Q,_=fit(P[F].reshape(-1,3),N.reshape(-1,3));Q=packfit(Q,3);lam,nq=exactcage(P,F,Q);print(json.dumps(dict(kind='exact_cage',k=k,faces=len(F),vertex_plane_checks=nq,lambda_lower=lam,exact_spd=True,closed_oriented=True)))
  cameras=[(*camera(t,i),affine(t))for i in range(3)for t in np.linspace(0,1,5)]
  for n in [6,8]:
   B0,T=bary(n);B=B0[T];maxe=maxp=0;qs=viol=0;rng=np.random.default_rng(421)
   for f in F:
    e,z=certificate(P[f],Q,B,lam,cameras);maxe=max(maxe,float(e.max()));maxp=max(maxp,float(z.max()));V=radial(P[f],B.reshape(-1,3),Q)[0].reshape(-1,3,3)
    for _ in range(6):
     w=rng.dirichlet(np.ones(3),len(B));q=np.einsum('ni,nij->nj',w,B);p=radial(P[f],q,Q)[0];r=np.einsum('ni,nij->nj',w,V);assert np.all(np.linalg.norm(p-r,axis=1)<=e+1e-12)
     eye,Bc=camera(.5,1);Y=affine(.5)
     def pr(x):x=(x@Y.T-eye)@Bc;return 300*x[:,:2]/x[:,2:]
     err=np.linalg.norm(pr(p)-pr(r),axis=1);viol+=int((err>z+1e-8).sum());qs+=len(err)
   assert not viol
   print(json.dumps(dict(kind='interval_cone',k=k,n=n,tri=len(F)*n*n,max_world_bound=maxe,max_screen_bound=maxp,queries=qs,viol=viol)),flush=True)
  # Near camera guarded fallback rather than finite perspective bound.
  B0,T=bary(1);B=B0[T];eye=np.array([.1,0,0]);Bc=np.array([[0,0,-1],[1,0,0],[0,1,0]],float);hits=0
  for f in F:
   _,z=certificate(P[f],Q,B,lam,[(eye,Bc,np.eye(3))]);hits+=int(np.isinf(z).sum())
  print(json.dumps(dict(kind='near_plane_control',k=k,faces=len(F),refused=hits)))
if __name__=='__main__':run()
