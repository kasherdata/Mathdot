"""Independent exact represented orientation/convex border/native ArrayMesh readback audit."""
import os,sys,struct,json,hashlib
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
ROOT=sys.argv[1];R=os.path.join(ROOT,'native');G=os.path.join(ROOT,'generated')
def parse(path,source=False):
 with open(path,'rb') as f:
  tag,ver,vc,ic,b=struct.unpack('<4sIIII',f.read(20));assert ver==1 and b==100 and vc>0 and ic%3==0
  assert tag==(b'INLY' if source else b'NATV')
  p=np.fromfile(f,dtype='<f4',count=vc*(12 if source else 3)).reshape(vc,-1)[:,:3].copy()
  i=np.fromfile(f,dtype='<u4',count=ic).reshape(-1,3).copy()
  assert f.read()==b'' and np.max(i)<vc and len(p)==vc
 if not source:i=i[:,[0,2,1]].copy() # restore mathematical author CCW convention
 return p,i,b
def ints(q):
 q=q.astype(np.float64)
 for s in range(150):
  v=np.ldexp(q,s)
  if np.array_equal(v,np.rint(v)):
   if np.max(abs(v))<2**30:return v.astype(np.int64),s,False
   return np.array([int(x) for x in v.ravel()],dtype=object).reshape(v.shape),s,True
 raise ValueError('nonfinite or not represented dyadic')
def orientation(z,t):
 neg=zero=0;mn=None
 for start in range(0,len(t),100000):
  p=z[t[start:start+100000]]
  cr=(p[:,1,0]-p[:,0,0])*(p[:,2,1]-p[:,0,1])-(p[:,1,1]-p[:,0,1])*(p[:,2,0]-p[:,0,0])
  neg+=int(np.count_nonzero(cr<0));zero+=int(np.count_nonzero(cr==0));q=cr[cr>0]
  if len(q):mn=int(np.min(q)) if mn is None else min(mn,int(np.min(q)))
 return neg,zero,mn
def boundary(z,b):
 p=z[:b];cross=[]
 for i in range(b):
  a=p[i];bb=p[(i+1)%b];u=bb-a
  for j in range(b):
   if j in (i,(i+1)%b):continue
   q=p[j]-a;cross.append(int(u[0])*int(q[1])-int(u[1])*int(q[0]))
 area=sum(int(p[i,0])*int(p[(i+1)%b,1])-int(p[i,1])*int(p[(i+1)%b,0]) for i in range(b))
 return {'support_checks':len(cross),'nonpositive_support':sum(x<=0 for x in cross),'min_support_integer':min(cross),'signed_area2_integer':area}
def topology(t,b,full_links):
 es=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]);und=np.sort(es,axis=1);u,inv,c=np.unique(und,return_inverse=True,return_counts=True,axis=0);ori=np.bincount(inv,weights=np.where(es[:,0]<es[:,1],1,-1))
 outer=es[c[inv]==1];expected={(i,(i+1)%b) for i in range(b)}
 active=np.unique(t);idx=np.full(int(active.max())+1,-1,np.int32);idx[active]=np.arange(len(active));edge=idx[u]
 ncomp=connected_components(coo_matrix((np.ones(len(edge)),(edge[:,0],edge[:,1])),shape=(len(active),len(active))),directed=False,return_labels=False)
 bad=None
 if full_links:
  links=[{} for _ in active]
  for a,b0,c0 in idx[t]:
   for i,j,k in ((a,b0,c0),(b0,c0,a),(c0,a,b0)):
    d=links[i];d.setdefault(j,set()).add(k);d.setdefault(k,set()).add(j)
  bad=0;border=set(idx[np.arange(b)])
  for i,d in enumerate(links):
   deg=[len(x) for x in d.values()];expect=2 if i in border else 0
   if deg.count(1)!=expect or any(x not in (1,2) for x in deg):bad+=1;continue
   stack=[next(iter(d))];seen=set()
   while stack:
    j=stack.pop()
    if j in seen:continue
    seen.add(j);stack.extend(d[j]-seen)
   if len(seen)!=len(d):bad+=1
 return {'V':len(active),'E':len(u),'F':len(t),'chi':len(active)-len(u)+len(t),'components':int(ncomp),'nonmanifold_edges':int(np.count_nonzero(c>2)),'internal_orient_error':int(np.count_nonzero((c==2)&(ori!=0))),'boundary_directed_ccw_exact':set(map(tuple,outer))==expected,'bad_vertex_links':bad}
rows=[]
for m in range(2):
 for mode in ['fine','raw','repair','uniform','macro']:
  sp,st,b=parse(f'{G}/{m}-{mode}.meshbin',True)
  top=None
  for compressed in [False,True]:
   path=f'{R}/{m}-{mode}'+('-compressed' if compressed else '')+'.res.readback';p,t,b2=parse(path)
   assert b2==b and np.array_equal(st,t)
   z,scale,obj=ints(p[:,:2]);neg,zero,mn=orientation(z,t)
   if not compressed:top=topology(t,b,mode in ['raw','repair'])
   bd=boundary(z,b)
   d={'motif':m,'mode':mode,'compressed':compressed,'vertices':len(p),'triangles':len(t),'position_sha256':hashlib.sha256(p.tobytes()).hexdigest(),'author_index_sha256':hashlib.sha256(t.tobytes()).hexdigest(),'source_positions_exact':bool(np.array_equal(p,sp)),'source_indices_exact':bool(np.array_equal(st,t)),'source_border_xy_exact':bool(np.array_equal(p[:b,:2],sp[:b,:2])),'source_border_xyz_exact':bool(np.array_equal(p[:b],sp[:b])),'denominator_exp':scale,'python_int_cross':obj,'negative_exact':neg,'zero_exact':zero,'min_positive_integer_cross':mn,'boundary':bd,'topology':top}
   d['strict_repaired_chart_gate']=mode=='repair' and neg==zero==0 and bd['nonpositive_support']==0 and top['chi']==1 and top['components']==1 and top['nonmanifold_edges']==top['internal_orient_error']==0 and top['boundary_directed_ccw_exact'] and top['bad_vertex_links']==0 and d['source_border_xyz_exact']
   rows.append(d);print(m,mode,compressed,neg,zero,bd['nonpositive_support'],d['source_border_xyz_exact'],d['strict_repaired_chart_gate'],flush=True)
 for compressed in [False,True]:
  suff="-compressed" if compressed else ""
  a,_,b=parse(f'{R}/{m}-fine{suff}.res.readback');p,_,_=parse(f'{R}/{m}-repair{suff}.res.readback')
  print('common border',m,compressed,np.array_equal(a[:b],p[:b]),np.max(abs(a[:b]-p[:b])),flush=True)
 # same-count raw and repaired position arrays must remain identical
 for compressed in [False,True]:
  suff="-compressed" if compressed else ""
  a,_,_=parse(f'{R}/{m}-raw{suff}.res.readback');p,_,_=parse(f'{R}/{m}-repair{suff}.res.readback');assert np.array_equal(a,p)
assert all(d['strict_repaired_chart_gate'] for d in rows if d['mode']=='repair' and not d['compressed'])
json.dump(rows,open(os.path.join(ROOT,'native-audit.json'),'w'),indent=2)
