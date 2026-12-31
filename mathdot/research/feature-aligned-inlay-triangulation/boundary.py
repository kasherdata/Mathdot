from author_v3 import B
import numpy as np
q=np.rint(B.astype(np.float32).astype(float)*2**24).astype(np.int64)
a=np.roll(q,-1,0)-q;b=np.roll(a,-1,0);cr=a[:,0]*b[:,1]-a[:,1]*b[:,0]
print('boundary vertices',len(q),'nonpositive corner turns',np.count_nonzero(cr<=0),'minimum cross',np.min(cr),'signed area2',np.sum(q[:,0]*np.roll(q[:,1],-1)-q[:,1]*np.roll(q[:,0],-1)))
