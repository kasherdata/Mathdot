"""Actual authored animated joint surface clearance/winding sensitivity (sampled).
No anatomical or collision judgement; LBS pose can legitimately have exterior controls.
"""
import sys,json,numpy as np
from pathlib import Path
from glb import Model
from audit import weld,distance_winding
def run(path):
 m=Model(path);scale=np.linalg.norm(np.ptp(m.V,axis=0));V=m.V/scale;_,_,info=weld(V,m.F,1e-6)
 rows=[]
 for ix,a in enumerate(m.j['animations']):
  anim=a.get('name') or 'animation_%d'%ix;t0,t1=m.times(ix);samples=np.linspace(t0,t1,12);Gs=[m.globals(m.animation(ix,t)) for t in samples];Ts=[(m.skinning(G)/scale)[m.F] for G in Gs]
  for k,node in enumerate(m.joints):
   wt=float(np.sum(np.where(m.J==k,m.W,0)))
   res=[]
   for G,T in zip(Gs,Ts):
    Q=G[node,:3,3]/scale
    d,w=distance_winding(Q,T);res.append((d,w))
   ds=np.array(res)
   row={'model':Path(path).stem,'anim':anim,'joint':m.nodes[node].get('name',str(node)),'node':node,'weight':wt,'min_permil':float(ds[:,0].min()*1000),'max_permil':float(ds[:,0].max()*1000),'outside_winding_proxy':int(np.sum(abs(ds[:,1])<.5)),'sample_count':len(samples),'near_le_2permil':int(np.sum(ds[:,0]<=.002))}
   print('POSE_CLEARANCE',json.dumps(row),flush=True);rows.append(row)
 return rows
if __name__=='__main__':
 results=[]
 for p in sys.argv[1:]:results+=run(p)
 print('POSE_CLEARANCE_JSON '+json.dumps(results))
