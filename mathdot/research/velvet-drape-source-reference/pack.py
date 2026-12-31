"""Pack actual EXR render passes using Blender image loader, validate world-space position/normal and white-Lambert direct scale.
blender -b -t 1 --python-exit-code 1 --python pack.py -- OUT [one_phase]
"""
import bpy,sys,os,json,numpy as np
from pathlib import Path
p=Path(sys.argv[sys.argv.index('--')+1]);m=json.loads((p/'metadata.json').read_text());W,H=m['size']
def read(path):
 im=bpy.data.images.load(str(path),check_existing=False);a=np.empty(W*H*4,np.float32);im.pixels.foreach_get(a);a=a.reshape(H,W,4)[::-1].copy();bpy.data.images.remove(im);return a
def passread(label,name):return read(p/(label+'_'+name+'_0001.exr'))
def unmask(a,coverage):
 # AOVs use zero for noncloth, may be filter-averaged, undo coverage only in partially covered pixels.
 return (a/np.maximum(1e-6,coverage[:,:,None]))*2-1
def unit(v):return v/np.maximum(1e-20,np.linalg.norm(v,axis=-1,keepdims=True))
rows=[sys.argv[sys.argv.index('--')+2]] if len(sys.argv)>sys.argv.index('--')+2 else list(m['photos'])
receipts={}
for name in rows:
    cov=passread(name,'cloth_coverage')[:,:,0];n=unmask(passread(name,'cloth_normal')[:,:,:3],cov);t=unmask(passread(name,'cloth_tangent')[:,:,:3],cov)
    pos=passread(name,'Position')[:,:,:3];z=passread(name,'Depth')[:,:,0];direct=passread(name,'DiffDir')[:,:,:3]
    colors={k:read(p/(name+'_'+k+'.exr'))[:,:,:3] for k in ['pbr','artist','sheen','lambert']}
    ix=(cov>.995);ph=m['photos'][name];M=np.array(ph['camera_world_matrix']);orig=np.array(ph['camera_origin']);axis=-M[:3,2]
    z_expected=(pos-orig)@axis
    # Blender position pass should reproduce known world coords and camera axis Z at interior.
    e=np.abs(z[ix]-z_expected[ix]);valid=np.isfinite(e);dmed=float(np.median(e[valid]));p99=float(np.percentile(e[valid],99))
    if dmed>.005 or p99>.025:raise RuntimeError(f'Unexpected depth/position semantics {name} {dmed} {p99}')
    ln=np.linalg.norm(n[ix],axis=-1);lt=np.linalg.norm(t[ix],axis=-1)
    if np.median(abs(ln-1))>.03 or np.median(abs(lt-1))>.03:raise RuntimeError('AOV normal/tangent decode failed')
    n=unit(n);t=unit(t);dotnt=np.sum(n*t,axis=-1)
    # White Lambert direct pass: ratio to N·L. Exclude occluded and back-facing for intensity calibration.
    L=np.array(ph['light_to_source']);NdotL=np.maximum(0,n@L);ratio=direct/(np.maximum(1e-6,NdotL[:,:,None])*np.array(ph['sun_rgb']))
    sel=ix&(NdotL>.30)&np.isfinite(ratio).all(axis=-1)
    rr=ratio[sel].mean(axis=-1);top=float(np.percentile(rr,85));ifinite=int(np.count_nonzero(np.isfinite(rr)))
    visibility=np.clip(ratio.mean(axis=-1)/max(1e-6,top),0,1)
    rec={'coverage_partial':int(((cov>0)&(cov<.995)).sum()),'coverage_full':int(ix.sum()),'normal_length_median':float(np.median(ln)),'tangent_length_median':float(np.median(lt)),'normal_tangent_absdot_p95':float(np.percentile(abs(dotnt[ix]),95)),'depth_axis_match_median_m':dmed,'depth_axis_match_p99_m':p99,'world_position_bounds_m':[pos[ix].min(axis=0).tolist(),pos[ix].max(axis=0).tolist()],'direct_white_lambert_ratio85':top,'direct_ratio_valid':ifinite,'visibility_mean_proxy':float(np.mean(visibility[sel]))}
    receipts[name]=rec
    np.savez_compressed(p/(name+'-inputs.npz'),coverage=cov.astype(np.float32),normal_world=n.astype(np.float32),tangent_world=t.astype(np.float32),position_world=pos.astype(np.float32),depth=z.astype(np.float32),lambert_direct=direct.astype(np.float32),visibility_proxy=visibility.astype(np.float32),**colors)
    print(name,json.dumps(rec),flush=True)
(p/('pack-receipts-'+rows[0]+'.json' if len(rows)==1 else 'pack-receipts.json')).write_text(json.dumps(receipts,indent=2))
