import numpy as np,json,glob
from study import unit
for p in sorted(glob.glob('*.npz')):
 if not any(m in p for m in ['world_iso','world_aniso','direct_iso','direct_aniso','hybrid_screen','hybrid_normal','hybrid_diagonal']):continue
 q=np.load(p);P,N,F=q['P'],q['N'],q['F'];x=P[F];n=N[F]
 cross=np.cross(x[:,2]-x[:,0],x[:,1]-x[:,0]);area=np.linalg.norm(cross,axis=1);f=unit(cross);d=np.sum(n*f[:,None,:],axis=-1)
 print(json.dumps(dict(file=p,triangles=len(F),degenerate=int(np.count_nonzero(area<=1e-15)),backward_corner_triangles=int(np.count_nonzero(d.min(1)<0)),max_corner_angle=float(np.degrees(np.arccos(np.clip(d.min(),-1,1)))),p95_corner_angle=float(np.quantile(np.degrees(np.arccos(np.clip(d.min(1),-1,1))),.95)))))

