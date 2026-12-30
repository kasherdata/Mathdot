import argparse,base64,hashlib,json,sys
import numpy as np
from study import table
p=argparse.ArgumentParser()
p.add_argument('--size',type=int,choices=[17,33,65,129],default=33)
p.add_argument('--mode',choices=['direct','hermite'],default='direct')
p.add_argument('--storage',choices=['half','float'],default='half')
p.add_argument('--output',help='Optional output path for raw little-endian RGBA pixels. Without: display JSON with base64.')
a=p.parse_args();n=a.size
d=table(n,n);u=np.linspace(0,1,n)
if a.mode=='hermite':
    t=d.copy()
    t[:,:,1]-=u[None,:]
    t[:,:,2]=np.sin(d[:,:,2]);t[:,:,3]=np.cos(d[:,:,2])
    d=t
dtype='<f2' if a.storage=='half' else '<f4'
raw=d.astype(dtype).tobytes(order='C')
meta=dict(width=n,height=n,mode=a.mode,storage=a.storage,alpha_range_rad=[0,1.5],data_order='x=height coordinate, y=abs tip angle, RGBA little endian, row-major',max_abs_curvature=float(abs(d[:,:,3]).max()) if a.mode=='direct' else None,sha256=hashlib.sha256(raw).hexdigest())
if a.output:
    from pathlib import Path
    Path(a.output).write_bytes(raw);print(json.dumps(meta))
else:
    meta['base64']=base64.b64encode(raw).decode();print(json.dumps(meta))
