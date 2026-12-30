from analyze import *
def p32(d,pose):
 b,t,a=pose;A=rotation(b,t).astype(np.float32);pv=pivot.astype(np.float32)
 # separate-rounded binary32 multiply/add model; not actual GPU/FMA.
 q=(d['P'].astype(np.float32)+np.float32(a)*d['D'].astype(np.float32)).astype(np.float32)
 w=d['W'].astype(np.float32)[:,None]
 x=(q-pv).astype(np.float32)
 v=((x[:,0,None]*A[:,0]+x[:,1,None]*A[:,1])+x[:,2,None]*A[:,2]).astype(np.float32)
 bone=(v+pv).astype(np.float32)
 return ((np.float32(1)-w)*q+w*bone).astype(np.float32).astype(float)
for k in ['smooth','wrinkle','sculpt','rough']:
 for s in range(2):
  d=generate(k,s);c=dict(np.load(f'high_{k}_{s}.npz'));e=[];a=[];rounde=[]
  for pose in TRAIN+HELD:
   x=p32(d,pose);y=p32(c,pose);ref,*_=skin(d,pose);qc,*_=skin(c,pose)
   e.append(np.max(np.linalg.norm(x-y,axis=1)));a.append(np.max(angles(facen(x)[0],facen(y)[0])))
   rounde.append(max(np.max(np.linalg.norm(x-ref,axis=1)),np.max(np.linalg.norm(y-qc,axis=1))))
  print(json.dumps(dict(kind=k,seed=s,poses=len(e),maxpos=max(e),maxfacet=max(a),max_ideal_vs_fp32_vertex=max(rounde))),flush=True)
