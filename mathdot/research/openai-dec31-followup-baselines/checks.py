"""Independent original baseline checks of two of the six worker follow-ups."""
import numpy as np,json,math
from pathlib import Path
from numpy.polynomial import Polynomial,Chebyshev
x=np.linspace(-1,1,4097)
f=Polynomial([.08,0,0,0,0,.62,0,0,.30])
res=[]
for c,h in [(.18,.08),(.55,.12),(.86,.09),(.5,.45)]:
    composed=f(Polynomial([c,h]))
    reference=composed(x)
    taylor=Polynomial(composed.coef[:4])(x)
    nodes=np.cos(np.pi*(2*np.arange(4)+1)/8)
    cheb=Chebyshev.fit(nodes,composed(nodes),3,domain=[-1,1])(x)
    lut=np.interp(x,np.linspace(-1,1,4),composed(np.linspace(-1,1,4)))
    res.append({"c":c,"h":h,"rms":{k:float(np.sqrt(np.mean((a-reference)**2))) for k,a in [('late_taylor',taylor),('chebyshev',cheb),('linear_lut',lut)]}})
q=np.arange(256)/255
v=q*(1-q)
t=(1-math.sqrt(1-4*.01))/2
assert np.array_equal(v<=.01,(q<=t)|(q>=1-t))
out={"scope":"calculated polynomial and R8 classifier only","polynomial_samples":4*len(x),"results":res,"variance_cutoff_min":t,"equal_classifier_codes":256}
print(json.dumps(out,indent=2));Path("results.json").write_text(json.dumps(out,indent=2))
