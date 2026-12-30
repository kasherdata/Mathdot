import numpy as np,json
from study import shape,M,ev
def refine_axis(P,axis):
 a=np.moveaxis(P,axis,0);b=np.empty((len(a)*2,*a.shape[1:]));b[::2]=(np.roll(a,1,axis=0)+6*a+np.roll(a,-1,axis=0))/8;b[1::2]=(a+np.roll(a,-1,axis=0))/2;return np.moveaxis(b,0,axis)
def limit_axis(P,axis):return (np.roll(P,1,axis=axis)+4*P+np.roll(P,-1,axis=axis))/6
def regular(k):
 C,period,_,_=shape(k);assert period;I=np.linalg.inv(M);Q=np.einsum('ia,jb,uvabk->uvijk',I,I,C);P=Q[:,:,1,1];U,V=P.shape[:2]
 for l in range(1,5):
  P=refine_axis(refine_axis(P,0),1);L=limit_axis(limit_axis(P,0),1);r=2**l;u,v=np.meshgrid(np.arange(r)/r,np.arange(r)/r,indexing='ij');uv=np.stack([u,v],-1);err=0
  for i in range(U):
   for j in range(V):err=max(err,float(np.max(np.linalg.norm(ev(C[i,j],uv)-L[i*r:(i+1)*r,j*r:(j+1)*r],axis=-1))))
  assert err<1e-12
  print(json.dumps(dict(kind=k,level=l,samples=U*V*r*r,max_limit_error=err)))
def cc(P,F):
 # Standard closed Catmull-Clark actual topological refinement; all original cube corners remain valence3.
 fe=np.array([P[f].mean(0)for f in F]);edges={};vf=[[]for _ in P];ve=[set()for _ in P]
 for j,f in enumerate(F):
  for a,b in zip(f,np.roll(f,-1)):
   a=int(a);b=int(b);e=tuple(sorted((a,b)));edges.setdefault(e,[]).append(j);vf[a].append(j);ve[a].add(e);ve[b].add(e)
 assert all(len(v)==2 for v in edges.values())
 Q=[]
 for a,p in enumerate(P):
  n=len(vf[a]);Favg=fe[vf[a]].mean(0);R=np.mean([(P[u]+P[v])/2 for u,v in ve[a]],axis=0)
  Q.append((Favg+2*R+(n-3)*p)/n)
 idx={}
 for e,j in edges.items():idx[e]=len(Q);Q.append((P[e[0]]+P[e[1]]+fe[j[0]]+fe[j[1]])/4)
 offset=len(Q);Q.extend(fe);G=[]
 for j,f in enumerate(F):
  for a,b,c in zip(f,np.roll(f,-1),np.roll(f,1)):
   G.append([a,idx[tuple(sorted([a,b]))],offset+j,idx[tuple(sorted([a,c]))]])
 return np.array(Q),np.array(G)
def extraordinary():
 P=np.array([[x,y,z]for x in [-1,1]for y in [-1,1]for z in [-1,1]],float);F=np.array([[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]])
 for l in range(5):
  val=np.bincount(F.ravel(),minlength=len(P));adj=[set()for _ in P]
  for f in F:
   for a in f:adj[a].update(f)
  bad=set(np.where(val!=4)[0]);eligible=[]
  for f in F:eligible.append(not bool(set.union(*(adj[a]for a in f))&bad))
  assert len(bad)==8
  print(json.dumps(dict(kind='extraordinary_cube',level=l,quads=len(F),vertices=len(P),irregular_vertices=len(bad),regular_one_ring_faces=sum(eligible),refused_faces=len(F)-sum(eligible))))
  P,F=cc(P,F)
if __name__=='__main__':
 for k in ['organic','ribbed','blade']:regular(k)
 extraordinary()

