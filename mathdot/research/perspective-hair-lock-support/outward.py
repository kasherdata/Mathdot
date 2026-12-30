import math,json,numpy as np
from fractions import Fraction as F
from conic import interval
def exactcheck(a,b,c,D,e,f,h,upper):
 a,b,c,D,e,f,h=map(F,[a,b,c,D,e,f,h]);r=h*D-a if upper else a-h*D
 return r>=0 and r*r>=(b-h*e)**2+(c-h*f)**2
def guarded(coeff,maxsteps=16):
 a,b,c,D,e,f=map(float,coeff)
 x=list(map(F,[D,e,f]))
 if not D>0 or x[0]**2<=x[1]**2+x[2]**2:return None
 try:lo,hi=interval(a,b,c,D,e,f)
 except (AssertionError,ValueError,ZeroDivisionError,OverflowError,FloatingPointError):return None
 if not math.isfinite(lo+hi):return None
 n=0
 for upper in (False,True):
  z=hi if upper else lo
  for i in range(maxsteps+1):
   if exactcheck(a,b,c,D,e,f,z,upper):break
   z=math.nextafter(z,math.inf if upper else -math.inf)
  else:return None
  if upper:hi=z
  else:lo=z
  n+=i
 return lo,hi,n
def run():
 rng=np.random.default_rng(781)
 for kind in ['regular','close-plane','small-radius-large-center','degenerate']:
  passed=refused=bad=corrected=0;maxsteps=0;err=[]
  for _ in range(4096):
   D=10**rng.uniform(-6,4);g=rng.uniform(.001,.6)if kind=='regular'else .99999999 if kind=='close-plane'else 1e-8 if kind=='small-radius-large-center'else 0
   ang=rng.uniform(-np.pi,np.pi);e,f=D*g*np.array([np.cos(ang),np.sin(ang)])
   a=float(D*rng.uniform(-5,5)*(1e6 if kind=='small-radius-large-center'else 1))
   b,c=D*rng.uniform(-.3,.3,2)*(1e-8 if kind=='small-radius-large-center'else 1)
   if kind=='degenerate':b=c=e=f=0
   z=list(map(float,[a,b,c,D,e,f]));r=guarded(z)
   if r is None:refused+=1;continue
   lo,hi,n=r;passed+=1;corrected+=n>0;maxsteps=max(maxsteps,n)
   assert exactcheck(*z,lo,False)and exactcheck(*z,hi,True)
   try:a0,b0=interval(*z);bad+=not(exactcheck(*z,a0,False)and exactcheck(*z,b0,True))
   except Exception:pass
  print(json.dumps(dict(kind=kind,queries=4096,passed=passed,refused=refused,naive_not_outward=bad,corrected=corrected,max_nextafter_steps=maxsteps)))
if __name__=='__main__':run()
