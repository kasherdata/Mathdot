from area import grid
import numpy as np
for n,b in [(80,.8),(40,.8),(20,.8),(10,.8),(5,.8),(16,.5),(40,5/6)]:
 child=grid(2*n,b).reshape(n,2,n,2).transpose(0,2,1,3).reshape(n,n,4)
 w=child/child.sum(axis=-1,keepdims=True)
 q=w.astype(np.float16).astype(np.float32);q=q/q.sum(axis=-1,keepdims=True)
 l1=abs(q-w).sum(axis=-1)
 print(n,b,'max coefficient error',np.max(abs(q-w)),'max bounded convex average err/unit range',.5*l1.max(),'storage bytes',n*n*8)
