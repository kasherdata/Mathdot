"""Original virtual openwork bronze hanging ornament, exact common component curves for all tessellation tiers."""
import numpy as np
from pathlib import Path
ROOT=Path(__file__).parent
def norm(x):return x/np.maximum(1e-15,np.linalg.norm(x,axis=-1,keepdims=True))
def tube(pathfun,rad,nu,nv,mid):
 t=np.arange(nu)/nu;P=pathfun(t);d=norm(pathfun((t+1e-5)%1)-pathfun((t-1e-5)%1))
 # Closed planar/near-planar curves; frame chosen by cross with an axis avoiding most tangencies.
 ref=np.tile([0,0,1.],(nu,1));bad=abs(d[:,2])>.95;ref[bad]=[0,1,0]
 B=norm(np.cross(d,ref));N=np.cross(B,d)
 a=np.arange(nv)*2*np.pi/nv;normal=np.cos(a)[None,:,None]*B[:,None,:]+np.sin(a)[None,:,None]*N[:,None,:]
 Q=P[:,None,:]+rad*normal;V=np.concatenate((Q,normal),-1).reshape(-1,6)
 idx=np.arange(nu*nv).reshape(nu,nv);j=np.roll(idx,-1,0);k=np.roll(idx,-1,1);jk=np.roll(j,-1,1)
 F=np.stack((np.stack((idx,k,jk),-1),np.stack((idx,jk,j),-1)),-2).reshape(-1,3)
 T=V[F];g=np.cross(T[:,1,:3]-T[:,0,:3],T[:,2,:3]-T[:,0,:3]);rev=np.sum(g*T[:,:,3:].mean(1),-1)<0;T[rev]=T[rev][:,[0,2,1]]
 return T.astype(np.float32),np.full(len(T),mid,np.int32),len(V)
def shape(tier):
 # Dense authored curves: all tiers retain every actual component and the same curve centerline.
 # Low segment counts preserve authored topology and are a strong parameter-aware simplifier.
 nu,nv=((48,6),(96,10),(192,16))[tier];parts=[];ids=[];verts=0
 def add(fun,r,mat,mult=1):
  nonlocal verts
  i=len(parts)*4+mat;T,I,V=tube(fun,r,max(16,int(nu*mult)),nv,i);parts.append(T);ids.append(I);verts+=V
 def ring(z,r,phase=0):return lambda t:np.stack((r*np.cos(2*np.pi*t+phase),r*np.sin(2*np.pi*t+phase),np.full_like(t,z)),-1)
 # Outer meridian bands, interlaced latitudes and interleaved open filigree.
 for k in range(7):
  th=k*np.pi/7
  def mer(t,th=th):
   a=2*np.pi*t;rad=.76+.024*np.cos(6*a);z=.98*np.sin(a);r=rad*np.cos(a);w=th+.15*np.sin(2*a)
   return np.stack((r*np.cos(w),r*np.sin(w),z),-1)
  add(mer,.025,0)
 for z,r in [(-.74,.49),(-.46,.67),(-.18,.76),(.18,.76),(.46,.67),(.74,.49)]:
  add(ring(z,r),.017,1)
 for k in range(10):
  th=k*2*np.pi/10
  def scroll(t,th=th):
   a=2*np.pi*t;z=.52*np.sin(a);r=.65+.07*np.cos(a);w=th+.23*np.sin(2*a+.35)
   return np.stack((r*np.cos(w),r*np.sin(w),z),-1)
  add(scroll,.012,0)
  def scroll_inner(t,th=th):
   a=2*np.pi*t;z=.34*np.sin(a);r=.48+.065*np.cos(2*a);w=th+.29*np.sin(2*a-.5)
   return np.stack((r*np.cos(w),r*np.sin(w),z),-1)
  add(scroll_inner,.014,2)
 # Solid inner concentric ring structure, visible through external gaps.
 for z,r in [(-.28,.31),(0,.39),(.28,.31),(-.88,.20),(.88,.20),(-.95,.145),(.95,.145)]:
  add(ring(z,r),.025 if abs(z)<.8 else .041,2 if abs(z)<.8 else 0,.65)
 for k in range(8):
  th=k*2*np.pi/8
  def petal(t,th=th):
   a=2*np.pi*t;z=.14+.42*np.sin(a);r=.33+.075*np.cos(3*a);w=th+.39*np.cos(a)
   return np.stack((r*np.cos(w),r*np.sin(w),z),-1)
  add(petal,.018,3)
  def crown(t,th=th):
   a=2*np.pi*t;z=.70+.20*np.sin(a);r=.29+.11*np.cos(a);w=th+.30*np.sin(a)
   return np.stack((r*np.cos(w),r*np.sin(w),z),-1)
  add(crown,.019,1,.5)
 tri=np.concatenate(parts);mid=np.concatenate(ids)
 return tri,mid,{'vertices_indexed':verts,'triangles':len(tri),'components':len(parts),'curve_samples':nu,'radial_samples':nv}
