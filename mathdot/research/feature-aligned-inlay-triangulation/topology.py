"""Independent topology/represented-exact orientation audit of actual native and locally repaired inlay meshes."""
import os,sys,json,ctypes as C,hashlib
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from author_v3 import build,grid,meshopt,local_repair,B
root=os.path.dirname(__file__);mo=C.CDLL(root+'/meshopt.so');mo.simplify.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.c_void_p,C.c_void_p,C.c_void_p,C.c_size_t,C.POINTER(C.c_float)];mo.simplify.restype=C.c_size_t
def check(mesh):
 v,t=mesh;q=v[:,:2].astype(float);scale=2**24;z=np.rint(q*scale).astype(np.int64)
 assert np.array_equal(z/scale,q)
 p=z[t];cr=(p[:,1,0]-p[:,0,0])*(p[:,2,1]-p[:,0,1])-(p[:,1,1]-p[:,0,1])*(p[:,2,0]-p[:,0,0])
 es=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]);und=np.sort(es,axis=1);u,inv,c=np.unique(und,return_inverse=True,return_counts=True,axis=0);ori=np.bincount(inv,weights=np.where(es[:,0]<es[:,1],1,-1))
 b=u[c==1];expected=np.sort(np.stack([np.arange(len(B)),np.roll(np.arange(len(B)),-1)],1),axis=1)
 active=np.unique(t);idx=np.full(len(v),-1,np.int32);idx[active]=np.arange(len(active));edge=idx[u]
 ncomp=connected_components(coo_matrix((np.ones(len(edge)),(edge[:,0],edge[:,1])),shape=(len(active),len(active))),directed=False,return_labels=False)
 links=[{} for _ in range(len(active))]
 for a,b0,c0 in idx[t]:
  for i,j,k in ((a,b0,c0),(b0,c0,a),(c0,a,b0)):
   d=links[i];d.setdefault(j,set()).add(k);d.setdefault(k,set()).add(j)
 bad=0
 border=set(idx[np.arange(len(B))])
 for i,d in enumerate(links):
  deg=[len(x) for x in d.values()];expect=2 if i in border else 0
  if deg.count(1)!=expect or any(x not in (1,2) for x in deg):bad+=1;continue
  stack=[next(iter(d))];seen=set()
  while stack:
   j=stack.pop()
   if j in seen:continue
   seen.add(j);stack.extend(d[j]-seen)
  if len(seen)!=len(d):bad+=1
 return {'V':len(active),'E':len(u),'F':len(t),'chi':len(active)-len(u)+len(t),'components':int(ncomp),'nonmanifold_edges':int(np.sum(c>2)),'internal_orient_error':int(np.count_nonzero((c==2)&(ori!=0))),'border_same':set(map(tuple,b))==set(map(tuple,expected)),'bad_vertex_links':bad,'negative_exact':int(np.sum(cr<0)),'zero_exact':int(np.sum(cr==0)),'min_positive_cross_integer':int(np.min(cr[cr>0])),'index_sha256':hashlib.sha256(t.tobytes()).hexdigest()}
rows=[]
for m,target in [(0,65138),(1,62412)]:
 fine=build(grid(512),m);raw,a=meshopt(fine,target,m,mo);local,b=local_repair(raw);r={'motif':m,'raw':check(raw),'local':check(local),'repair':b};rows.append(r);print(r,flush=True)
json.dump(rows,open(sys.argv[1]+'/topology.json','w'),indent=2)
