"""Calculated depth-clipped ray optical mass, not a native or visual test."""
import math,itertools,json
import numpy as np
from numpy.polynomial.legendre import leggauss
normal=lambda x:np.exp(-.5*np.asarray(x)**2)/math.sqrt(2*math.pi)
def exact_pr(a,b): # stable tail difference
    if b<=0:return exact_pr(-b,-a)
    if a>=0:return .5*(math.erfc(a/math.sqrt(2))-math.erfc(b/math.sqrt(2)))
    return .5*(math.erf(b/math.sqrt(2))-math.erf(a/math.sqrt(2)))
# A well-known low-cost erf approximation; numerical rather than novel.
def erf_fast(x):
    sign=1 if x>=0 else -1
    x=abs(x);t=1/(1+.3275911*x)
    return sign*(1-((((1.061405429*t-1.453152027)*t+1.421413741)*t-.284496736)*t+.254829592)*t*math.exp(-x*x))
def fast_pr(a,b):return .5*(erf_fast(b/math.sqrt(2))-erf_fast(a/math.sqrt(2)))
def simpson(a,b):
    a=max(a,-10);b=min(b,10)
    if b<=a:return 0.
    n=4096;x=np.linspace(a,b,n+1);y=normal(x)
    return (b-a)/(3*n)*(y[0]+y[-1]+4*y[1:-1:2].sum()+2*y[2:-1:2].sum())
g,w=leggauss(8)
def gl8(a,b):
    a=max(a,-10);b=min(b,10)
    if b<=a:return 0.,0
    n=math.ceil((b-a)/2);s=0.
    for lo,hi in zip(np.linspace(a,b,n+1)[:-1],np.linspace(a,b,n+1)[1:]):
        s+=(hi-lo)/2*np.dot(w,normal((lo+hi)/2+(hi-lo)/2*g))
    return s,8*n
def alpha(x,t):return -math.expm1(-max(0,x)*t)*255
stats={k:[] for k in ("center_gate","midpoint16","midpoint32","midpoint64","midpoint256","cdf_exact","cdf_approx","gl8")}
calls=[]
for L,s in itertools.product([.15,.5,1],[.002,.005,.01,.025,.1,.3]):
 for mu,t in itertools.product([-2*s,0,s,L/2,L-s,L,L+2*s],[.25,2,8]):
    a,b=-mu/s,(L-mu)/s;ref=alpha(simpson(a,b),t);p,n=gl8(a,b);calls.append(n)
    values={"center_gate":float(0<=mu<=L),"cdf_exact":exact_pr(a,b),"cdf_approx":fast_pr(a,b),"gl8":p}
    for m in (16,32,64,256):
        values[f"midpoint{m}"]=(b-a)/m*normal(a+(np.arange(m)+.5)*(b-a)/m).sum()
    for k,v in values.items():stats[k].append(abs(alpha(v,t)-ref))
r={k:dict(n=len(v),RMS=float(np.sqrt(np.mean(np.square(v)))),max=max(v),exceed_one=sum(x>1 for x in v)) for k,v in stats.items()}
print(json.dumps(dict(scope="calculated scalar attenuation only",results=r,gl8_calls=dict(mean=float(np.mean(calls)),max=max(calls))),indent=2))
