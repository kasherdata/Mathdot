import sys
from lib import *
from PIL import ImageDraw
rows=[]
for k in 'dl':
    row=[]
    for n in sys.argv[2:]:
        p=f'out/rc_{k}{n[1]}.exr' if n in('c1','c0','c2') else f'out/r{k}_{n}.exr'
        try: x=exr(p)*(1 if n in('c1','c0','c2') else 10)
        except Exception: x=np.zeros((540,960,3))
        im=Image.fromarray(tone(x)[60:500,250:680]); ImageDraw.Draw(im).text((5,5),n,fill='white'); row.append(np.array(im))
    rows.append(np.concatenate(row,1))
save(np.concatenate(rows),sys.argv[1])
