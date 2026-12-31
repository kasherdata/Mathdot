#!/usr/bin/env python3
"""Long stationary convergence and mirrored projection orientation control."""
import json,numpy as np
import scene_test as s
s.T=256
# Identity reproject exact algebra for static scenes; all their vx,vy are zero.
s.reproj=lambda hist,x,y:hist
def stationary_ref(name):
    r=s.sample_ref(name,0,24)
    return np.repeat(r[None],s.T,axis=0)
s.make_ref=stationary_ref
with open('sequences.json') as f:seq=json.load(f)
base={k:np.array(seq[k]['points']) for k in ['halton0','halton_shifted','sobol_scr','rank_sobol','optimized']}
for name in ['linear','wire_static','face_static']:
    ref=s.make_ref(name)
    out={}
    for k,p in base.items():
        for sign in [1,-1]:
            pp=p*np.array([1,sign])
            out[k+':'+str(sign)]=s.run(name,pp,ref,7,False)
    print(json.dumps({'scene':name,'results':out}),flush=True)
