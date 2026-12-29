import math,numpy as np
from test import *
def bake(n):
 u,v=np.meshgrid((np.arange(n)+.5)/n,(np.arange(n)+.5)/n)
 x=np.stack([u.ravel(),v.ravel()],axis=1);h,g=detail(x);m,gm=mask(x,'boundary')
 return np.c_[h,g].reshape(n,n,3),np.c_[m,gm].reshape(n,n,3)
def coarse(t):return t.reshape(t.shape[0]//2,2,t.shape[1]//2,2,3).mean(axis=(1,3))
def sample(t,uv):
 n=t.shape[0];z=uv*n-.5;i=np.floor(z).astype(int);w=z-i;u,v=w[:,0,None],w[:,1,None]
 x,y=i[:,0],i[:,1];a,b,c,d=t[y%n,x%n],t[y%n,(x+1)%n],t[(y+1)%n,x%n],t[(y+1)%n,(x+1)%n]
 value=(a*(1-u)+b*u)*(1-v)+(c*(1-u)+d*u)*v
 du=n*((b-a)*(1-v)+(d-c)*v);dv=n*((c-a)*(1-u)+(d-b)*u)
 return value,np.stack([du[:,0],dv[:,0]],axis=-1),w
def quant(t,kind,typ):
 if kind=='f64':return t
 if kind=='half':return t.astype(np.float16).astype(float)
 if typ=='height':lo=np.array([-.04,-.56,-.41]);hi=-lo
 else:lo=np.array([0,-5,-5]);hi=np.array([1,5,5])
 assert np.all(t>=lo-1e-10) and np.all(t<=hi+1e-10)
 return np.round((t-lo)/(hi-lo)*255)/255*(hi-lo)+lo
def rms(a,b):return np.sqrt(np.mean(angle(a,b)**2))
if __name__=="__main__":
 rng=np.random.default_rng(81793)
 A=np.array([[1.,.8],[.2,1],[.1,-.3]]);n=normalize(np.cross(A[:,0],A[:,1]))
 for chart,T in [('rotate',np.array([[0.,-1],[1,0]])),('mirror',np.array([[-1.,0],[0,1.]])),('stretched',np.array([[3.,.5],[0,.33]])),('rank1',np.array([[1.,1],[1,1]]))]:
  x=rng.random((4096,2));q=x@T.T;bh,bd=surf(x[:,0],x[:,1]);h,gd=detail(q);m,gm=mask(x,'boundary')
  analytic=exact_normal(A,n,bd+m[:,None]*(gd@T)+h[:,None]*gm)
  ht,mt=bake(128)
  for lod in range(4):
   for fmt in ['f64','half','unorm8']:
    hq,mq=quant(ht,fmt,'height'),quant(mt,fmt,'mask')
    hs,hder,_=sample(hq,q);ms,mder,_=sample(mq,x)
    h,gd=hs[:,0],hs[:,1:];m,gm=ms[:,0],ms[:,1:]
    baseline=normal_from_gradient(A,n,bd+m[:,None]*(gd@T))
    packed=normal_from_gradient(A,n,bd+m[:,None]*(gd@T)+h[:,None]*gm)
    exact=exact_normal(A,n,bd+m[:,None]*(hder@T)+h[:,None]*mder)
    # Exact derivative of stored height reconstruction (not interpolated authored derivative channels).
    texonly=normal_from_gradient(A,n,bd+m[:,None]*(hder@T)+h[:,None]*mder)
    assert np.max(angle(exact,texonly))<1e-12
    print(chart,lod,fmt,'analytic RMS',rms(baseline,analytic),rms(packed,analytic),rms(exact,analytic),'realized-height RMS',rms(baseline,exact),rms(packed,exact),rms(texonly,exact))
   ht,mt=coarse(ht),coarse(mt)
 # independent finite differences of actual stored bilinear height, exclude boundaries close to derivative discontinuity
 ht,mt=bake(64);T=np.array([[0.,-1],[1,0]]);x=rng.random((2048,2));q=x@T.T
 hs,hder,wh=sample(ht,q);ms,mder,wm=sample(mt,x)
 _,bd=surf(x[:,0],x[:,1])
 safe=np.all((wh>1e-3)&(wh<1-1e-3)&(wm>1e-3)&(wm<1-1e-3),axis=1)
 x=x[safe]
 def P(x):
  h,_,_=sample(ht,x@T.T);m,_,_=sample(mt,x);b,_=surf(x[:,0],x[:,1])
  return x@A.T+(b+h[:,0]*m[:,0])[:,None]*n
 eps=1e-7;du=np.array([eps,0]);dv=np.array([0,eps]);oracle=normalize(np.cross((P(x+du)-P(x-du))/(2*eps),(P(x+dv)-P(x-dv))/(2*eps)))
 actual=exact_normal(A,n,bd[safe]+ms[safe,0,None]*(hder[safe]@T)+hs[safe,0,None]*mder[safe])
 print('realized independent interior finite diff',len(x),'max',np.max(angle(oracle,actual)))
