"""Stationary short-fiber coverage model; independent raster union of projected curved capsules.
This is occupancy, not radiometric BRDF or alpha compositing. Unit mm."""
import numpy as np
from scipy.stats import poisson
PI=np.pi
def mark(rng,n):
 phi=rng.normal(0,np.deg2rad(32),n);t=np.column_stack([np.cos(phi),np.sin(phi),np.zeros(n)])
 L=np.clip(rng.lognormal(np.log(.78),.31,n),.25,1.65);diam=np.clip(rng.normal(.017,.004,n),.010,.028)
 a=np.deg2rad(np.clip(rng.normal(48,12,n),20,78));b=np.deg2rad(np.clip(rng.normal(12,8,n),2,35))
 P=[np.zeros((n,3))];steps=6
 for k in range(steps):
  s=(k+.5)/steps;ang=a*(1-s)+b*s;v=t*np.cos(ang)[:,None];v[:,2]=np.sin(ang)
  P.append(P[-1]+v*L[:,None]/steps)
 return np.stack(P,axis=1),diam[:,None]/2*(.18+.82*(1-np.linspace(0,1,steps+1)[None,:])**.45)
def raster(P,R,root,W,H,pix):
 NX=int(np.ceil(W/pix));NY=int(np.ceil(H/pix));dx=W/NX;dy=H/NY
 # Local bounding box in unwrapped periodic coordinates.
 lo=np.floor((P.min(0)-R.max())/[dx,dy]-1).astype(int);hi=np.ceil((P.max(0)+R.max())/[dx,dy]+1).astype(int)
 xx=np.arange(lo[0],hi[0]+1);yy=np.arange(lo[1],hi[1]+1)
 X,Y=np.meshgrid((xx+.5)*dx,(yy+.5)*dy);q=np.stack([X,Y],axis=-1)
 mask=np.zeros(X.shape,bool)
 for j in range(len(P)-1):
  a=P[j];b=P[j+1];d=b-a
  t=np.clip(np.sum((q-a)*d,axis=-1)/max(d@d,1e-20),0,1)
  r=R[j]*(1-t)+R[j+1]*t;mask|=np.sum((q-(a+t[...,None]*d))**2,axis=-1)<=r*r
 iy,ix=np.where(mask)
 return (yy[iy]%NY,xx[ix]%NX),mask.sum()*dx*dy
def run():
 rng=np.random.default_rng(331);density=4.16;side=10.;pix=.003
 for theta in [0,30,60,75,85]:
  ang=np.deg2rad(theta);mu=np.cos(ang);W=side*mu;H=side;NX=int(np.ceil(W/pix));NY=int(np.ceil(H/pix))
  stats=[]
  for rep in range(6):
   n=rng.poisson(density*side*side);P,R=mark(rng,n)
   X=rng.uniform(0,W,n);Y=rng.uniform(0,H,n)
   if rep==5:
    # deliberately non-Poisson near-uniform grid control, same mark distribution.
    n=400;P,R=mark(rng,n);gx,gy=np.meshgrid(np.arange(20),np.arange(20));X=(gx.ravel()+rng.uniform(.2,.8,n))*W/20;Y=(gy.ravel()+rng.uniform(.2,.8,n))*H/20
   # Orthographic projection in local x-z view plane.
   Q=np.stack([P[...,0]*mu-P[...,2]*np.sin(ang),P[...,1]],axis=-1)
   length=np.linalg.norm(np.diff(Q,axis=1),axis=-1)
   # Upper proxy: sum segment area with max radius + endpoint cap per segment (loose but positive).
   top=np.sum(2*np.maximum(R[:,:-1],R[:,1:])*length+PI*np.maximum(R[:,:-1],R[:,1:])**2,axis=1)
   mask=np.zeros((NY,NX),bool);area=[]
   for i in range(n):
    ids,a=raster(Q[i]+[X[i],Y[i]],R[i],None,W,H,pix);mask[ids]=True;area.append(a)
   measured=mask.mean();expected=1-np.exp(-density*np.mean(area)/mu);proxy=1-np.exp(-density*top.mean()/mu)
   # For this particular sample, actual union never exceeds sum individual area divided by domain.
   coverbound=min(1.,sum(area)/(W*H))
   stats.append([measured,expected,proxy,coverbound,abs(measured-expected),max(0,measured-coverbound)])
   print('COVER',theta,rep,'n',n,'observed',measured,'stationary Poisson using measured individual area',expected,'segment upper proxy',proxy,'union bound',coverbound,flush=True)
  A=np.array(stats)
  print('MEAN',theta,A[:5].mean(0).tolist(),'grid control',A[5].tolist(),flush=True)
if __name__=='__main__':run()
