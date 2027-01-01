"""Ordinary interior fan of the closed triangulated neutral hemisphere."""
import math,numpy as np,json
r=.065
def shape(A,R):
 v=[(0,0,r)]
 for i in range(1,R+1):
  th=i*math.pi/2/R
  for j in range(A):
   ph=2*math.pi*j/A;v.append((r*math.sin(th)*math.cos(ph),r*math.sin(th)*math.sin(ph),0 if i==R else r*math.cos(th)))
 v.append((0,0,0));c=len(v)-1
 def ring(i,j):return 1+(i-1)*A+j%A
 t=[(0,ring(1,j),ring(1,j+1)) for j in range(A)]
 for i in range(1,R):
  for j in range(A):
   t += [(ring(i,j),ring(i+1,j),ring(i+1,j+1)),(ring(i,j),ring(i+1,j+1),ring(i,j+1))]
 t += [(c,ring(R,j+1),ring(R,j)) for j in range(A)]
 a=np.array(v)[np.array(t)]
 vol=np.sum(np.einsum('ij,ij->i',a[:,0],np.cross(a[:,1],a[:,2])))/6
 seed=np.array((0,0,r*.35));d=a-seed
 volumes=np.einsum('ij,ij->i',d[:,0],np.cross(d[:,1],d[:,2]))/6
 d2=np.concatenate(((d[:,0]-d[:,1])[:,None,:],(d[:,0]-d[:,2])[:,None,:],(d[:,1]-d[:,2])[:,None,:],d),axis=1)
 q=12*(3*np.abs(volumes))**(2/3)/np.sum(d2*d2,axis=(1,2))
 return dict(around=A,rings=R,tets=len(t),volume_ratio=abs(vol)/(2*math.pi*r**3/3),min_tet_volume=float(min(volumes)),max_tet_volume=float(max(volumes)),min_quality=float(min(q)),q05=float(np.percentile(q,5)),q50=float(np.percentile(q,50)))
print(json.dumps([shape(A,R) for A,R in [(48,16),(24,6),(24,5),(20,7),(32,8),(16,8),(16,12),(32,4),(12,12),(20,6),(24,8),(28,5),(28,6)]],indent=2))
