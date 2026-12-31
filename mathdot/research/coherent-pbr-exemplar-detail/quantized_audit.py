from pathlib import Path
import json,numpy as np
from PIL import Image
from synth import src_load,srgb_decode,down
root=Path(__file__).parent;meta=json.loads((root/'sources.json').read_text());out={}
for a,m in meta.items():
 F,_=src_load(a,m);ref=F[1408:1664,1408:1664];lo=down(ref,4);out[a]={}
 for name in ['reference','conditioned_multiscale','integrable_residual']:
  p=root/'results'/a/name;al=srgb_decode(np.asarray(Image.open(p/'albedo.png'),float)/255)
  xy=np.asarray(Image.open(p/'normal-gl.png'),float)[:,:,:2]/127.5-1.;rawz=1-np.sum(xy**2,axis=-1);z=np.sqrt(np.maximum(0,rawz));s=np.stack((-xy[:,:,0]/np.maximum(.05,z),xy[:,:,1]/np.maximum(.05,z)),-1)
  rough=np.asarray(Image.open(p/'roughness.png'),float)[...,None]/255.;f=np.concatenate((al,s,rough),-1);d=down(f)-lo
  out[a][name]={'max_abs_coarse_by_channel':np.max(np.abs(d),axis=(0,1)).tolist(),'rms_coarse_by_channel':np.sqrt(np.mean(d*d,axis=(0,1))).tolist(),'normal_xy_outside_disk_count':int(np.count_nonzero(rawz<0)),'normal_reconstructed_z_below_point05_count':int(np.count_nonzero(z<.05))}
(root/'quantized-coarse-audit.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
