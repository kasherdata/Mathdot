import sys
from lib import *
n=sys.argv[2:]; I=[]
for q in n:
    q,*ex=q.split(':'); x=exr('/tmp/w/out/'+q+'.exr'); I.append(tone(x*(1 if q.startswith('c') else 10)*(float(ex[0]) if ex else 1))[100:,380:1340])
save(np.concatenate(I,1),sys.argv[1])
