from generate import *
from scipy.spatial import cKDTree
def read(fn):
 f=open(fn);out={}
 while True:
  l=f.readline().split()
  if not l:break
  name,n,t=l;n,t=int(n),int(t);vs=np.array([[float(x)for x in f.readline().split()]for _ in range(n)]);tr=np.array([[int(x)for x in f.readline().split()]for _ in range(t)]);out[name]=(vs,tr)
 return out
G={(r['kind'],r['seed'],r['budget']):r for r in map(json.loads,open('geometry.jsonl'))}
for kind in ['flute','bend']:
 seed=0;P,r,C,a,b=generate(kind,seed);tree=cKDTree(P.reshape(-1,3))
 raw=read(f'mesh_{kind}_{seed}.txt');an=read(f'analytic_{kind}_{seed}.txt')
 meshes={**raw,**{k:v for k,v in an.items() if k!='ref'}}
 with open(f'closed_{kind}_{seed}.txt','w') as out:
  for label,(vs,tr) in meshes.items():
   va=vs.copy();ta=tr.copy()
   for end in [0,1]:
    if label=='ref' or label.startswith('native'):
     dist,idx=tree.query(vs[:,:3]);assert dist.max()<1e-9
     ring=[]
     for i in range(N):
      target=P[i,end*N]
      q=np.where(np.linalg.norm(vs[:,:3]-target,axis=1)<1e-9)[0]
      assert len(q), (kind,label,end,i)
      ring.append(int(q[0]))
    else:
     budget=int(label.lstrip('abcdefghijklmnopqrstuvwxyz'));nx,ny=G[kind,seed,budget]['knots']
     ring=[i*ny+end*(ny-1) for i in range(nx-1)]
    p=vs[ring,:3];mid=p.mean(axis=0)
    nn=np.cross(p[1]-p[0],p[2]-p[0]);nn/=np.linalg.norm(nn)
    # Orient cap by centerline direction, even a local concave corner yields negative cross.
    axis=C[-1]-C[0]
    if nn@axis*(1 if end else -1)<0:nn=-nn
    st=len(va);va=np.vstack([va,np.column_stack([p,np.broadcast_to(nn,p.shape)]),np.r_[mid,nn]])
    m=st+len(ring)
    for i in range(len(ring)):
     j=(i+1)%len(ring)
     face=[m,st+i,st+j] if end==0 else [m,st+j,st+i]
     ta=np.vstack([ta,face])
   out.write(f'{label} {len(va)} {len(ta)}\n');np.savetxt(out,va,fmt='%.10g');np.savetxt(out,ta,fmt='%d')
