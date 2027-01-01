"""Postprocess same saved tetra candidate; do not construct a new mesh."""
import json,numpy as np,itertools
from pathlib import Path
D=json.loads(Path(__file__).with_name('result.json').read_text());V=np.array(D['chosen_vertices']);T=np.array(D['tet_indices']);Q=V[T]
J=np.stack((Q[:,1]-Q[:,0],Q[:,2]-Q[:,0],Q[:,3]-Q[:,0]),axis=2);vol=np.linalg.det(J)/6;valid=vol>0
pairs=list(itertools.combinations(range(4),2));l2=sum(np.sum((Q[:,i]-Q[:,j])**2,axis=1) for i,j in pairs)
qa=12*(3*np.maximum(vol,0))**(2/3)/l2
aa=[]
for i in range(4):
 ids=[j for j in range(4) if j!=i];aa.append(np.linalg.norm(np.cross(Q[:,ids[1]]-Q[:,ids[0]],Q[:,ids[2]]-Q[:,ids[0]]),axis=1)/2)
al=np.min(3*vol[:,None]/np.stack(aa,axis=1),axis=1)
print(json.dumps(dict(min_positive_volume_m3=float(min(vol[valid])),min_positive_shape_quality=float(min(qa[valid])),min_positive_altitude_m=float(min(al[valid])),max_positive_rest_jacobian_condition=float(max(np.linalg.cond(J[valid]))),zero_tet_indices=np.where(~valid)[0].tolist(),zero_all_base_count=int((Q[~valid,:,2]==0).all(axis=1).sum()),smallest_positive_altitude_tet=T[np.argmin(np.where(valid,al,np.inf))].tolist()),indent=2))
