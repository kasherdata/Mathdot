import math, numpy as np,random
from test import *
def gauss(q,m):
 if q==0:return np.array([0.]),np.array([1.])
 d=np.array([(i+(i+1)*q)/(1-q) for i in range(m)])
 e=np.arange(1,m)*math.sqrt(q)/(1-q)
 J=np.diag(d)+np.diag(e,1)+np.diag(e,-1)
 v,U=np.linalg.eigh(J)
 return v,U[0,:]**2
def cert(T,q,h,m):
 # f(x)=.5+.5 cos(ωx+φ), h incorporates ω. Gauss 2m derivative max .5 |h|^(2m).
 return min(T,.5*T*(abs(h)**(2*m))*math.factorial(m)**2*q**m/((1-q)**(2*m)*math.factorial(2*m)))
rng=random.Random(677)
for label in ['smooth_low_frequency','arbitrary_high_frequency']:
 n=2000;wins=0;calls0=calls1=0;passed=0;bad=0;errmax=0;refcheck=0
 for i in range(n):
  mu=10**rng.uniform(-3,-.01);eta=rng.uniform(1.05,2.5);tau=10**rng.uniform(-6,-.1)
  W,Q,T,mt,R=params(mu,eta,tau,'transmit');p=rng.uniform(-math.pi,math.pi)
  h=10**rng.uniform(-4,-1) if label=='smooth_low_frequency' else 10**rng.uniform(-2,2)
  for q,t in zip(Q,T):
   ref=t*(.5+.5*((1-q)*complex(math.cos(p),math.sin(p))/(1-q*complex(math.cos(h),math.sin(h)))).real)
   if i%100==0:
    N=truncation(t,q,1e-12)
    r=sum(t*(1-q)*q**k*(.5+.5*math.cos(p+h*k)) for k in range(N))
    assert abs(ref-r)<1.1e-12;refcheck+=1
   N=truncation(t,q,1e-5);best=N
   for m in range(1,5):
    bound=cert(t,q,h,m)
    x,w=gauss(q,m);val=t*np.dot(w,.5+.5*np.cos(p+h*x))
    e=abs(val-ref)
    if e>bound+1e-12:bad+=1
    if bound<=1e-5:
     best=min(best,m);passed+=1;errmax=max(errmax,e)
   wins+=best<N;calls0+=N;calls1+=best
 print(label,'pol_queries',n*2,'bound_disagreements',bad,'passing_rules',passed,'certified_max_error',errmax,'calls',calls0,calls1,'win_cases',wins,'reference_checks',refcheck)
