"""Supplemental precision falsification for poly_mass.py, non-grid rotations."""
import json,math
from pathlib import Path
import numpy as np
from poly_mass import cells,mesh,affine,oracle,eval_case,SEEDS,SCALES
rows=[]
for seed in SEEDS:
    vox=cells('notch',seed);V,F=mesh(vox);A,det=affine(seed,'notch')
    theta=.123+seed*.000013;phi=.417+seed*.000009
    c,s=math.cos(theta),math.sin(theta);u,v=math.cos(phi),math.sin(phi)
    R=np.array([[c,-s,0],[s,c,0],[0,0,1.]])@np.array([[u,0,v],[0,1.,0],[-v,0,u]])
    A=R@A
    for h in SCALES:
        local=V@A.T*h;truth=oracle(vox,A,det,h)
        for offset in [1e6,1e9,1e12]:
            t=np.array([offset+.123456789,-1.37*offset+.223456789,.71*offset-.323456789])
            for method in ['origin64','anchor64','local32']:
                result=eval_case(local,F,t,truth,h,method)
                rows.append(dict(seed=seed,h=h,offset=offset,method=method,**result))
summ=[]
for offset in (1e6,1e9,1e12):
    for method in ['origin64','anchor64','local32']:
        x=[r for r in rows if r['offset']==offset and r['method']==method]
        summ.append(dict(offset=offset,method=method,n=len(x),pass_count=sum(r['passed']for r in x),max_volume_rel=max((r['volume_rel'] for r in x if r['volume_rel']is not None),default=None),max_centroid_voxels=max((r['centroid_voxel_units']for r in x if r['centroid_voxel_units']is not None),default=None),max_inertia_rel=max((r['central_inertia_rel']for r in x if r['central_inertia_rel']is not None),default=None)))
assert all(r['passed']for r in rows if r['method']=='local32')
assert any(not r['passed']for r in rows if r['method']=='anchor64' and r['offset']==1e12)
Path('non-dyadic-controls.json').write_text(json.dumps({'summary':summ,'cases':rows},indent=2,allow_nan=False)+'\n')
print(json.dumps(summ,indent=2))
