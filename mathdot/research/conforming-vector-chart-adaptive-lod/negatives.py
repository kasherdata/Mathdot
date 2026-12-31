import numpy as np,json
from adaptive import *
from guard import exact_oblique
for k in ['ornate','rough','bad_cross']:
 u,v,B,D,P,F,ob=source(k)
 e=exact_oblique(P,ob)
 print(json.dumps(dict(kind=k,method='source_oblique',**e)))
for method,f in [('drop_triangle',F[1:]),('flip_triangle',np.concatenate([F[:1,::-1],F[1:]])),('duplicate_triangle',np.concatenate([F,F[:1]]))]:
 print(json.dumps(dict(method=method,**chart_check(f))))
