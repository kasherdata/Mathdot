"""Compare existing Stage2A raw observed outputs across two native runs.
No source simulation tags; exact observations are not proof input parity.
"""
import gzip,hashlib,json,sys,zipfile
from pathlib import Path
import numpy as np
EXPECTED=('79f48b95855d53ac0cd734e0afce6b4e7a80c11358472bcd5cb90011f913a243','f6b579aba4c5a029e74dde701ac29dde8b4cf2900d745f1c0d47f36082f1a2da')
def check_file(p,want):
    with open(p,'rb') as f: got=hashlib.file_digest(f,'sha256').hexdigest()
    if got!=want:raise ValueError('wrong archive')
def read(z,path):
    m=json.loads(z.read(path+'/manifest.json')); assert m['complete'] and not m['failures']
    rest=z.read(path+'/cage_points.f32')
    data=gzip.decompress(z.read(path+'/moves.f32.gz'))
    v=np.frombuffer(data,'<f4').reshape(m['frames'],m['cage_count'],3)
    assert np.isfinite(v).all()
    return rest,v
def compare(x,y):
    rx,x=x; ry,y=y
    assert rx==ry and x.shape==y.shape
    delta=x.astype(np.float64)-y.astype(np.float64)
    k=np.unravel_index(np.abs(delta).argmax(),delta.shape)
    return {'exact':bool(np.array_equal(x,y)),'exact_observed_frames':int(np.sum(np.all(x==y,axis=(1,2)))),'frames':len(x),'max_component_m':float(np.abs(delta).max()),'rms_m':float(np.sqrt(np.mean(delta**2))), 'max_location':[int(v) for v in k], 'a_component':float(x[k]),'b_component':float(y[k])}
def main(a,b):
    check_file(a,EXPECTED[0]);check_file(b,EXPECTED[1])
    out={'scope':'Unmatched observed timestamps; no actual origin tag or input identity. Exact or differing observations only.','archive_sha256':EXPECTED,'zero':{},'optin':{},'older_numeric':{}}
    with zipfile.ZipFile(a) as za,zipfile.ZipFile(b) as zb:
        for name in ('standing','lean75','inverted','front_press','side_press','sudden_stop'):
            ca,la,cb,lb=[read(z,'stage2a/'+mode+'/zero/'+name) for z,mode in ((za,'candidate'),(za,'legacy'),(zb,'candidate'),(zb,'legacy'))]
            out['zero'][name]={k:compare(v,w) for k,v,w in [('first_cross_build',ca,la),('second_cross_build',cb,lb),('candidate_cross_run',ca,cb),('legacy_cross_run',la,lb),('candidate1_legacy2',ca,lb),('legacy1_candidate2',la,cb)]}
        for name in ('standing','lean75','inverted','front_press','side_press','sudden_stop','facing-down-large','cylinders'):
            # not every test has the same run label; skip absent explicitly.
            p='stage2a/candidate/optin/'+name
            if p+'/manifest.json' in za.namelist() and p+'/manifest.json' in zb.namelist():
                out['optin'][name]=compare(read(za,p),read(zb,p))
        for mode in ('candidate','legacy'):
            for name in ('stomp','shake','squeezed-forearm','ball','lean-fast-gesture'):
                p='stage2a/'+mode+'/legacy/'+name+'/metrics.json'
                if p not in za.namelist() or p not in zb.namelist():continue
                x=json.loads(za.read(p));y=json.loads(zb.read(p))
                # Retain only available metrics; earlier raw legacy data intentionally not archived.
                out['older_numeric'][mode+'/'+name]={'exact_json':x==y}
    return out
if __name__=='__main__':print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2])),indent=2,allow_nan=False))
