import numpy as np
from test import *
rng=np.random.default_rng(61921)
A=np.array([[1.,.8],[.2,1],[.1,-.3]]);n=normalize(np.cross(A[:,0],A[:,1]))
T=np.array([[3.,.5],[0,.33]]);u=rng.random((4096,2));_,bd=surf(u[:,0],u[:,1]);h,gd=detail(u@T.T);m,gm=mask(u,'boundary')
p=bd+m[:,None]*(gd@T)+h[:,None]*gm
ref=exact_normal(A,n,p)
for condition in [1,10,100,1000,10000,1e6,1e8]:
 errors=[[],[]];refuse=0
 for i in range(256):
  a,b=rng.uniform(0,2*np.pi,2)
  R=lambda t:np.array([[np.cos(t),-np.sin(t)],[np.sin(t),np.cos(t)]])
  S=R(a)@np.diag([1.,1./condition])@R(b)
  P=(A@S).astype(np.float32);D1=S.astype(np.float32);D2=(T@S).astype(np.float32)
  if np.linalg.svd(P.astype(float),compute_uv=False)[1]/np.linalg.svd(P.astype(float),compute_uv=False)[0]<1e-3:refuse+=1
  # direct covector screen composition; avoids explicit UV-inverse, but geometric screen conditioning still matters.
  g=(bd[i:i+1].astype(np.float32)@D1 + np.float32(m[i])*(gd[i:i+1].astype(np.float32)@D2) + np.float32(h[i])*(gm[i:i+1].astype(np.float32)@D1))
  a0=normal_from_gradient(P,n,g,np.float32)
  # strong explicit UV inverse and current precomputed geometry when known; illconditioned S can perturb inferred T.
  T0=D2@np.linalg.inv(D1)
  g0=bd[i:i+1].astype(np.float32)+np.float32(m[i])*(gd[i:i+1].astype(np.float32)@T0)+np.float32(h[i])*gm[i:i+1].astype(np.float32)
  a1=normal_from_gradient(A,n,g0,np.float32)
  errors[0].append(float(angle(a0,ref[i:i+1])[0]));errors[1].append(float(angle(a1,ref[i:i+1])[0]))
 print('screen cond',condition,'direct max',max(errors[0]),'inverse max',max(errors[1]),'physical geometry refusals',refuse)
