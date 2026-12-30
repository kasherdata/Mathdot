import numpy as np,json
N=64
u=np.arange(N+1)/N;v=u.copy();U,V=np.meshgrid(u,v,indexing='ij')
def generate(kind,seed):
 t=2*np.pi*u;phase=.2*seed
 rad=.045*(1+.11*np.cos(8*t+phase))
 if kind=='rope':rad=.045*(1+.21*np.cos(3*t+phase))
 if kind=='grip':rad=.045*(1+.06*np.cos(12*t+phase))
 r=np.stack([rad*np.cos(t),rad*np.sin(t)],-1);r[-1]=r[0]
 C=np.stack([np.zeros_like(v),np.zeros_like(v),.5*v],1)
 a=np.broadcast_to(np.array([1.,0.,0.]),(N+1,3)).copy();b=np.broadcast_to(np.array([0.,1.,0.]),(N+1,3)).copy()
 if kind=='bend':
  alpha=(1.0+.2*seed)*v;L=.5/(1.0+.2*seed)
  C=np.stack([L*(1-np.cos(alpha)),np.zeros_like(v),L*np.sin(alpha)],1)
  a=np.stack([np.cos(alpha),np.zeros_like(v),-np.sin(alpha)],1)
 if kind=='grip':
  sc=.75+.25*np.sin(np.pi*v)**2+.07*np.cos(2*np.pi*(3*v+.1*seed))
  a*=sc[:,None];b*=sc[:,None]
 if kind=='rope':
  ang=2*np.pi*(1.5+.5*seed)*v
  a=np.stack([np.cos(ang),np.sin(ang),np.zeros_like(v)],1)
  b=np.stack([-np.sin(ang),np.cos(ang),np.zeros_like(v)],1)
 if kind=='flute':
  C[:,0]=.001*np.sin(2*np.pi*v)*seed
 P=C[None,:,:]+r[:,None,0,None]*a[None,:,:]+r[:,None,1,None]*b[None,:,:]
 if kind=='dent':
  # Independently authored nonfactorable localized dent and ridge.
  s=np.exp(-((U-.33-.05*seed)/.045)**2-((V-.53)/.07)**2)
  P[:,:,0]-=.014*s;P[:,:,1]+=.006*s
 if kind=='irregular':
  # Local sculpted variant, not representable by a single shared profile.
  P[:,:,0]+=.004*np.sin(2*np.pi*(7*U+3*V))*np.sin(np.pi*V)**2
  P[:,:,1]+=.006*np.cos(2*np.pi*(3*U-5*V))*np.sin(np.pi*V)**2
 P[-1]=P[0]
 P=P.astype(np.float32).astype(float)
 return P,r,C,a,b
F=[]
for i in range(N):
 for j in range(N):
  a=i*(N+1)+j;b=(i+1)*(N+1)+j;c=a+1;d=b+1;F.extend([(a,b,d),(a,d,c)])
F=np.array(F)
def normals(P):
 # Smooth geometric normals for standard meshoptimizer attribute baseline; source finite-difference, seam wrapped.
 p=P[:-1];du=np.roll(p,-1,axis=0)-np.roll(p,1,axis=0);dv=np.gradient(p,axis=1)
 n=np.cross(du,dv);n/=np.linalg.norm(n,axis=-1,keepdims=True);return np.concatenate([n,n[:1]],axis=0)
if __name__=='__main__':
 for k in ['flute','grip','bend','rope','dent','irregular']:
  for seed in range(2):
   P,*_=generate(k,seed);n=normals(P)
   print(json.dumps(dict(kind=k,seed=seed,positions=P.reshape(-1,3).tolist(),normals=n.reshape(-1,3).tolist())))
