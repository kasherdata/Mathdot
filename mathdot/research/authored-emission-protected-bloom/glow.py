import numpy as np
from scipy.special import erf
from scipy.ndimage import convolve1d
rng=np.random.default_rng(481)
K=np.array([.0285,.0672,.1240,.1790,.2024,.1790,.1240,.0672,.0285])
LUMA=np.array([.299,.587,.114])
C=12.;T=1.;S=2.
def conv(x,normalized=True):
 k=K/K.sum() if normalized else K
 return convolve1d(convolve1d(x,k,axis=0,mode='wrap'),k,axis=1,mode='wrap')
def native(x,exposure=1,bloom=0,cap=C,normalize=False):
 c=max(cap,6.);g=x/(1+(x@LUMA)[...,None]/c)
 y=conv(g,normalize)
 y=y/(1-(y@LUMA)[...,None]/c);y*=exposure
 a=np.clip((y.max(2)-T)/S,0,1);f=np.maximum(bloom,a*a*(3-2*a))
 return np.minimum(y*f[...,None],cap)
def gauss(sz,x,y,sig,energy,color):
 e=np.arange(sz+1)
 g=lambda c:.5*np.diff(erf((e-c)/(np.sqrt(2)*sig)))
 return energy*g(y)[:,None,None]*g(x)[None,:,None]*np.asarray(color)[None,None,:]
def err(a,b):return np.linalg.norm(a-b)/max(1e-30,np.linalg.norm(b))
# exact algebraic sparse emitter, normalized kernel conceptual; compare actual weight sum separately
for p in [.001,.01,.05,.25]:
 print('sparse coverage',p)
 for e in [12.,100.,1000.,10000.]:
  linear=p*e
  harmonic=1/((1-p)/C+p/(C+e))-C
  z=p*e/(1+e/C);z*=K.sum()**2;exact_weight_shader=z/(1-z/C)
  t=np.clip((exact_weight_shader-T)/S,0,1);nativeglow=min(C,exact_weight_shader*t*t*(3-2*t))
  print(e,'linear',linear,'harmonic',harmonic,'actual-weight',exact_weight_shader,'native glow threshold',nativeglow)
N=48
B=np.broadcast_to(np.array([.15,.12,.17]),(N,N,3)).copy()
b0=native(B)
for scenario in ['stable','firefly','true_reflection']:
 for sig,energy in [(.10,1.2),(.10,12.),(.25,120.),(.6,12.),(1.5,120.)]:
  ys=[];pred=[[],[],[]];flux=[[],[],[]]
  for i in range(121):
   # phase movement at subpixel scale, away from boundary; all source area explicitly integrated
   phi=2*np.pi*i/120;E=gauss(N,20.5+.9*np.sin(phi),21.5+.9*np.cos(phi),sig,energy,[1,.43,.07])
   R=B.copy();Rtrue=B.copy()
   if scenario=='firefly':
    # deliberately spurious sparse render outliers, not actual light
    if i%4==0:R[33+(i%3),32+(i%4)]+=np.array([90.,115.,100.])
   if scenario=='true_reflection':
    G=gauss(N,32.5,33.5,.2,40,[.7,.9,1]);R+=G;Rtrue+=G
   x=R+E
   # known-source reference: optical emission plus physically true residual glow policy
   y=conv(E)+native(Rtrue)-b0
   out=[native(x)-b0,conv(x-B),conv(E)+native(R)-b0]
   ys.append(y)
   for j in range(3):pred[j].append(out[j]);flux[j].append(out[j].sum())
  yy=np.array(ys);rr=[np.array(q) for q in pred]
  print(scenario,'sig',sig,'energy',energy,'mean spatial rel',np.round([np.mean([err(a,b) for a,b in zip(o,yy)]) for o in rr],6),'temporal delta rel',np.round([err(np.diff(o,axis=0),np.diff(yy,axis=0)) for o in rr],6),'flux ratio',np.round([np.mean(q)/yy.sum((1,2,3)).mean() for q in flux],6),'flux CV',np.round([np.std(q)/max(1e-30,np.mean(q)) for q in flux],6))
# energy convention: partition visible emission; positive convex PSF. Other radiance unaffected
for sig in [.12,.4,1.2]:
 E=gauss(N,20.2,21.8,sig,120,[1,.2,.7]);beta=.04
 out=B+E-beta*E+beta*conv(E)
 print('energy',sig,'max channel integral discrepancy',np.max(abs(out.sum((0,1))-(B+E).sum((0,1)))),'min',out.min())
