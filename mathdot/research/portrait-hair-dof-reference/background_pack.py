import bpy,numpy as np,sys
from pathlib import Path
p=Path(sys.argv[sys.argv.index('--')+1]);im=bpy.data.images.load(str(p/'background_aperture_strong.exr'));a=np.empty(640*480*4,np.float32);im.pixels.foreach_get(a);a=a.reshape(480,640,4)[::-1].copy();print('BG ALPHA MIN MAX',float(a[:,:,3].min()),float(a[:,:,3].max()));np.save(p/'background_aperture_strong.npy',a[:,:,:3])
