"""Diagnose observed frame alignment, never waive exact zero-mode parity."""
import gzip,hashlib,json
from pathlib import Path
import numpy as np
import sys
def load(path):
    m=json.loads((path/'manifest.json').read_text()); n=m['cage_count']; f=m['frames']
    rest=(path/'cage_points.f32').read_bytes()
    with gzip.open(path/'moves.f32.gz','rb') as raw:
        data=raw.read()
    v=np.frombuffer(data,dtype='<f4').reshape(f,n,3)
    assert np.isfinite(v).all()
    hashes=[hashlib.sha256(row.tobytes()).digest() for row in v]
    return rest,v.astype(np.float64),hashes
def compare(a,b):
    ra,x,hx=load(a); rb,y,hy=load(b)
    assert ra==rb and x.shape==y.shape
    n=len(x)
    best=[]; exact=[]; deltas=[]
    for i in range(n):
        windows=list(range(max(0,i-6),min(n,i+7)))
        metrics=[float(np.sqrt(np.mean((x[i]-y[j])**2))) for j in windows]
        k=min(range(len(metrics)),key=lambda k: metrics[k])
        best.append(metrics[k]); deltas.append(windows[k]-i)
        exact.append(any(hx[i]==hy[j] for j in windows))
    return {'frames':n,'exact_same_observed_index':sum(a==b for a,b in zip(hx,hy)),
            'exact_in_plusminus6_frames':sum(exact),
            'best_local_rms_peak_m':max(best),'best_local_rms_median_m':float(np.median(best)),
            'loaded_frame_local_best_rms_m':best[168] if n>168 else None,
            'loaded_frame_local_best_offset':deltas[168] if n>168 else None,
            'offset_counts':{str(k):deltas.count(k) for k in sorted(set(deltas))},
            'candidate_peak_displacement_m':float(np.max(np.linalg.norm(x,axis=2))),
            'legacy_peak_displacement_m':float(np.max(np.linalg.norm(y,axis=2)))}
if __name__=='__main__':
    p=Path(sys.argv[1]); names=['lean75','sudden_stop'];out={}
    for name in names:out[name]=compare(p/'candidate'/'zero'/name,p/'legacy'/'zero'/name)
    out['candidate_repeat_lean75']=compare(p/'candidate'/'zero'/'lean75',p/'candidate'/'zero-repeat'/'lean75')
    print(json.dumps(out,indent=2,allow_nan=False))
