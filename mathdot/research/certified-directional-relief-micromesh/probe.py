import numpy as np
from scipy.spatial import Delaunay
from scipy.interpolate import LinearNDInterpolator
import json, time, math
N=64
x=np.arange(N+1)/N
X,Y=np.meshgrid(x,x,indexing='ij')
P=np.stack([X.ravel(),Y.ravel()],1)
rng=np.random.default_rng(41)
def cases():
 for seed in range(3):
  phi=seed*.31
  yield 'roof',seed,.018*np.cos(2*np.pi*(6*X+phi))+.001*np.sin(2*np.pi*Y)
  yield 'fluted',seed,.025*np.exp(-((np.mod(5*X+phi,1)-.5)/.17)**2)+.002*Y
  yield 'woven_add',seed,.012*np.cos(2*np.pi*(5*X+phi))+.008*np.cos(2*np.pi*(3*Y+.13*seed))
  yield 'cross_modulated',seed,.018*np.cos(2*np.pi*(6*X+phi))*(.8+.2*np.cos(2*np.pi*(3*Y+.13*seed)))
  yield 'brick_stagger',seed,.015*np.tanh(7*(np.cos(2*np.pi*(4*Y+phi))+.3))+.012*np.tanh(7*(np.cos(2*np.pi*(5*X+.25*np.sin(2*np.pi*4*Y)+phi))+.4))
  yield 'radial',seed,.025*np.cos(2*np.pi*(8*np.hypot(X-.45-.02*seed,Y-.5)))
  yield 'noise',seed,.01*rng.standard_normal(X.shape)
def profiles(h):
 g=h.mean(axis=1); q=h.mean(axis=0)-h.mean()
 return g,q
def dp(f):
 n=len(f); C=np.zeros((n,n))
 for a in range(n-1):
  for b in range(a+1,n):
   C[a,b]=np.max(np.abs(f[a:b+1]-np.linspace(f[a],f[b],b-a+1)))
 D=np.full((n,n),np.inf); prev=np.full((n,n),-1,int);D[0,0]=0
 for k in range(1,n):
  for b in range(k,n):
   a=np.arange(k-1,b); vs=np.maximum(D[k-1,a],C[a,b]); u=np.argmin(vs);D[k,b]=vs[u];prev[k,b]=a[u]
 ans={}
 for k in range(1,n):
  j=n-1; knots=[j]
  for l in range(k,0,-1):
   j=prev[l,j];knots.append(int(j))
  ans[k]=(np.array(knots[::-1]),D[k,n-1])
 return ans
# Source is fixed two triangles per reference cell (A=(0,0) -> D=(1,1) diagonal).
# Reference gradient on ABD and ADC.
def grad_src(h):
 A=h[:-1,:-1];B=h[1:,:-1];C=h[:-1,1:];D=h[1:,1:]
 return np.stack([np.stack([(B-A)*N,(D-B)*N],-1),np.stack([(D-C)*N,(C-A)*N],-1)],2)
centers=np.stack([np.stack([X[:-1,:-1]+2/3/N,Y[:-1,:-1]+1/3/N],-1),np.stack([X[:-1,:-1]+1/3/N,Y[:-1,:-1]+2/3/N],-1)],2).reshape(-1,2)
highp=np.stack(np.meshgrid(np.arange(2*N+1)/(2*N),np.arange(2*N+1)/(2*N),indexing='ij'),-1).reshape(-1,2)
def ref_eval(h,p):
 xx=np.minimum(np.floor(p[:,0]*N).astype(int),N-1);yy=np.minimum(np.floor(p[:,1]*N).astype(int),N-1)
 u=p[:,0]*N-xx;v=p[:,1]*N-yy
 A=h[xx,yy];B=h[xx+1,yy];C=h[xx,yy+1];D=h[xx+1,yy+1]
 return np.where(u>=v,A+(B-A)*u+(D-B)*v,A+(D-C)*u+(C-A)*v)
def normal(g):
 a=np.column_stack([-g,np.ones(len(g))]);return a/np.linalg.norm(a,axis=1)[:,None]
def shade(n):
 # physically inspired directional diffuse + narrow glint, no renderer claim.
 lights=np.array([[.3,.4,1],[-1,.1,.15],[.1,-1,.2],[.25,.15,1]]);lights/=np.linalg.norm(lights,axis=1)[:,None]
 views=np.array([[0,0,1],[0,0,1],[.1,.1,1],[.4,.2,1]]);views/=np.linalg.norm(views,axis=1)[:,None]
 half=lights+views;half/=np.linalg.norm(half,axis=1)[:,None]
 return np.maximum(n@lights.T,0)*.8 + .2*np.maximum(n@half.T,0)**64
