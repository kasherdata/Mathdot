import numpy as np,json,collections,math
from generate import unit
def boundary(T):
 e=collections.defaultdict(list)
 for t in T:
  for a,b in zip(t,np.roll(t,-1)):e[tuple(sorted([int(a),int(b)]))].append((int(a),int(b)))
 if any(len(v)>2 or len(v)==2 and v[0]!=v[1][::-1] for v in e.values()):return None
 ed=[v[0] for v in e.values() if len(v)==1]; nxt=dict(ed)
 if len(nxt)!=len(ed) or len(set(nxt.values()))!=len(ed) or not ed:return None
 a=ed[0][0];out=[a]
 for j in range(len(ed)):
  a=nxt.get(a,-1)
  if a==out[0]:break
  if a==-1 or a in out:return None
  out.append(a)
 if a!=out[0] or len(out)!=len(ed):return None
 if len(np.unique(T))-len(e)+len(T)!=1:return None
 adj=collections.defaultdict(list)
 for a,b in e:adj[a].append(b);adj[b].append(a)
 seen=set();stack=[next(iter(adj))]
 while stack:
  a=stack.pop()
  if a in seen:continue
  seen.add(a);stack.extend(adj[a])
 if len(seen)!=len(adj):return None
 # vertex links must be single cycle or path, including disk boundary; triangle adjacency connectivity.
 links=collections.defaultdict(list)
 for t in T:
  for a,b,c in zip(t,np.roll(t,-1),np.roll(t,-2)):links[int(a)].append((int(b),int(c)))
 for a,L in links.items():
  adj=collections.defaultdict(list)
  for b,c in L:adj[b].append(c);adj[c].append(b)
  d=sorted(map(len,adj.values()))
  if any(x>2 for x in d) or d.count(1)!=(2 if a in nxt else 0):return None
  seen=set();stack=[next(iter(adj))]
  while stack:
   b=stack.pop()
   if b in seen:continue
   seen.add(b);stack.extend(adj[b])
  if len(seen)!=len(adj):return None
 return out
def cross2(a,b):return a[...,0]*b[...,1]-a[...,1]*b[...,0]
def simple(q):
 a=q;b=np.roll(q,-1,axis=0);n=len(a)
 if np.min(np.linalg.norm(a-b,axis=1))<1e-10:return False
 prev=np.roll(a,1,axis=0)-a;after=b-a
 if np.any((abs(cross2(prev,after))<1e-12)&(np.sum(prev*after,axis=1)>0)):return False
 I,J=np.triu_indices(n,2);good=~((I==0)&(J==n-1));I=I[good];J=J[good]
 A,B,C,D=a[I],b[I],a[J],b[J]
 overlap=np.all(np.maximum(np.minimum(A,B),np.minimum(C,D))<=np.minimum(np.maximum(A,B),np.maximum(C,D))+1e-12,axis=1)
 A,B,C,D=A[overlap],B[overlap],C[overlap],D[overlap]
 p=cross2(B-A,C-A);q=cross2(B-A,D-A);r=cross2(D-C,A-C);s=cross2(D-C,B-C)
 return not np.any(((p*q<=1e-20)&(r*s<=1e-20)))
def project(P,S,T,B,axis=None):
 V=P[np.unique(np.concatenate([S,T]))];Q=P[S];R=P[T]
 n=np.concatenate([np.cross(Q[:,2]-Q[:,0],Q[:,1]-Q[:,0]),np.cross(R[:,2]-R[:,0],R[:,1]-R[:,0])])
 if axis is None:axis=unit(n.sum(0))
 if np.linalg.norm(axis)<.9:return None
 # choose orthogonal basis
 i=np.argmin(abs(axis));x=unit(np.cross(np.eye(3)[i],axis));y=np.cross(axis,x)
 if np.min(unit(n)@axis)<.035:return None
 origin=V.mean(0);basis=np.array([x,y,axis]).T
 p=(P-origin)@basis
 if not simple(p[B,:2]):return None
 return p,basis,origin
if __name__=='__main__':
 for k in ['carved','torus','lobes']:
  d=np.load(k+'.npz');P=d['P'];h=json.load(open(k+'.hierarchy.json'));src=[];cand=[]
  for j,n in enumerate(h['nodes']):
   t=np.array(n['tri']).reshape(-1,3);s=np.concatenate([src[i] for i in n['children']]) if n['children'] else t;src.append(s)
   if not n['children']:continue
   b=boundary(s);c=boundary(t)
   if b is None or c is None or set(zip(b,np.roll(b,-1)))!=set(zip(c,np.roll(c,-1))):continue
   pr=project(P,s,t,b)
   if pr is not None:cand.append((j,len(s),len(t),len(b)))
  print(k,cand, 'saved',sum(a-b for j,a,b,c in cand), 'all',len(d['F']))

