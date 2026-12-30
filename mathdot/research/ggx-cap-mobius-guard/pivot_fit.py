import numpy as np
from scipy.integrate import quad
from scipy.optimize import minimize_scalar
from scipy.special import roots_legendre
rng=np.random.default_rng(198)
def tfrom(u,a):return 2*a*a*u/(1-(1-a*a)*u)
def ufrom(t,a):return t/(2*a*a+(1-a*a)*t)
def g(u,a,f0):
 q=np.maximum(0,1-tfrom(u,a));V=.5/(q+np.sqrt(a*a+(1-a*a)*q*q));F=f0+(1-f0)*(1-np.sqrt((1+q)/2))**5
 return q*V*F
def ratio(u,a,ap):
 t=tfrom(u,a);return (ap/a)**2*((2*a*a+(1-a*a)*t)/(2*ap*ap+(1-ap*ap)*t))**2
def fit(a,f0,truncate):
 maxu=ufrom(1,a);Z=quad(lambda u:g(u,a,f0),0,maxu,epsabs=1e-14,epsrel=1e-10)[0]
 z,w=roots_legendre(128);edges=np.unique(np.r_[0.,np.linspace(0,maxu,128),maxu,1-2.**(-np.arange(1,40)),1.]);u=np.concatenate([l+(h-l)*(z+1)/2 for l,h in zip(edges[:-1],edges[1:])]);ww=np.concatenate([(h-l)/2*w for l,h in zip(edges[:-1],edges[1:])]);actual=np.where(u<=maxu,g(u,a,f0)/Z,0)
 def loss(lp):
  ap=np.exp(lp);p=ratio(u,a,ap)
  if truncate:p=np.where(u<=maxu,p*(1+ap*ap),0)
  return .5*np.dot(ww,np.abs(actual-p))
 x=minimize_scalar(loss,bounds=(np.log(a)-2,min(np.log(a)+1,0.)),method='bounded',options={'xatol':1e-6})
 return np.exp(x.x),x.fun,loss(np.log(a))
for r in [.04,.08,.15,.25,.4,.6,.8,1.]:
 for f0 in [.04,1.]:
  a=r*r
  p=fit(a,f0,False);q=fit(a,f0,True)
  print(r,f0,'full fitted alfa ratio',p[0]/a,'TV',p[1],'raw',p[2],'hemisphere fitted ratio',q[0]/a,'TV',q[1],'raw trunc',q[2])
