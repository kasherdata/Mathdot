import numpy as np,math,json
from fractions import Fraction as Q
F=480;K=2**-40
def term(h,l,u,a,b):
 M=abs(h)*max(abs(l),abs(u))+F*max(abs(a),abs(b))+1.;E=K*M
 return min(h*l,h*u)-F*b-E,max(h*l,h*u)-F*a+E
def fast(h,lo,hi,upper):
 if not math.isfinite(h) or abs(h)>=2**30 or any(not math.isfinite(x)or abs(x)>=2**20 for x in [*lo,*hi]):return False
 # coefficients a,b,c,D,e,f
 L,U=term(h,lo[3],hi[3],lo[0],hi[0]);r=L if upper else -U
 V,W=term(h,lo[4],hi[4],lo[1],hi[1]);X,Y=term(h,lo[5],hi[5],lo[2],hi[2]);v=max(abs(V),abs(W));w=max(abs(X),abs(Y))
 return r>=0 and r*r>=(1+K)*(v*v+w*w)+K
def exact(h,coeff,upper):
 a,b,c,D,e,f=map(lambda x:Q(float(x)),coeff);h=Q(float(h));r=h*D-F*a if upper else F*a-h*D
 return r>=0 and r*r>=(h*e-F*b)**2+(h*f-F*c)**2
def exact_interval(h,lo,hi,upper):
 h=Q(float(h));l=[Q(float(x))for x in lo];u=[Q(float(x))for x in hi]
 def terms(j,k):
  p=[h*l[k],h*u[k]]
  return min(p)-F*u[j],max(p)-F*l[j]
 a,b=terms(0,3);r=a if upper else -b
 x,y=terms(1,4);v=max(abs(x),abs(y));x,y=terms(2,5);w=max(abs(x),abs(y))
 return r>=0 and r*r>=v*v+w*w
def extrema(c):
 a,b,d,D,e,f=c;z=a/D;B=b-z*e;C=d-z*f;A=D*D-e*e-f*f;g=B*e+C*f;k=B*B+C*C
 q=-g-math.copysign(math.sqrt(max(0,g*g+A*k)),g);x=q/A;y=-k/q if q else 0
 return F*(z+min(x,y)),F*(z+max(x,y))
def run():
 rng=np.random.default_rng(552)
 for label in ['ordinary','near-plane','offaxis','tiny','interval']:
  N=4096;accept=reject=wrong=expanded=outward=0
  for _ in range(N):
   D=10**rng.uniform(-1,3);r=.9999999 if label=='near-plane' else rng.uniform(.01,.8);phi=rng.uniform(-np.pi,np.pi);e,f=D*r*np.array([np.cos(phi),np.sin(phi)])
   a=D*rng.uniform(-5,5)*(1000 if label=='offaxis' else 1);b,c=D*rng.uniform(-.4,.4,2)*(1e-8 if label=='tiny'else 1)
   coeff=np.array([a,b,c,D,e,f]);er=np.abs(coeff)*2**-21+1e-10 if label=='interval' else np.zeros(6)
   lo=np.nextafter(coeff-er,-np.inf);hi=np.nextafter(coeff+er,np.inf);x,y=extrema(coeff)
   for upper,h0 in [(False,math.floor(x)),(True,math.ceil(y))]:
    for shift in [-1,0,1,2]:
     h=h0+(shift if upper else -shift);ok=fast(h,lo,hi,upper)
     if ok:
      accept+=1
      # every 64 corner coefficient combination is supported; convex interval residual inequality extends all coefficients.
      assert exact_interval(h,lo,hi,upper)
      if shift==-1:wrong+=1
      else:outward+=1
     else:reject+=1
   # count any accepted original boundary only; invalid endpoints expected to refuse.
  print(json.dumps(dict(label=label,queries=N*8,accepted=accept,rejected=reject,accepted_inward_shift=wrong,exact_interval_checks=accept)))
if __name__=='__main__':run()
