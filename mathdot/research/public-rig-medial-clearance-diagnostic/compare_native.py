import sys, numpy as np
from pathlib import Path
from scipy.spatial import cKDTree
from glb import Model
p=Path(sys.argv[1])
for path in sys.argv[2:]:
 m=Model(path);scale=np.linalg.norm(np.ptp(m.V,axis=0))
 for f in [0,1,12,24]:
  V=np.load(p/(Path(path).stem+'_frame%d.npy'%f))
  cand=[]
  for k in range(len(m.j['animations'])):
   lo,hi=m.times(k)
   for t in sorted(set([lo,max(float(lo),f/24),max(float(lo),(f-1)/24)])):
    G=m.globals(m.animation(k,t));O=m.skinning(G);O=O[:,[0,2,1]];O[:,1]*=-1
    d=cKDTree(O).query(V)[0];q=cKDTree(V).query(O)[0]
    cand.append((max(np.max(d),np.max(q))/scale,k,float(t),np.sqrt(np.mean(d*d))/scale,len(V),len(O)))
  print('BLENDER PARITY best',Path(path).stem,f,min(cand),'top3',sorted(cand)[:3])
