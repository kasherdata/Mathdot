import sys
from lib import *
B=(slice(200,330),slice(490,580)); O=[]
for a in sys.argv[2:]:
    O.append(np.concatenate([np.asarray(Image.fromarray(tone(exr(f'out/{n}.exr')*(1 if n[:3]=='rc_' else 10))[B]).resize((450,650),0)) for n in a.split(',')],1))
save(np.concatenate(O),sys.argv[1])
