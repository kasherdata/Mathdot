import numpy as np,itertools as it,math,json
from q2_equal_arc import mesh,R,bits,basis,slope
bits2=np.array(list(it.product(range(3),repeat=2)))
def d2(q):
 a=np.stack([basis(x) for x in q]);d=np.stack([slope(x) for x in q])
 return np.prod(a[np.arange(2)[None,:],bits2],axis=1),np.stack((d[0,bits2[:,0]]*a[1,bits2[:,1]],a[0,bits2[:,0]]*d[1,bits2[:,1]]),axis=1)
def test(n,m,a):
 V,C=mesh(n,m,a);F=[]
 for ax in range(3):
  for side in (0,2):
   idx=np.where(bits[:,ax]==side)[0];faces=C[:,idx]
   F.extend(faces[(V[faces,2]==0).all(axis=1)])
 F=np.array(F);P=V[F,:2];_,d=d2((.5,.5));J=np.linalg.det(np.einsum('cni,nj->cij',P,d));F[J<0]=F[J<0][:,np.arange(9).reshape(3,3)[::-1,:].ravel()];P=V[F,:2]
 # independent exact area GL4 and GLL mass
 g,w=np.polynomial.legendre.leggauss(4);g=(g+1)/2;w=w/2
 A=np.zeros(len(F));M=np.zeros((len(F),2))
 for i,j in it.product(range(4),repeat=2):
  sh,d=d2((g[i],g[j]));J=np.linalg.det(np.einsum('cni,nj->cij',P,d));X=np.einsum('cni,n->ci',P,sh);A+=w[i]*w[j]*J;M+=w[i]*w[j]*J[:,None]*X
 q=np.linspace(0,1,4);T=np.array([[math.comb(3,j)*x**j*(1-x)**(3-j) for j in range(4)] for x in q]);I=np.linalg.inv(T)
 vals=[]
 for x,y in it.product(q,repeat=2):
  _,d=d2((x,y));vals.append(np.linalg.det(np.einsum('cni,nj->cij',P,d)))
 B=np.einsum('ia,jb,cab->cij',I,I,np.stack(vals,axis=1).reshape(len(F),4,4))
 wL=np.array([1,4,1])/6;G=np.zeros((len(F),9))
 for j,q2 in enumerate(bits2/2):
  _,d=d2(q2);J=np.linalg.det(np.einsum('cni,nj->cij',P,d));G[:,j]=J*np.prod(wL[bits2[j]])
 assert np.all(G>0)
 G*=A[:,None]/G.sum(axis=1)[:,None]
 mass=np.zeros(len(V));np.add.at(mass,F.ravel(),G.ravel())
 # boundary edges (only one face owner, using sorted all3 nodes)
 edge={}
 for f in F:
  for axis in range(2):
   for side in (0,2):
    line=f[bits2[:,axis]==side];key=tuple(sorted(line));edge.setdefault(key,[]).append(line)
 maxr=0;minr=1e99
 for k,lines in edge.items():
  if len(lines)!=1:assert len(lines)==2;continue
  u,v,w=V[lines[0],:2];p0=u;p1=-3*u+4*v-w;p2=2*u-4*v+2*w
  coeff=np.array([np.dot(p0,p0),2*np.dot(p0,p1),np.dot(p1,p1)+2*np.dot(p0,p2),2*np.dot(p1,p2),np.dot(p2,p2)])
  roots=np.polynomial.polynomial.polyroots(np.arange(1,5)*coeff[1:]);samples=[0.,1.]+[float(r.real) for r in roots if abs(r.imag)<1e-9 and 0<r.real<1]
  vals=[np.sqrt(np.polynomial.polynomial.polyval(t,coeff)) for t in samples];maxr=max(maxr,*vals);minr=min(minr,*vals)
 return dict(n=n,m=m,a=a,support_faces=len(F),support_nodes=int((mass>0).sum()),area_ratio=A.sum()/(math.pi*R**2),min_area_weight=mass[mass>0].min(),min_bernstein=B.min(),bad_bernstein=int((B.min(axis=(1,2))<=0).sum()),max_disk_overshoot_m=maxr-R,max_disk_deficit_m=R-minr,cm_error=float(np.linalg.norm((mass[:,None]*V[:,:2]).sum(axis=0)/mass.sum()-M.sum(axis=0)/A.sum())))
if __name__=='__main__':
 print(json.dumps([test(n,m,.45) for n,m in ((2,1),(2,2),(4,1),(4,2))],indent=2))
