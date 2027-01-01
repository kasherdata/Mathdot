"""Actual Stage2A neutral displayed cage, including compressed readbacks.
No physical detachment inference from initial soft-layer recipe footprint.
"""
import argparse,gzip,json,math
from pathlib import Path
import numpy as np

def open_raw(folder,name):
    p=folder/name
    if p.is_file():return p.open('rb')
    p=folder/(name+'.gz')
    if p.is_file():return gzip.open(p,'rb')
    raise FileNotFoundError(name)

def rest(folder,m):
    with open_raw(folder,'cage_points.f32') as f:b=f.read()
    p=np.frombuffer(b,'<f4').reshape(-1,3)
    if p.shape!=(m['cage_count'],3) or not np.isfinite(p).all():raise ValueError('invalid cage rest')
    return p.astype(np.float64)

def analyze(folder,baseline=None):
    m=json.loads((folder/'manifest.json').read_text())
    pre=json.loads((folder/'stage2_preflight.json').read_text())
    if not m['complete'] or m['failures'] or pre['failures']:raise ValueError('incomplete native fixture')
    ids=np.asarray(pre['glide_indices'],dtype=np.int64)
    p=rest(folder,m)
    if not len(ids):return {'selected_points':0,'expect':pre['expect']}
    if len(set(ids.tolist()))!=len(ids) or np.min(ids)<0 or np.max(ids)>=len(p):raise ValueError('bad indices')
    selected=p[ids];centers=np.asarray(m['centers_x'])
    # assign initial recipe uniquely; no implication of actual support domain
    radial=np.hypot(selected[:,0,None]-centers,selected[:,1,None])
    owner=np.argmin(radial,axis=1);r0=radial[np.arange(len(ids)),owner];R=m['radius']
    radius_tolerance=1e-6
    if np.any(np.sum(radial<=R+radius_tolerance,axis=1)!=1):raise ValueError('ambiguous or outside initial recipe')
    base_handle=None
    if baseline is not None:
        bm=json.loads((baseline/'manifest.json').read_text())
        if bm['frames']==m['frames'] and np.array_equal(rest(baseline,bm),p):base_handle=open_raw(baseline,'moves.f32')
    peak={'normal_delta_abs_m':0.,'tangent_delta_m':0.,'init_footprint_exit_points':0,'max_init_recipe_excess_m':0.,'point_frames_beyond_initial_recipe':0,'max_inner_plane_crossing_m':0.}
    if base_handle:peak.update(baseline_normal_delta_abs_m=0.,baseline_tangent_delta_m=0.,baseline_max_init_recipe_excess_m=0.)
    keys={0,round(1*m['fps']),round(2.8*m['fps']),round(3.12*m['fps']),m['frames']-1};keyframes=[];ever=np.zeros(len(ids),bool)
    def arr(f):
        b=f.read(m['cage_count']*12)
        if len(b)!=m['cage_count']*12:raise ValueError('incomplete raw frame')
        v=np.frombuffer(b,'<f4').reshape(-1,3)[ids].astype(np.float64)
        if not np.isfinite(v).all():raise ValueError('nonfinite selected move')
        return v
    with open_raw(folder,'moves.f32') as f:
        for k in range(m['frames']):
            v=arr(f);q=selected+v;rad=np.hypot(q[:,0]-centers[owner],q[:,1]);excess=np.maximum(rad-R,0.);out=excess>radius_tolerance
            ever |=out
            z=np.abs(v[:,2]);xy=np.linalg.norm(v[:,:2],axis=1)
            peak['normal_delta_abs_m']=max(peak['normal_delta_abs_m'],float(z.max()))
            peak['tangent_delta_m']=max(peak['tangent_delta_m'],float(xy.max()))
            peak['max_init_recipe_excess_m']=max(peak['max_init_recipe_excess_m'],float(excess.max()))
            peak['point_frames_beyond_initial_recipe']+=int(out.sum())
            peak['max_inner_plane_crossing_m']=max(peak['max_inner_plane_crossing_m'],float(np.maximum(-q[:,2],0.).max()))
            if base_handle:
                b=arr(base_handle);brad=np.hypot(selected[:,0]+b[:,0]-centers[owner],selected[:,1]+b[:,1])
                peak['baseline_normal_delta_abs_m']=max(peak['baseline_normal_delta_abs_m'],float(np.abs(b[:,2]).max()))
                peak['baseline_tangent_delta_m']=max(peak['baseline_tangent_delta_m'],float(np.linalg.norm(b[:,:2],axis=1).max()))
                peak['baseline_max_init_recipe_excess_m']=max(peak['baseline_max_init_recipe_excess_m'],float(np.maximum(brad-R,0.).max()))
            if k in keys:keyframes.append({'frame':k,'observed_time':k/m['fps'],'normal_rms_m':float(np.sqrt(np.mean(v[:,2]**2))),'tangent_rms_m':float(np.sqrt(np.mean(xy**2))),'beyond_initial_recipe':int(out.sum())})
        if f.read(1):raise ValueError('extra raw frames')
    if base_handle:
        if base_handle.read(1):raise ValueError('extra baseline frames')
        base_handle.close()
    peak['init_footprint_exit_points']=int(ever.sum())
    return {'scope':'native observed display cage, selected points only; original recipe is initial soft layer, not actual rigid support extent; plane-crossing is proxy not continuum reconstruction','selected_points':len(ids),'frames':m['frames'],'initial_selected_min_z_m':float(selected[:,2].min()),'initial_selected_max_z_m':float(selected[:,2].max()),'initial_max_radius_m':float(r0.max()),'peaks':peak,'keyframes':keyframes}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);a=p.parse_args();out={}
    for d in sorted((a.root/'candidate'/'optin').glob('*')):
        if not (d/'manifest.json').is_file():continue
        m=json.loads((d/'manifest.json').read_text());b=a.root/'candidate'/'zero'/m['scenario'];out[d.name]=analyze(d,b if (b/'manifest.json').is_file() else None)
    print(json.dumps(out,indent=2,allow_nan=False))
