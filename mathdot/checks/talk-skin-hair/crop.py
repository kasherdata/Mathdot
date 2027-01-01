import sys; sys.path.insert(0,'/tmp/w')
from lib import *
x0,y0,x1,y1=495,205,545,280
def c(n):
    m=1 if n[:3]=='rc_' else 2
    return np.asarray(Image.fromarray(tone(exr(f'/tmp/w/out/{n}.exr')*(1 if m==1 else 10))[y0*m:y1*m,x0*m:x1*m]).resize((500,750),0))
save(np.concatenate([np.concatenate([c(x) for x in r.split(',')],1) for r in sys.argv[2:]]),sys.argv[1])
