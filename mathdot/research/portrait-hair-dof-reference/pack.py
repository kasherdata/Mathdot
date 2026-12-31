"""Run in Blender to produce a NumPy pack of actual EXR outputs, with depth convention audit.
blender -b -t 1 --python-exit-code 1 --python pack.py -- OUT
"""
import bpy,sys,os,json,numpy as np
from pathlib import Path
p=Path(sys.argv[sys.argv.index('--')+1]);m=json.loads((p/'metadata.json').read_text());W,H=m['resolution']
def pixels(path):
    im=bpy.data.images.load(str(path),check_existing=False);a=np.empty(W*H*4,np.float32);im.pixels.foreach_get(a);a=a.reshape(H,W,4)[::-1].copy();bpy.data.images.remove(im);return a
def depth(name):return pixels(p/(name+'_depth_0001.exr'))[:,:,0]
a={n:pixels(p/(n+'.exr')) for n in ['pinhole','subject','background','aperture_moderate','aperture_strong']}
z={n:depth(n) for n in ['pinhole','subject','background']}
# At perimeter of background-only frame, analytical intersection with near wall face (world y=2.01).
rot=np.array(m['camera_world_matrix'])[:3,:3];orig=np.array(m['camera_origin'])
f=m['lens_mm'];sensor=m['sensor_height_mm'];yy,xx=np.meshgrid(np.arange(H),np.arange(W),indexing='ij')
dx=((xx+.5)-W/2)*sensor/(H*f);dy=(H/2-(yy+.5))*sensor/(H*f);v=np.stack((dx,dy,-np.ones_like(dx)),axis=-1);ray=v@rot.T
lenray=np.linalg.norm(v,axis=-1);dist_axis=(2.01-orig[1])/ray[:,:,1];dist_ray=dist_axis*lenray
corner=(xx<40)|(xx>W-41)|(yy<25)|(yy>H-26)
err_axis=np.abs(z['background']-dist_axis);err_ray=np.abs(z['background']-dist_ray)
# Background props sometimes cover the perimeter; use closest-match count not raw average.
sa=np.sum((err_axis<.005)&corner);sr=np.sum((err_ray<.005)&corner)
if max(sa,sr)<1000 or max(sa,sr)<2*min(sa,sr):raise RuntimeError(f'Cannot establish depth semantics {sa} {sr}')
convention='axis' if sa>sr else 'ray';print('DEPTH_CONVENTION',convention,'corner matches',int(sa),int(sr))
if convention=='ray':
    z={k:val/lenray for k,val in z.items()}
# File RGB stored premultiplied or straight? Blender loaded EXR alpha mode PREMUL by default; explicitly inspect edge:
sub=a['subject'];alpha=sub[:,:,3];print('PARTIAL_ALPHA',int(((alpha>0)&(alpha<1)).sum()),'ALPHA_RANGE',float(alpha.min()),float(alpha.max()))
# Verify composition in both conventions at partially transparent silhouette (only approximate because secondary transport differs).
bg=a['background'][:,:,:3];full=a['pinhole'][:,:,:3];partial=(alpha>0.02)&(alpha<.98)
p1=sub[:,:,:3]+(1-alpha[:,:,None])*bg;p2=sub[:,:,:3]*alpha[:,:,None]+(1-alpha[:,:,None])*bg
e1=np.sqrt(np.mean((p1[partial]-full[partial])**2));e2=np.sqrt(np.mean((p2[partial]-full[partial])**2))
print('ALPHA_COMPOSITE_RMS',float(e1),float(e2))
alpha_mode='premultiplied' if e1<e2 else 'straight'
# provide both raw and explicitly premultiplied RGB; composition test is heuristic, not exact due changed inter-reflections.
premul=sub.copy()
if alpha_mode=='straight':premul[:,:,:3]*=alpha[:,:,None]
np.savez_compressed(p/'inputs.npz',pinhole=full.astype(np.float32),depth=z['pinhole'].astype(np.float32),
    reference_moderate=a['aperture_moderate'][:,:,:3].astype(np.float32),reference_strong=a['aperture_strong'][:,:,:3].astype(np.float32),
    subject=premul.astype(np.float32),background=bg.astype(np.float32),background_depth=z['background'].astype(np.float32),subject_depth=z['subject'].astype(np.float32))
m['depth_convention_raw']=convention;m['depth_corner_axis_matches']=int(sa);m['depth_corner_ray_matches']=int(sr)
m['source_alpha_inferred']=alpha_mode;m['packed_subject_alpha']='premultiplied (empirical composition inference)';m['packed_depth']='positive optical-axis meters, first-hit unfiltered; no pixel-coverage averaged depth';m['partial_alpha_count']=int(((alpha>0)&(alpha<1)).sum());m['partial_composite_rms']={'premul':float(e1),'straight':float(e2)}
(p/'pack_metadata.json').write_text(json.dumps(m,indent=2));print(json.dumps(m),flush=True)
