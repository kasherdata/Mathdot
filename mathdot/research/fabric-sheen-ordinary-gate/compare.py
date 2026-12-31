"""Actual Cycles scene inputs; CPU Godot-shaped and existing piece comparisons.
No native GPU; first-pose tuning only, held-out light directions frozen."""
from brdf import *
from pathlib import Path
import hashlib,sys

def load_pose(path,meta,pose):
    a=np.load(path/(pose+'-inputs.npz'))
    m=(a['coverage']>.99)&np.isfinite(a['normal_world']).all(axis=-1)
    q=meta['photos'][pose];g=dots(a['normal_world'][m],np.asarray(q['camera_origin'])-a['position_world'][m],np.asarray(q['light_to_source']),a['tangent_world'][m])
    return dict(pose=pose,mask=m,g=g,vis=a['visibility_proxy'][m],light=np.asarray(q['sun_rgb'])*q['sun_energy'],a=a)
def predict(x,p,kind,table):
    g=p['g'];v=p['vis'];l=p['light'];ambient=np.array([.035,.035,.035])*.18
    if kind=='ordinary':
        b,r,c=godot_parts(g,x[:3],x[3],x[4],x[5],x[6],x[7],v,l,ambient);return b+r+c
    if kind=='piece':
        return mathdot_piece_shade(g,x[:3],x[3:6],x[6],v,l,ambient)
    if kind=='piece_overlay':
        return p['a']['pbr'][p['mask']]+mathdot_piece_nl(g,x[3])[...,None]*x[:3]*l*v[...,None]
    if kind=='charlie_overlay':
        return p['a']['pbr'][p['mask']]+charlie_nl(g['nl'],g['nv'],g['nh'],x[3])[...,None]*x[:3]*l*v[...,None]
    if kind=='charlie':
        return charlie_shade(g,x[:3],x[3],x[4],x[5],x[6:9],x[9],table,v,l,ambient)
    raise ValueError(kind)
def run(path,images=False):
    meta=json.loads((path/'metadata.json').read_text())
    poses=[q for q in ['front_left','opposite','grazing'] if (path/(q+'-inputs.npz')).exists()]
    ps=[load_pose(path,meta,p) for p in poses];p=ps[0];table=SheenTable()
    # Fixed calibration to actual source energy and common small ambient. Strong artist
    # fitted ordinary direct and actual PBR stand separately (no per-pose tuning).
    controls={
      'ordinary':([.135,.013,.023,.66,.4183,.1,.03,.5],[0,0,0,.08,0,-.9,0,0],[1,1,1,1,1,.9,1,1]),
      'piece':([.135,.013,.023,.1,.015,.02,.45],[0,0,0,0,0,0,.2],[1,1,1,.5,.5,.5,1]),
      'piece_overlay':([.08,.01,.015,.45],[0,0,0,.2],[.5,.5,.5,1]),
      'charlie_overlay':([.08,.01,.015,.45],[0,0,0,.30],[.5,.5,.5,1]),
      'charlie':([.135,.013,.023,.66,.4183,.1,.08,.01,.015,.45],[0,0,0,.08,0,-.9,0,0,0,.30],[1,1,1,1,1,.9,.5,.5,.5,1])
    }
    rng=np.random.default_rng(123);idx=np.sort(rng.choice(len(p['vis']),min(5000,len(p['vis'])),replace=False))
    target=p['a']['sheen'][p['mask']]
    fitted={}
    for kind,(x,lo,hi) in controls.items():
        def f(q):return (tone(predict(q,p,kind,table))[idx]-tone(target)[idx]).ravel()
        result=least_squares(f,x,bounds=(lo,hi),max_nfev=50,ftol=1e-8)
        fitted[kind]=result.x
    out={'fitted_front_only':{k:v.tolist() for k,v in fitted.items()},'poses':[]}
    for p in ps:
        a=p['a'];m=p['mask'];ref=a['sheen'];full={'actual_pbr':a['pbr'],'actual_artist':a['artist']}
        for k,x in fitted.items():
            frame=a['pbr'].copy();frame[m]=predict(x,p,k,table);full[k]=frame
        row={'pose':p['pose'],'input_sha256':hashlib.sha256((path/(p['pose']+'-inputs.npz')).read_bytes()).hexdigest(),'mask_pixels':int(m.sum()),'models':{}}
        for k,frame in full.items():
            d=np.max(np.abs(tone(frame)-tone(ref)),axis=-1)
            row['models'][k]={'full_rms':metrics(frame,ref)[0],'cloth_rms_worst1':metrics(frame,ref,m),'fraction_cloth_max_tone_delta_gt_.03':float(np.mean(d[m]>.03))}
        out['poses'].append(row)
    return out
if __name__=='__main__':print(json.dumps(run(Path(sys.argv[1])),indent=2))
