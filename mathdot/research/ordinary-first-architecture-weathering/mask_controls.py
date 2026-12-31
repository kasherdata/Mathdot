"""Resolution and zero-authored-lip controls; read-only, no output files."""
import json,numpy as np
from facade_mask import field
for n in [128,256,512,1024]:
    for q in [0,.08]:
        f=field(n,return_fraction=q);print(json.dumps(f['receipt']))
a=field(512);b=field(1024);c=field(512,0)
m=(b['solid'].reshape(512,2,512,2).sum((1,3))==4)&a['solid']
for k in ['mask','flow','damp','shelter']:
    v=b[k].reshape(512,2,512,2).mean((1,3))
    print(k,'rescale rms',np.sqrt(np.mean((a[k][m]-v[m])**2)), 'return rms',np.sqrt(np.mean((a[k][m]-c[k][m])**2)), 'max return',np.max(abs(a[k][m]-c[k][m])))
