import sys,json,numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation
from pathlib import Path
root=Path(sys.argv[1])
for i in range(3):
 ref=np.array(Image.open(root/f'view{i}.ref.ppm'),float)/255
 m=np.array(Image.open(root/f'micro{i}.pgm'))>0;h=binary_dilation(m,iterations=1)
 for k in ['normal','macro_boolean','macro_normal','pom64','mesh0','mesh1','mesh2']:
  q=np.array(Image.open(root/f'view{i}.{k}.ppm'),float)/255;d=np.mean((q-ref)**2,axis=2)
  print(json.dumps(dict(view=i,method=k,micro_visible_pixels=int(m.sum()),one_pixel_halo=int(h.sum()),display_srgb_rms=float(np.sqrt(d[m].mean())),halo_srgb_rms=float(np.sqrt(d[h].mean())))))
