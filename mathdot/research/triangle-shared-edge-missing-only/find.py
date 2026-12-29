import numpy as np,json
from fractions import Fraction as F
rng=np.random.default_rng(928466)
def dot(a,b):
 p=np.float32(a*b);return np.float32(np.float32(p[...,0]+p[...,1])+p[...,2])
def mol(a,b,v0,v1,v2):
 rel=b-a;e1=v1-v0;e2=v2-v0;h=np.cross(rel,e2);det=dot(e1,h);f=np.float32(1/det)
 s=a-v0;u=np.float32(f*dot(s,h));q=np.cross(s,e1);v=np.float32(f*dot(rel,q));t=np.float32(f*dot(e2,q))
 hits=(u>=0)&(u<=1)&(v>=0)&(np.float32(u+v)<=1)&(t>1e-5)&(t<=1)
 ratio=abs(det)/(np.linalg.norm(rel,axis=-1)*np.linalg.norm(e1,axis=-1)*np.linalg.norm(e2,axis=-1))
 return hits,u,v,t,ratio
def exact_mid(a,b,v0,v1):
 return all(F(float(x))+F(float(y))==F(float(u))+F(float(v)) for x,y,u,v in zip(a,b,v0,v1))
out=[]
np.seterr(all='ignore')
for batch in range(20):
 N=20000
 A=rng.integers(-100*4096,100*4096,(N,3)).astype(np.float32)/4096
 E=rng.integers(-8192,8192,(N,3)).astype(np.float32)/4096
 W=rng.integers(-8192,8192,(N,3)).astype(np.float32)/4096
 D=rng.integers(-5*4096,5*4096,(N,3)).astype(np.float32)/4096
 B=A+E;C=A+W;X=B-W
 P=(A+B)*np.float32(.5);a=P-D*np.float32(.5);b=P+D*np.float32(.5)
 h1,u1,v1,t1,r1=mol(a,b,C,A,B);h2,u2,v2,t2,r2=mol(a,b,X,B,A)
 good=(~h1)&(~h2)&(r1>.1)&(r2>.1)&(np.linalg.norm(E,axis=1)>.2)&(np.linalg.norm(np.cross(E,W),axis=1)>.1)
 for i in np.flatnonzero(good):
  if not exact_mid(a[i],b[i],A[i],B[i]):continue
  out.append(dict(a=a[i].tolist(),b=b[i].tolist(),tris=[C[i].tolist(),A[i].tolist(),B[i].tolist(),X[i].tolist(),B[i].tolist(),A[i].tolist()],p=P[i].tolist(),uv1=[float(u1[i]),float(v1[i]),float(t1[i])],uv2=[float(u2[i]),float(v2[i]),float(t2[i])],ratios=[float(r1[i]),float(r2[i])]))
  if len(out)>=20:break
 if len(out)>=20:break
print('found',len(out),'first',out[0])
open('cases.json','w').write(json.dumps(out))
