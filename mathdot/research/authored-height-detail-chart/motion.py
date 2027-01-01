import numpy as np
from test import *
from sampled import bake,coarse,quant,sample
rng=np.random.default_rng(7921);A=np.array([[1.,.8],[.2,1],[.1,-.3]]);n=normalize(np.cross(A[:,0],A[:,1]));T=np.array([[3.,.5],[0,.33]])
x0=rng.random((768,2));view=normalize(np.array([.1,.2,1.]));light=normalize(np.array([-.2,.35,1.]));H=normalize(view+light)
def shade(N,r):
 nl=np.maximum(N@light,0);nv=np.maximum(N@view,1e-5);nh=np.maximum(N@H,0)
 a=r*r;d=a*a/(np.pi*(nh*nh*(a*a-1)+1)**2)
 vis=.5/(nl*np.sqrt(nv*nv*(1-a*a)+a*a)+nv*np.sqrt(nl*nl*(1-a*a)+a*a)+1e-10)
 F=.04+.96*(1-light@H)**5
 return np.c_[nl,d*vis*F*nl]
for lod in [0,2]:
 ht,mt=bake(128)
 for _ in range(lod):ht,mt=coarse(ht),coarse(mt)
 ht=quant(ht,'half','height');mt=quant(mt,'half','mask')
 for rough in [.15,.35]:
  errors=[];temp=[];last=None
  for frame in range(48):
   x=x0+np.array([frame*.002,frame*.0007]);q=x@T.T;_,bd=surf(x[:,0],x[:,1]);h,gd=detail(q);m,gm=mask(x,'boundary')
   ref=exact_normal(A,n,bd+m[:,None]*(gd@T)+h[:,None]*gm);hs,hd,_=sample(ht,q);ms,md,_=sample(mt,x)
   h,sgrad=hs[:,0],hs[:,1:];m,gmask=ms[:,0],ms[:,1:]
   normals=[normal_from_gradient(A,n,bd+m[:,None]*(sgrad@T)),normal_from_gradient(A,n,bd+m[:,None]*(sgrad@T)+h[:,None]*gmask),normal_from_gradient(A,n,bd+m[:,None]*(hd@T)+h[:,None]*md)]
   sr=shade(ref,rough);ss=np.array([shade(a,rough) for a in normals]);er=ss-sr;errors.append(er*er)
   if last is not None:temp.append((er-last)**2)
   last=er
  print('LOD',lod,'rough',rough,'spatial diffuse/spec RMS',np.sqrt(np.mean(errors,axis=(0,2))).tolist(),'motion residual diffuse/spec RMS',np.sqrt(np.mean(temp,axis=(0,2))).tolist())
