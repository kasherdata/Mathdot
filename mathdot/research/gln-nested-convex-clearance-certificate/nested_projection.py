"""Original geometry QA test; Euclidean halfspaces only; no actual outfit engine claim."""
import numpy as np
from itertools import combinations
from collections import defaultdict
rng=np.random.default_rng(20270101)
def project_exact(A,b):
    # Enumerate active sets (3D Caratheodory under feasible no-degeneracy).
    if np.all(b<=1e-12): return np.zeros(3), np.zeros(len(b))
    best=None
    for k in range(1,min(3,len(b))+1):
      for ix in combinations(range(len(b)),k):
        ix=list(ix); N=A[ix]; G=N@N.T
        if np.linalg.cond(G)>1e10: continue
        l=np.linalg.solve(G,b[ix]); p=N.T@l
        if np.min(l)<-1e-10 or np.min(A@p-b)<-1e-9: continue
        o=p@p
        if best is None or o<best[0]:
          dual=np.zeros(len(b));dual[ix]=l;best=(o,p,dual)
    assert best is not None
    return best[1],best[2]
def feasible_up(A,b,p):
    assert np.all(A[:,2]>0)
    t=max(0,np.max((b-A@p)/A[:,2]))
    q=p+np.array([0,0,t])
    assert np.min(A@q-b)>-1e-10
    return q
def dual_gap(A,b,p,q,l):
    # objective ||q||^2, nonnegative dual multipliers convention half objective
    lo=2*(b@l)-np.dot(A.T@l,A.T@l)
    return np.sqrt(max(0,np.dot(q,q)-lo)),lo
def dual_sweep(A,b,ns):
    p=np.zeros(3);l=np.zeros(len(b))
    for i in range(ns):
      for j in np.argsort(-b):
        new=max(0,l[j]+b[j]-A[j]@p)
        p+=(new-l[j])*A[j];l[j]=new
    return p,l
rows=defaultdict(list);greedy=[]
for spread in [.05,.2,.5,1.1]:
 for trial in range(200):
  n=8
  ang=rng.uniform(0,2*np.pi,n);theta=rng.uniform(0,spread,n)
  A=np.array([np.sin(theta)*np.cos(ang), np.sin(theta)*np.sin(ang), np.cos(theta)]).T
  b=rng.uniform(-.005,.015,n)
  f,lf=project_exact(A,b)
  assert np.linalg.norm(f-A.T@lf)<1e-9
  # Ordinary incremental active-set: include violated halfspaces; if current exact
  # optimum is feasible for all rows, it is the full optimum.
  ix=[int(np.argmax(b))]
  for it in range(n):
   p,l=project_exact(A[ix],b[ix]);j=int(np.argmax(b-A@p))
   if b[j]-A[j]@p<=1e-9: break
   assert j not in ix;ix.append(j)
  assert np.linalg.norm(f-p)<1e-8
  greedy.append([spread,len(ix)])
  for k in (1,2,4):
   ix=np.argsort(-b)[:k];p,l=project_exact(A[ix],b[ix]);q=feasible_up(A,b,p)
   full_l=np.zeros(n);full_l[ix]=l
   U=np.sqrt(max(0,q@q-p@p));G,lo=dual_gap(A,b,p,q,full_l)
   assert abs(U-G)<1e-8
   assert np.linalg.norm(f-p)<=U+1e-8 and np.linalg.norm(f-q)<=U+1e-8
   rows[spread,f'coarse{k}'].append([U,np.linalg.norm(f-q),np.linalg.norm(f-p),abs(G-U),np.min(A@q-b)])
  for k in (1,2):
   p,l=dual_sweep(A,b,k);q=feasible_up(A,b,p)
   G,_=dual_gap(A,b,p,q,l)
   assert np.linalg.norm(f-q)<=G+1e-8
   rows[spread,f'dual{k}sweep'].append([G,np.linalg.norm(f-q),np.linalg.norm(f-p),0,np.min(A@q-b)])
print('800 original cases × methods, each exact full active-set oracle; mm units except min slack.')
for key,v in rows.items():
 v=np.asarray(v)
 print(key,'n',len(v),'admit0.1mm',np.sum(v[:,0]<=.0001),'admit1mm',np.sum(v[:,0]<=.001),'mean bound / err (mm)',np.mean(v[:,:3],axis=0)*1000,'max equivalence err (m)',np.max(v[:,3]),'min slack',np.min(v[:,4]))
for name in ('coarse1','coarse2','coarse4','dual1sweep','dual2sweep'):
 v=np.concatenate([np.asarray(rows[s,name]) for s in [.05,.2,.5,1.1]])
 print('aggregate',name,'n',len(v),'admit0.1mm',np.sum(v[:,0]<=.0001),'admit1mm',np.sum(v[:,0]<=.001),'RMS bound/correction(mm)',np.sqrt(np.mean(v[:,:3]**2,axis=0))*1000,'max',np.max(v[:,:3],axis=0)*1000)

print("ordinary incremental exact solve",np.unique(np.array(greedy)[:,1],return_counts=True))