def shadow(h):
 # heightfield horizon along both axes with shallow directional light.
 step=0.10/(2*N); out=[]
 for a in [h,h.T,h[::-1],h[:,::-1].T]:
  horizon=np.maximum.accumulate(a+step*np.arange(a.shape[0])[:,None],axis=0)
  out.append((horizon-(a+step*np.arange(a.shape[0])[:,None]))>1e-9)
 return np.stack(out)
def metrics(h,hr,rg,nref,pr,gr):
 err=np.abs(pr-hr); n=normal(gr)
 angle=np.degrees(np.arctan2(np.linalg.norm(np.cross(n,nref),axis=1),np.sum(n*nref,axis=1)))
 ar=pr.reshape(2*N+1,2*N+1); rr=hr.reshape(ar.shape)
 # grazing silhouette of heightfield along x or y from both ends, upper and lower support.
 sil=max(np.max(np.abs(f(ar,axis=ax)-f(rr,axis=ax))) for f in [np.max,np.min] for ax in [0,1])
 return dict(maxh=float(err.max()),rmsh=float(np.sqrt(np.mean(err**2))),p95normal=float(np.quantile(angle,.95)),maxnormal=float(angle.max()),shadermse=float(np.sqrt(np.mean((shade(n)-shade(nref))**2))),silhouette=float(sil),shadow_mismatch=float(np.mean(shadow(ar)!=shadow(rr))))
def addon(h,budget,hr,rg,nref):
 g,q=profiles(h);dg=dp(g);dq=dp(q)
 best=None
 for nx,(kx,_) in dg.items():
  for ny,(ky,_) in dq.items():
   if nx*ny*2>budget:continue
   gx=np.interp(np.arange(N+1),kx,g[kx]);qy=np.interp(np.arange(N+1),ky,q[ky])
   pred=gx[:,None]+qy[None,:]
   # Exact within supplied piecewise-linear reference: both functions affine on every source triangle.
   e=float(np.max(np.abs(pred-h)))
   if best is None or e<best[0]-1e-14 or abs(e-best[0])<=1e-14 and nx*ny<best[1]*best[2]:best=e,nx,ny,kx,ky,pred
 e,nx,ny,kx,ky,pred=best
 pr=ref_eval(pred,highp);gr=grad_src(pred).reshape(-1,2)
 out=metrics(h,hr,rg,nref,pr,gr);out.update(tris=2*nx*ny,vertices=(nx+1)*(ny+1),knots=[len(kx),len(ky)],exact_height_bound=e, exact_normal_bound=out['maxnormal'],additive_residual=float(np.max(np.abs(h-(g[:,None]+q[None,:])))))
 return out
def triang_metrics(h,tri,p,hr,rg,nref):
 # native regular source values on vertices
 zz=ref_eval(h,p)
 # Delaunay or explicit RTIN; triangulate provided connectivity at evaluation.
 Y=np.empty(len(highp));G=np.empty((len(centers),2));hit=np.zeros(len(highp),bool);hitc=np.zeros(len(centers),bool)
 # Dense integer indices at sample spacing; source centroid 3N lattice. General triangles raster bbox.
 for ids in tri:
  a,b,c=p[ids];z=zz[ids];M=np.stack([b-a,c-a],1);inv=np.linalg.inv(M);sl=inv.T@(z[1:]-z[0])
  lo=np.floor(np.min([a,b,c],axis=0)*2*N+1e-7).astype(int);hi=np.ceil(np.max([a,b,c],axis=0)*2*N-1e-7).astype(int)
  ix,iy=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1),indexing='ij');inds=(ix*(2*N+1)+iy).ravel()
  uv=(highp[inds]-a)@inv.T;good=(uv.min(axis=1)>=-1e-9)&(uv.sum(axis=1)<=1+1e-9);sel=inds[good]
  Y[sel]=z[0]+uv[good]@(z[1:]-z[0]);hit[sel]=True
  lo=np.maximum(0,np.floor(np.min([a,b,c],axis=0)*N).astype(int));hi=np.minimum(N-1,np.floor(np.max([a,b,c],axis=0)*N).astype(int))
  ix,iy=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1),indexing='ij');ic=((ix*N+iy)*2).ravel();inds=np.stack([ic,ic+1],1).ravel()
  uv=(centers[inds]-a)@inv.T;good=(uv.min(axis=1)>=-1e-9)&(uv.sum(axis=1)<=1+1e-9);sel=inds[good]
  G[sel]=sl;hitc[sel]=True
 assert hit.all() and hitc.all()
 out=metrics(h,hr,rg,nref,Y,G);out.update(tris=len(tri),vertices=len(p));return out
