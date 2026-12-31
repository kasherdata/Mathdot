import numpy as np,json,sys
from normal_study import *
for k in ['ornate','ornate_chip']:
 u,v,h,P,V,F,ob,c,code,meta,rb=packed_input(k);n,_=geomnormal(V,F);n=n.reshape(M,M,3)
 for stride in [2,4,8]:
  Q=V[::stride,::stride];m=Q.shape[0];f=[]
  for i in range(m-1):
   for j in range(m-1):
    a=i*m+j;b=a+m;c0=b+1;d=a+1;f.extend([[a,b,c0],[a,c0,d]])
  z,_=geomnormal(Q,np.array(f));a=angle(z,n[::stride,::stride].reshape(-1,3))
  print(json.dumps(dict(kind=k,method='coarse_lod_normal_mismatch',stride=stride,p95=float(np.percentile(a,95)),max=float(a.max()),over2=int((a>2).sum()))))
 # Equal coordinates but distinct hard normals cannot share a single sample.
 n0=np.array([[0,0,1.],[0,1.,0.]])
 mid=unit(n0.mean(0));print(json.dumps(dict(kind=k,method='hard_seam_minimax',angle_deg=float(max(angle(n0,np.tile(mid,(2,1))))),single_vertex_refuse=True)))
 # local effective derivative fails for exact tangent normal to director; opposite-facing chart likewise fails.
 d=unit(np.r_[ob,1.]);tan=unit(np.cross(d,[0,1,0]));dots=[float(tan@d),float((-d)@d),float(d@d)]
 print(json.dumps(dict(kind=k,method='director_singular_controls',dots=dots,positive_dot_margin=.0625,refusal=[x<=.0625 for x in dots])))
