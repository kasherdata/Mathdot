import numpy as np
from test import *
from area import grid
b=.8
levels=[80,40,20,10,5]
A={n:grid(n,b) for n in levels}
print('chain from represented point centers and exact source-area average; exact geometry areas. levels 80→40→20→10→5, 5→2 refused by 2x specialist.')
for source_mode in ['center','area']:
 prev={}
 for phase in [.127,.147,.167,.187,.207]:
  u,v=points(80);x,y,z,_=direction(u,v,b);src=colors(x,y,z,phase)
  if source_mode=='area':src,_=integrate(80,b,phase,16)
  maps=[src.copy() for _ in range(5)]
  u,v=points(80);mask=(abs(u-.5)<b/2)&(abs(v-.5)<b/2)
  initial=np.sum(src[mask]*A[80][mask,None],axis=0)
  for n in levels[1:]:
   ref,_=integrate(n,b,phase,24)
   u,v=points(n);mask=(abs(u-.5)<b/2)&(abs(v-.5)<b/2)
   nexts=[variants(m,n,b,A[n*2])[k] for k,m in enumerate(maps)]
   print(source_mode,phase,n,'unique area',A[n][mask].sum())
   for k,m in enumerate(nexts):
    e,bias=stats(m,ref,A[n],mask)
    energy=np.sum(m[mask]*A[n][mask,None],axis=0)
    if abs(A[n][mask].sum()-4*np.pi)<1e-10:
     drift=np.max(abs(energy-initial))
    else:drift=float('nan')
    key=(n,k)
    temp=stats((m-prev[key][0]),(ref-prev[key][1]),A[n],mask)[0] if key in prev else np.full(8,np.nan)
    prev[key]=(m,ref)
    print(k,'rmse',formatv(e),'energy_drift_max',drift,'motion',formatv(temp))
   maps=nexts