def rtin(h,budget,hr,rg,nref):
 # Right-triangle hierarchy; nodes by depth, max child error propagated through shared midpoint map.
 roots=[((0,0),(N,N),(0,N)),((N,N),(0,0),(N,0))]
 levels=[roots]; errors=np.zeros(h.shape)
 while True:
  nxt=[]
  for a,b,c in levels[-1]:
   if (abs(a[0]-b[0])+abs(a[1]-b[1]))<=1:continue
   # stop where midpoint no longer integer
   if ((a[0]+b[0])%2 or (a[1]+b[1])%2):continue
   m=((a[0]+b[0])//2,(a[1]+b[1])//2);nxt.extend([(c,a,m),(b,c,m)])
  if not nxt:break
  levels.append(nxt)
 for lev in levels[::-1]:
  for a,b,c in lev:
   if (a[0]+b[0])%2 or (a[1]+b[1])%2:continue
   m=((a[0]+b[0])//2,(a[1]+b[1])//2)
   if m==a or m==b:continue
   e=abs(h[m]-(h[a]+h[b])*.5)
   for v in [a,b]:
    if (c[0]+v[0])%2==0 and (c[1]+v[1])%2==0:
     ch=((c[0]+v[0])//2,(c[1]+v[1])//2)
     if ch!=c and ch!=v:e=max(e,errors[ch])
   errors[m]=max(errors[m],e)
 def get(th):
  leaves=[];todo=roots[:]
  while todo:
   a,b,c=todo.pop()
   m=((a[0]+b[0])//2,(a[1]+b[1])//2)
   if ((a[0]+b[0])%2==0 and (a[1]+b[1])%2==0 and m!=a and m!=b and errors[m]>th):todo.extend([(c,a,m),(b,c,m)])
   else:leaves.append((a,b,c))
  return leaves
 th=np.unique(errors);lo=0;hi=len(th)-1
 while lo<hi:
  mid=(lo+hi)//2
  if len(get(th[mid]))>budget:lo=mid+1
  else:hi=mid
 leaf=get(th[lo]);pv=sorted(set(v for t in leaf for v in t));idx={v:i for i,v in enumerate(pv)};tri=np.array([[idx[v] for v in t]for t in leaf])
 # No T junctions: any non-boundary edge should occur twice exactly.
 edge={}
 for t in leaf:
  for a,b in zip(t,t[1:]+t[:1]):
   e=tuple(sorted([a,b]));edge[e]=edge.get(e,0)+1
 assert all(n==2 or (n==1 and any(a[k]==b[k] and a[k] in [0,N] for k in [0,1])) for (a,b),n in edge.items())
 return triang_metrics(h,tri,np.array(pv)/N,hr,rg,nref)
def delaunay(h,budget,hr,rg,nref):
 # Greedy terrain TIN: start corners, insert worst reference grid residual, actual adaptive Delaunay triangulation.
 # Batch insertion spaced apart by 2 grid cells avoids a slow one-point loop. Use two variants and select better sampled height.
 def run(batch):
  sel=[0,N,N*(N+1),len(P)-1]; known=np.zeros(len(P),bool);known[sel]=True
  for it in range(1500):
   d=Delaunay(P[sel]);t=d.simplices
   if len(t)>=budget-2: break
   pr=LinearNDInterpolator(d,h.ravel()[sel])(P);err=np.abs(pr-h.ravel());err[known]=-1
   order=np.argsort(-err);added=[]
   count=min(batch,max(1,(budget-len(t))//2))
   for i in order:
    if err[i]<0:break
    if all(np.linalg.norm(P[i]-P[j])>=2/N for j in added):
     added.append(int(i))
     if len(added)>=count:break
   if not added:break
   old=list(sel);sel+=added;known[added]=True
   if len(Delaunay(P[sel]).simplices)>budget:
    while len(Delaunay(P[sel]).simplices)>budget:
     sel.pop()
    break
  d=Delaunay(P[sel]);return triang_metrics(h,d.simplices,P[sel],hr,rg,nref)
 return min([run(1),run(12)],key=lambda a:a['maxh'])
if __name__=='__main__':
 for case,seed,h in cases():
  hr=ref_eval(h,highp);rg=grad_src(h).reshape(-1,2);nref=normal(rg)
  for budget in [128,512]:
   a=addon(h,budget,hr,rg,nref);r=rtin(h,budget,hr,rg,nref);d=delaunay(h,budget,hr,rg,nref)
   print(json.dumps(dict(case=case,seed=seed,budget=budget,add=a,rtin=r,delaunay=d)),flush=True)
