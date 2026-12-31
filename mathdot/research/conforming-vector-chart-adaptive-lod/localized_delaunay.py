import numpy as np,sys,json,os
from flat_hybrid import local_source,flat_hybrid
from adaptive import *
from overlay_guard import measure
od=sys.argv[1]
for k in ['localized','localized_chip']:
 B,P,F,ob=local_source(k);nn,_=norm(P,F);ff,_=flat_hybrid(B,P,F);target=len(ff)
 z=delaunay(P,F,[target])[target];C=chart_check(z);assert C['chart_valid'];a=measure(P,z,F,ob)
 print(json.dumps(dict(kind=k,method='delaunay',triangles=len(z),**C,**a)),flush=True)
 for ci in range(4):
  for fr,t in enumerate(np.linspace(0,1,3)):
   eye,Z=camera(t,ci)
   with open(f'{od}/{k}.{target}.extra{ci}.{fr}.txt','w')as f:
    f.write(' '.join(map(str,eye))+'\n'+' '.join(map(str,Z.ravel()))+'\n')
    for lab,A in [('ref',(P,nn,F)),('delaunay',compact(P,z,nn))]:
     p,n,T=transform(A,t);f.write(f'{lab} {len(p)} {len(T)}\n');np.savetxt(f,np.c_[p,n],fmt='%.10g');np.savetxt(f,T[:,[0,2,1]],fmt='%d')
