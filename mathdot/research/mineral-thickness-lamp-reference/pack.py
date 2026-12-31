"""Pack actual mineral fixture data, verify known front plane and thickness from AOV.
blender -b -t 1 --python-exit-code 1 --python pack.py -- OUT
"""
import bpy,numpy as np,sys,json
from pathlib import Path
p=Path(sys.argv[sys.argv.index('--')+1]);m=json.loads((p/'metadata.json').read_text());W,H=m['resolution']
def read(path):
 im=bpy.data.images.load(str(path),check_existing=False);a=np.empty(H*W*4,np.float32);im.pixels.foreach_get(a);a=a.reshape(H,W,4)[::-1].copy();bpy.data.images.remove(im);return a
def rd(label,kind):return read(p/(label+'_'+kind+'_0001.exr'))
receipts={}
for label,ph in m['photos'].items():
 cov=rd(label,'slab_coverage')[:,:,0];th=rd(label,'slab_thickness_mm')[:,:,0]/np.maximum(cov,1e-8)
 pos=rd(label,'Position')[:,:,:3];normal=rd(label,'Normal')[:,:,:3];depth=rd(label,'Depth')[:,:,0]
 ix=(cov>.995)&(np.abs(pos[:,:,1])<.00001)
 matid=np.argmin(np.abs(th[...,None]-np.array(m['thick_mm'])),axis=-1)
 err=np.abs(th-np.array(m['thick_mm'])[matid])
 if np.max(err[ix])>.03:raise RuntimeError('unexpected thickness AOV')
 M=np.array(ph['camera_world_matrix']);orig=np.array(ph['camera_origin']);expected=(pos-orig)@(-M[:3,2]);e=abs(depth-expected)
 if np.percentile(e[ix],99)>.00002:raise RuntimeError('unexpected position and depth convention')
 nmed=np.median(normal[ix],axis=0)
 if np.linalg.norm(nmed-np.array([0,-1,0]))>.005:raise RuntimeError('unexpected world normal convention '+str(nmed))
 # known planar central direct path only, away from ends/edges and frames.
 L=np.array(ph['light_to_source']);path=np.full_like(th,np.nan)
 # trace from sample front y=0 into slab only for rear rays; exact intersection with constant thickness plane.
 if L[1]>0:
   path=th*.001/L[1]
   far=pos+path[...,None]*L
   c=np.array(m['pane_centers_x_m'])[matid];w=m['pane_width_m'];h=m['pane_height_m'];zc=m['pane_z_center_m']
   valid=ix & (abs(pos[:,:,0]-c)<w*.5-.002) & (abs(far[:,:,0]-c)<w*.5-.002) & (abs(pos[:,:,2]-zc)<h*.5-.002) & (abs(far[:,:,2]-zc)<h*.5-.002)
   path[~valid]=np.nan
 else:valid=np.zeros_like(ix)
 colors={k:read(p/(label+'_'+k+'.exr'))[:,:,:3] for k in ['pbr','sss','sheet','bulk']}
 rec={'coverage_full':int(np.sum(cov>.995)),'front_plane_valid':int(np.sum(ix)),'thickness_max_error_mm':float(np.max(err[ix])),'depth_axial_p99_error_m':float(np.percentile(e[ix],99)),'normal_world_median':nmed.tolist(),'central_rear_path_valid':int(np.sum(valid))}
 for t in m['thick_mm']:
   a=ix&(np.abs(th-t)<.03)
   rec[f'pane_{t}_mean_linear_rgb']={k:np.mean(c[a],axis=0).tolist() for k,c in colors.items()}
 receipts[label]=rec;print(label,json.dumps(rec),flush=True)
 np.savez_compressed(p/(label+'-inputs.npz'),coverage=cov.astype(np.float32),thickness_mm=th.astype(np.float32),position_world=pos.astype(np.float32),normal_world=normal.astype(np.float32),depth=depth.astype(np.float32),valid_front=ix,known_rear_path_m=path.astype(np.float32),**colors)
(p/'pack-receipts.json').write_text(json.dumps(receipts,indent=2))
