from model import *
# Compute fixed per-axis line solves; vectorized padded tridiagonal elimination across independent runs.
def line_runs(sc,axis):
 ids=np.moveaxis(sc['ids'],axis,2);runs=[]
 for i in range(ids.shape[0]):
  for j in range(ids.shape[1]):
   zz=np.flatnonzero(ids[i,j]>=0)
   for b in np.split(zz,np.where(np.diff(zz)>1)[0]+1):
    if len(b):runs.append((ids[i,j,b],(i+j)%2))
 return runs
def line_pack(sc,ch,axis):
 A=sc['As'][ch];runs=line_runs(sc,axis);n=max(len(x[0]) for x in runs);m=len(runs)
 idx=np.full((n,m),-1,int);D=np.ones((n,m));L=np.zeros_like(D);U=np.zeros_like(D);colors=np.array([c for r,c in runs])
 diag=A.diagonal()
 for i,(r,c) in enumerate(runs):
  idx[:len(r),i]=r;D[:len(r),i]=diag[r]
  if len(r)>1:
   g=np.asarray(A[r[:-1],r[1:]]).ravel();U[:len(r)-1,i]=g;L[1:len(r),i]=g
 # Thomas cached factors: D*=D-L U/D, store reciprocal/etc
 for j in range(1,n):
  L[j]/=D[j-1];D[j]-=L[j]*U[j-1]
 return idx,D,L,U,colors
def linesolve(pack,r,color=None):
 idx,D,L,U,colors=pack
 if color is not None:
  ok=colors==color;idx,D,L,U=idx[:,ok],D[:,ok],L[:,ok],U[:,ok]
 b=np.where(idx>=0,r[np.maximum(idx,0)],0.)
 for j in range(1,len(D)):b[j]-=L[j]*b[j-1]
 b[-1]/=D[-1]
 for j in range(len(D)-2,-1,-1):b[j]=(b[j]-U[j]*b[j+1])/D[j]
 out=np.zeros(len(r));sel=idx>=0;out[idx[sel]]=b[sel];return out
def iter_solve(sc,q,policy,steps):
 packs=[[line_pack(sc,ch,i) for i in range(3)] for ch in range(3)]
 u=np.zeros_like(q);r=q.copy();stats=[]
 for k in range(steps):
  axis=2 if policy in ['z','z_rb'] else [2,0,1][k%3]
  for color in ([0,1] if policy.endswith('rb') else [None]):
   for ch,A in enumerate(sc['As']):
    z=linesolve(packs[ch][axis],r[:,ch],color);u[:,ch]+=z;r[:,ch]-=A@z
  if k+1 in [1,2,4,8,16,32,48,64,96,128]:
   stats.append((k+1,u.copy(),r.copy()))
 return stats
def runline():
 for kind in ['flat','ear','posed','wax','split']:
  sc=domain(kind,.4)
  for case in (['split'] if kind=='split' else ['front','back','rim']):
   q,I=illum(sc,case);u,it=full(sc,q);ref=surfaces(sc,u)
   for policy in ['z','z_rb','alt','alt_rb']:
    for k,z,r in iter_solve(sc,q,policy,128):
     a=surfaces(sc,z);exitErr=np.sum(np.abs(a-ref),axis=(0,1,2))*sc['h']**2
     cap=np.maximum(0,r).sum(0)
     if k in [4,16,32,64,128]:print(kind,case,policy,k,'raw L2',err(a,ref),'exit error rel source',exitErr/np.maximum(1e-20,q.sum(0)),'bound rel source',cap/np.maximum(1e-20,q.sum(0)),'min step residual',r.min(),'violations',np.count_nonzero(exitErr>cap+1e-8),'CG iters',it,flush=True)
if __name__=='__main__':runline()
