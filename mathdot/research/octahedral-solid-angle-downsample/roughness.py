import numpy as np
from test import *
from area import grid
def encode(d,b):
 x,y,z=np.moveaxis(d,-1,0);l=abs(x)+abs(y)+abs(z);x,y,z=x/l,y/l,z/l
 a=(1-abs(y))*np.where(x>=0,1,-1);c=(1-abs(x))*np.where(y>=0,1,-1)
 x=np.where(z>=0,x,a);y=np.where(z>=0,y,c)
 return .5+x*b/2,.5+y*b/2
def Hammersley(N):
 # exact radical-inverse integer representation
 i=np.arange(N,dtype=np.uint32);x=i.copy()
 x=(x<<16)|(x>>16);x=((x&0x55555555)<<1)|((x&0xAAAAAAAA)>>1);x=((x&0x33333333)<<2)|((x&0xCCCCCCCC)>>2);x=((x&0x0F0F0F0F)<<4)|((x&0xF0F0F0F0)>>4);x=((x&0x00FF00FF)<<8)|((x&0xFF00FF00)>>8)
 return i/N,x.astype(float)*2**-32
def samples(N,r):
 u,v=Hammersley(N);a=r**4;h=np.sqrt((1-v)/(1+(a-1)*v));s=np.sqrt(1-h*h)
 L=np.stack([2*h*s*np.cos(2*np.pi*u),2*h*s*np.sin(2*np.pi*u),2*h*h-1],axis=1);good=L[:,2]>0
 hn=h[good];D=a/(np.pi*(hn*hn*(a-1)+1)**2);pdf=D/4+.0001
 return L[good],.5*np.log2((1/(N*pdf+.0001))/(4*np.pi/40**2))
def mip_lookup(ms,u,v,lod):
 out=np.zeros((len(u),8));l=np.clip(lod,0,len(ms)-1);lo=np.floor(l).astype(int);hi=np.minimum(lo+1,len(ms)-1);t=l-lo
 for i,m in enumerate(ms):
  a=(lo==i)*(1-t)+(hi==i)*t
  use=a>0
  if use.any():out[use]+=sample(m,u[use],v[use])*a[use,None]
 return out
def eval_at(normals,rough,N,phase,ms=None):
 L,lod=samples(N,rough);z=L[:,2];out=[]
 for n in normals:
  up=np.array([0,1,0] if abs(n[1])<.99999 else [0,0,1]);t=np.cross(up,n);t/=np.linalg.norm(t);s=np.cross(n,t)
  d=L@np.stack([t,s,n]);u,v=encode(d,.8)
  c=colors(d[:,0],d[:,1],d[:,2],phase) if ms is None else mip_lookup(ms,u,v,lod)
  out.append((c*z[:,None]).sum(axis=0)/sum(z))
 return np.array(out)
rng=np.random.default_rng(72112);normals=rng.normal(size=(64,3));normals/=np.linalg.norm(normals,axis=1)[:,None]
A={n:grid(n,.8) for n in [80,40,20,10,5]};levels=[40,20,10,5]
for phase in [.127,1.183]:
 u,v=points(80);x,y,z,_=direction(u,v,.8);base=colors(x,y,z,phase)
 maps=[[base] for _ in range(5)]
 for n in levels:
  for k,m in enumerate(maps):m.append(variants(m[-1],n,.8,A[n*2])[k])
 for rough in [.15,.35,.6,.85]:
  ref=eval_at(normals,rough,65536,phase)
  ref2=eval_at(normals,rough,32768,phase)
  print('phase',phase,'rough',rough,'reference convergence',formatv(np.sqrt(np.mean((ref-ref2)**2,axis=0))))
  for N in [64,128,256]:
   for k,m in enumerate(maps):
    out=eval_at(normals,rough,N,phase,m[1:])
    print(N,k,'rmse',formatv(np.sqrt(np.mean((out-ref)**2,axis=0))))
