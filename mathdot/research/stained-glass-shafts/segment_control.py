# Independent quadrature check of homogeneous segment integral, not a native half-float/device proof.
import numpy as np,json
rng=np.random.default_rng(87)
x,w=np.polynomial.legendre.leggauss(64)
data=[]
for k in [0,1e-15,-1e-15,1e-9,-1e-9,.001,-.001,.8,-.8,5,-5]:
 for _ in range(100):
    a=rng.uniform(0,8);b=a+rng.uniform(1e-6,3);d=b-a
    E0=rng.uniform(0,2)-min(k*a,k*b)  # nonnegative physical endpoint optical depth
    low=min(E0+k*a,E0+k*b);kk=abs(k)
    v=np.exp(-low)*d*(1-.5*kk*d+(kk*d)**2/6) if kk*d<1e-8 else np.exp(-low)*(-np.expm1(-kk*d))/kk
    ref=(w*np.exp(-E0-k*((a+b)/2+d/2*x))).sum()*d/2
    data.append((abs(v-ref),abs(v-ref)/max(ref,1e-30)))
print(json.dumps({"cases":len(data),"max_abs":max(x[0] for x in data),"max_rel":max(x[1] for x in data)}))
