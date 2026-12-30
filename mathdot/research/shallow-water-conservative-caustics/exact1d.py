from study import *

from scipy.optimize import brentq
from scipy.integrate import quad
def exact1(W,t,dep):
    def map1(x):
      a,b=central_fast(np.array(x),np.array(0.),W,t,dep);return float(a)
    def det1(x):
      # map derivative = determinant (y identity)
      h,p,q=hfun(np.array(x),np.array(0.),W,t);H=0.
      for a,kx,ky,om,ph in W:H-=a*(kx*2*np.pi/L)**2*np.sin(kx*2*np.pi/L*x+om*t+ph)
      z=p*p;g=(1-ETA*ETA)/(1+ETA*np.sqrt(1+(1-ETA*ETA)*z));gp=-(1-ETA*ETA)**2*ETA/(2*np.sqrt(1+(1-ETA*ETA)*z)*(1+ETA*np.sqrt(1+(1-ETA*ETA)*z))**2)
      return float(1+g*p*p+(h+dep)*(g+2*gp*p*p)*H)
    def weight(x):
      return float(mapping(np.array(x),np.array(0.),W,t,dep)[2])
    x=np.linspace(0,L,8193); dd=np.array([det1(q) for q in x])
    cuts=[0.]
    for a,b,fa,fb in zip(x[:-1],x[1:],dd[:-1],dd[1:]):
      if fa*fb<0:cuts.append(brentq(det1,a,b,xtol=1e-13))
    cuts.append(L);out=np.zeros(N)
    for a,b in zip(cuts[:-1],cuts[1:]):
      fa,fb=map1(a),map1(b);lo=min(fa,fb);hi=max(fa,fb)
      new=[a,b]
      for k in range(math.ceil(lo*N/L),math.floor(hi*N/L)+1):
        q=k*L/N
        if lo+1e-13<q<hi-1e-13:new.append(brentq(lambda x:map1(x)-q,a,b,xtol=1e-13))
      new.sort()
      for c,e in zip(new[:-1],new[1:]):
        z=map1((c+e)/2);i=int(math.floor(z*N/L))%N
        out[i]+=quad(weight,c,e,epsabs=1e-13)[0]*N/L
    return np.tile(out,(N,1)),len(cuts)-2
def oneD():
    cases=[]
    for amp,dep in [(0,.8),(.04,.6),(.11,1.2),(.17,1.3)]:
      W=[(amp,3,0,.8,.7)]
      r,folds=exact1(W,.21,dep)
      ra=reference(W,.21,dep,M=1024)
      data=[]
      for K in [16,32,64]:
        a,stats=mesh(W,.21,dep,K);data.append([K,metric(filtered(a),filtered(r)),metric(a,r),stats])
      cases.append([amp,dep,folds,metric(filtered(ra),filtered(r)),data])
    print(json.dumps(cases))
oneD()
