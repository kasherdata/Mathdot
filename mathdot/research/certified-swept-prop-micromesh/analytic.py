from generate import *
from scipy.spatial import cKDTree
import sys
def read_mesh(fn):
 f=open(fn);out={}
 while True:
  l=f.readline().split()
  if not l:break
  name,n,t=l;n,t=int(n),int(t)
  v=np.array([[float(x) for x in f.readline().split()]for _ in range(n)])
  tr=np.array([[int(x) for x in f.readline().split()]for _ in range(t)])
  out[name]=(v,tr)
 return out
def reconstruct(r,C,a,b,kx,ky):
 # actual source finite-difference formula, separable before f32 source rounding.
 du=np.roll(r[:-1],-1,axis=0)-np.roll(r[:-1],1,axis=0);du=np.concatenate([du,du[:1]],0)
 dC=np.gradient(C,axis=0);da=np.gradient(a,axis=0);db=np.gradient(b,axis=0)
 def h(x):return x.astype(np.float16).astype(np.float32)
 R=h(r[kx]);D=h(du[kx]);A=h(a[ky]);B=h(b[ky]);DA=h(da[ky]);DB=h(db[ky]);DC=dC[ky].astype(np.float32)
 tu=D[:,None,0,None]*A[None,:,:]+D[:,None,1,None]*B[None,:,:]
 tv=(DC[None,:,:]+R[:,None,0,None]*DA[None,:,:])+R[:,None,1,None]*DB[None,:,:]
 c=np.cross(tu,tv);s=np.linalg.norm(c,axis=-1,keepdims=True)
 assert np.min(s)>1e-12
 return (c/s).astype(float),float(np.min(s))
rows={(a['kind'],a['seed'],a['budget']):a for a in map(json.loads,open('geometry.jsonl'))}
for kind in ['flute','grip','bend','rope','dent','irregular']:
 for seed in range(2):
  P,r,C,a,b=generate(kind,seed);norm=normals(P);tree=cKDTree(P.reshape(-1,3))
  meshes=read_mesh(f'mesh_{kind}_{seed}.txt')
  out=open(f'analytic_{kind}_{seed}.txt','w')
  def emit(name,vs,tr):
   out.write(f'{name} {len(vs)} {len(tr)}\n');np.savetxt(out,vs,fmt='%.10g');np.savetxt(out,tr,fmt='%d')
  emit('ref',*meshes['ref'])
  for budget in [128,512,2048]:
   row=rows[kind,seed,budget];nx,ny=row['knots'];vs,tr=meshes['direct'+str(budget)]
   e,ix=tree.query(vs[:,:3]);assert e.max()<1e-9
   ix=ix.reshape(nx,ny);kx=ix[:,0]//(N+1);ky=ix[0,:]%(N+1);kx[0]=0;kx[-1]=N
   assert np.all(np.diff(kx)>0) and np.all(np.diff(ky)>0)
   n,mind=reconstruct(r,C,a,b,kx,ky)
   expected=norm[np.ix_(kx,ky)]
   angle=np.degrees(np.arctan2(np.linalg.norm(np.cross(n,expected),axis=-1),np.sum(n*expected,axis=-1)))
   pv,pt=meshes['packed'+str(budget)]
   emit('analytic'+str(budget),np.column_stack([pv[:,:3],n.reshape(-1,3)]),pt)
   # profile 4 half (r+du)+byte; axial 3 f32 C + 3 f32 dC + 12 half a,b,da,db +byte
   comp=9*nx+49*ny;raw=24*nx*ny+nx+ny
   print(json.dumps(dict(kind=kind,seed=seed,budget=budget,tri=row['tri'],maximum_normal_reconstruction=float(angle.max()),p95_normal_reconstruction=float(np.quantile(angle,.95)),min_cross=mind,packed_pos_and_normal_bytes=comp,raw_pos_and_normal_bytes=raw)),flush=True)
