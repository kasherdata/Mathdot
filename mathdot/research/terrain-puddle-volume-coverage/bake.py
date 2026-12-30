import argparse,json
import numpy as np
from study import Reservoir,comps
from exact_table import table_exact
p=argparse.ArgumentParser(description='Single authored planar reservoir; local-meter heights, actual visual grid diagonal.')
p.add_argument('height_npy',help='2D local-meter heights (no NaN holes), rows z, columns x')
p.add_argument('--width',type=float,required=True)
p.add_argument('--height',type=float,required=True)
p.add_argument('--diagonal',choices=['backslash','slash'],required=True,help='Top-left to bottom-right or top-right to bottom-left in visual mesh')
p.add_argument('--output')
a=p.parse_args();z=np.load(a.height_npy,allow_pickle=False).astype(np.float64)
if z.ndim!=2 or min(z.shape)<2 or not np.isfinite(z).all() or a.width<=0 or a.height<=0:raise SystemExit('Refused: invalid/unsupported geometry')
if a.diagonal=='slash':z=z[:,::-1].copy()
r=Reservoir(z,a.width,a.height)
if r.cap<=0:raise SystemExit('Refused: no retained volume')
t,right=table_exact(r);levels=t[:,0];q=np.unique(np.r_[levels,(levels[:-1]+levels[1:])/2]);q=q[(q>r.low)&(q<=r.spill)]
for H in q:
    c,b,_=comps(z,float(H))
    if c!=1 or b:raise SystemExit(f'Refused: multiple/open wet components at level {H}; author separate basin or proper routing')
payload=dict(minimum=r.low,declared_boundary_spill=r.spill,capacity_m3=r.cap,width_m=a.width,height_m=a.height,diagonal=a.diagonal,storage='float64 local elev/volume/projected area',columns=['water_level_m','volume_m3','area_left_m2','area_right_m2'],table=np.c_[t,right].tolist(),validated_component_stages=len(q))
s=json.dumps(payload)
if a.output:
  from pathlib import Path
  Path(a.output).write_text(s)
else:print(s)
