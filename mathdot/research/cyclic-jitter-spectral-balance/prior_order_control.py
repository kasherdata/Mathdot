#!/usr/bin/env python3
"""Independent comparator, previously published Halton16 ordering (review/phase-conditioned-temporal-aa)."""
import json,sys
import numpy as np
from optimize import halton,loss,objective_setup
from scene_test import main
p=halton()[[9,12,15,3,7,8,5,14,6,2,0,10,11,4,1,13]]
print(json.dumps({'train':loss(p,objective_setup()),'holdout':loss(p,objective_setup(921,True))}),flush=True)
main({'prior_reorder':p},sys.argv[1:] or ['wire_static','wire_move','face_static','face_move','checker_move','untracked','leaf','panel'])
