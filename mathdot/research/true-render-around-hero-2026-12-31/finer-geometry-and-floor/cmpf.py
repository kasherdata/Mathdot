import sys
from sheet2 import *
import numpy as np
# crop inside 960x648 window (480,216) : columns 680-1240, rows 300-790
cw=(slice(84,574),slice(200,760)); cf=(slice(300,790),slice(680,1240))
W=np.array([.21,.72,.07])
R=exr('out/cyc2_hall.exr')[cf]; tR=tone(R,1.4)
reg={'lamp':(slice(290,480),slice(60,240)),'ball':(slice(370,490),slice(390,520))}
def hf(a): # glint energy: luminance above a 9px box blur
    from scipy.ndimage import uniform_filter
    l=(a@W).clip(0,2); return np.maximum(l-uniform_filter(l,9),0)
cells=[('Cycles',tR)]
for k in sys.argv[2:]:
    a=exr(f'out/{k}.exr')[cw]*10; t=tone(a,1.4); d=np.abs(t.astype(int)-tR).max(-1)
    print('%-9s all %.2f'%(k,(d>20).mean()*100),*['%s diff %.1f lum %.2f glint %.2f'%(n,(d[s]>20).mean()*100,(a[s]@W).clip(0,2).sum()/(R[s]@W).clip(0,2).sum(),hf(a)[s].sum()/hf(R)[s].sum()) for n,s in reg.items()],sep=' | ')
    cells.append((k,t))
sheet([cells[i:i+3] for i in range(0,len(cells),3)] ,sys.argv[1])
