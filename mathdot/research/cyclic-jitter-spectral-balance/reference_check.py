#!/usr/bin/env python3
"""Independent supersample convergence check; no fitting to reference."""
import json
import numpy as np
from scene_test import sample_ref,tm
for n in ['linear','wire_static','wire_move','face_static','face_move','checker_move','leaf','panel','untracked']:
    out=[]
    for t in [9,31]:
        a=tm(sample_ref(n,t,12));b=tm(sample_ref(n,t,24));c=tm(sample_ref(n,t,48))
        out.append([float(np.sqrt(np.mean((a-c)**2))),float(np.sqrt(np.mean((b-c)**2)))])
    print(json.dumps({'scene':n,'reference_12_48_and_24_48':out}),flush=True)
