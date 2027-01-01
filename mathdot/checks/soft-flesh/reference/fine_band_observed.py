"""Audit native Stage1 neutral displayed cage placement and all-frame motion.
Not a substitute for explicit internal moving_points/hold diagnostics.
Pass the exact original artifact zip; read only neutral four cases.
"""
import gzip,hashlib,json,sys,zipfile
from pathlib import Path
import numpy as np
EXPECTED='f31a80c38b0465876312acca549fe24d1d277bf56aeaab973f3458eed30c07cd'
def analyze(archive):
    with open(archive,'rb') as f:
        actual=hashlib.file_digest(f,'sha256').hexdigest()
    if actual!=EXPECTED: raise ValueError('unexpected artifact hash')
    out={'artifact_sha256':actual,'scope':'Observed native displayed points, not internal hold / moving count; exact nonzero motion over all captured frames.'}
    with zipfile.ZipFile(archive) as z:
        for name in ('front_press','side_press','front-press-fine','side-press-fine'):
            p='stage1/neutral/'+name+'/'
            m=json.loads(z.read(p+'manifest.json'))
            a=np.frombuffer(z.read(p+'cage_points.f32'),dtype='<f4').reshape(-1,3)
            v=np.frombuffer(gzip.decompress(z.read(p+'moves.f32.gz')),dtype='<f4').reshape(-1,len(a),3)
            assert m['complete'] and not m['failures'] and len(v)==m['frames'] and np.isfinite(a).all() and np.isfinite(v).all()
            maxv=np.max(np.abs(v),axis=(0,2))
            last=int(np.flatnonzero(maxv>0)[-1]); d=m['fine'] or m['cell']
            one={'cell_m':d,'point_count':len(a),'frames':len(v),'observed_nonzero_count':int(np.count_nonzero(maxv)),'last_nonzero_point':last,'all_earlier_points_nonzero':bool(np.all(maxv[:last+1]>0)), 'recipe_disks':[]}
            for c in m['centers_x']:
                radial2=(a[:,0]-c)**2+a[:,1]**2
                disk=radial2<=(m['radius']-.5*d)**2
                band=(a[:,2]>=-d*1e-6)&(a[:,2]<=.5*d)
                ids=np.flatnonzero(disk&band)
                active=disk&(maxv>0)&(a[:,2]>=0)
                one['recipe_disks'].append({'center_x_m':c,'half_band_m':.5*d,'geometric_qualifiers':len(ids),'minimum_id':int(ids.min()),'maximum_id':int(ids.max()),'nonzero_observed':int(np.count_nonzero(maxv[ids])),'peak_component_m':float(maxv[ids].max()),'observed_moving_min_z_m':float(a[active,2].min())})
            out[name]=one
    return out
if __name__=='__main__':
    print(json.dumps(analyze(Path(sys.argv[1])),indent=2,allow_nan=False))
