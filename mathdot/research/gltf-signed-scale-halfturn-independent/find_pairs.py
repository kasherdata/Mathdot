import numpy as np,json
from scipy.spatial.transform import Rotation
rng=np.random.default_rng(447566)
def dot(a,b):
 p=np.float32(a*b);return np.float32(np.float32(np.float32(p[...,0]+p[...,1])+p[...,2])+p[...,3])
def normalize32(a):return a/np.sqrt(dot(a,a))[...,None]
def perm(a):return np.stack([a[...,3],a[...,2],-a[...,1],-a[...,0]],axis=-1)
Q=[]
for i in range(300000):
 q0=rng.normal(size=4);q0/=np.linalg.norm(q0)
 q1=rng.normal(size=4);q1-=q0*np.dot(q0,q1);q1/=np.linalg.norm(q1)
 q1+=1e-9*q0;q1/=np.linalg.norm(q1)
 a=np.float32(q0);b=np.float32(q1)
 ap=np.float32(perm(q0));bp=np.float32(perm(q1))
 d=float(dot(normalize32(a),normalize32(b)));dp=float(dot(normalize32(ap),normalize32(bp)))
 if (d<0)==(dp<0):continue
 # Exact dyadic representation of dot products is invariant under signed permutation.
 qd=Rotation.from_matrix(np.diag([1.,-1.,-1.]))
 c=(Rotation.from_quat(q0)*qd).as_quat();e=(Rotation.from_quat(q1)*qd).as_quat()
 if not np.array_equal(c.astype(np.float32),ap) or not np.array_equal(e.astype(np.float32),bp):continue
 Q.append(dict(q0=q0.tolist(),q1=q1.tolist(),ap=c.tolist(),bp=e.tolist(),dot=d,dot_p=dp,dot_exact64=float(np.dot(a.astype(float),b.astype(float)))))
 if len(Q)>=12:break
print('pairs',len(Q),'first',Q[0]);open('pairs.json','w').write(json.dumps(Q))
