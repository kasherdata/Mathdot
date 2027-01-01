"""Analytic neutral geometric control, not a native solver test."""
import math
rho, hold, q, firm, ks = 1000., 60., 2000., 4e5, 4e6
for h in (.0252,.0084):
    old=hold*q/(rho*h*h)
    qcrit=firm*rho*h*h/hold
    robin=2*ks/(rho*h)
    print(h,old,qcrit,robin,old>=firm,robin>=firm)
assert hold*q/(rho*.0252**2)<firm<hold*q/(rho*.0084**2)
assert 2*ks/(rho*.0252)<firm<2*ks/(rho*.0084)
R,G,d=.065,700.,.02
a=9.81*math.sin(math.radians(75))
A,V=math.pi*R**2,2*math.pi*R**3/3
K=G/d*A; F=rho*V*a
base=rho*a*R/(G/d); tip=base+rho*a*R**2/(2*G)
print(A,V,K,F,F/K,base,tip)
