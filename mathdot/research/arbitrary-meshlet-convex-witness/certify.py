import numpy as np,json,math,time
from scipy.spatial import cKDTree
from generate import unit
def normals(T):return unit(np.cross(T[:,2]-T[:,0],T[:,1]-T[:,0]))
def dists(S,T):
 # S [B,3,3], T [B,K,3,3]. Distance of each of three source vertices to each candidate triangle.
 p=S[:,None,:,:];a=T[:,:,0,None,:];b=T[:,:,1,None,:];c=T[:,:,2,None,:]
 ab=b-a;ac=c-a;ap=p-a
 dot=lambda x,y:np.sum(x*y,axis=-1)
 d00=dot(ab,ab);d01=dot(ab,ac);d11=dot(ac,ac);d20=dot(ap,ab);d21=dot(ap,ac)
 den=d00*d11-d01*d01;safe=np.where(den>1e-30,den,1.0)
 u=(d11*d20-d01*d21)/safe;v=(d00*d21-d01*d20)/safe
 proj=a+u[...,None]*ab+v[...,None]*ac;ds=dot(p-proj,p-proj)
 inside=(den>1e-30)&(u>=0)&(v>=0)&(u+v<=1)
 def seg(a,b):
  d=b-a;t=np.clip(dot(p-a,d)/np.maximum(dot(d,d),1e-30),0,1);q=a+t[...,None]*d;return dot(p-q,p-q)
 other=np.minimum.reduce([seg(a,b),seg(b,c),seg(c,a)])
 return np.sqrt(np.maximum(0,np.where(inside,ds,other)))
def evaluate(S,nS,T,nT,tree,K=8):
 vals=[];nv=[];sample=[]
 for a in range(0,len(S),256):
  s=S[a:a+256];n=nS[a:a+256];queries=np.concatenate([s.mean(1)[:,None,:],s],axis=1)
  K2=min(K,len(T));idx=tree.query(queries.reshape(-1,3),k=K2)[1]
  idx=idx.reshape(len(s),4*K2)
  d=dists(s,T[idx]);mx=d.max(axis=2)
  vals.append(mx.min(axis=1))
  angle=np.einsum('bki,bi->bk',nT[idx],n)>=np.cos(np.radians(45))
  nv.append(np.where(angle,mx,np.inf).min(axis=1))
  sample.append(d.min(axis=1).max(axis=1))
 return np.concatenate(vals),np.concatenate(nv),np.concatenate(sample)
def side(S,T):
 nS=normals(S);nT=normals(T);tree=cKDTree(T.mean(1))
 b,bn,sv=evaluate(S,nS,T,nT,tree)
 edge=np.max(np.linalg.norm(S-np.roll(S,1,axis=1),axis=2),axis=1)
 conventional=float(np.max(sv+edge)) # vertex cover radius <= max edge; conservative but loose.
 initial=float(b.max());sample=float(sv.max());goal=max(.0012,sample*1.2)
 keep=[];keepn=[];splits=0
 for dep in range(3):
  if dep:
   b,bn,sv=evaluate(S,nS,T,nT,tree);sample=max(sample,float(sv.max()))
  mask=(b>goal)|(~np.isfinite(bn))|(bn>goal)
  if dep==2:mask[:]=False
  # Avoid huge subdivision for normal mismatch unlikely to change on a tiny source face.
  edge=np.max(np.linalg.norm(S-np.roll(S,1,axis=1),axis=2),axis=1)
  mask&=(edge>.001)
  keep.extend(b[~mask]);keepn.extend(bn[~mask])
  S=S[mask];nS=nS[mask]
  if not len(S):break
  splits+=len(S);A=S[:,0];B=S[:,1];C=S[:,2];ab=(A+B)/2;bc=(B+C)/2;ca=(C+A)/2
  S=np.stack([np.stack([A,ab,ca],1),np.stack([ab,B,bc],1),np.stack([ca,bc,C],1),np.stack([ab,bc,ca],1)],1).reshape(-1,3,3);nS=np.repeat(nS,4,axis=0)
 return dict(bound=float(max(keep)),normal_bound=float(max(keepn)) if np.isfinite(max(keepn)) else None,initial=initial,cover=conventional,sample=sample,splits=splits)
def same(a,b):
 # Fast identity test oriented triangle sets (vertex IDs, cyclic order immaterial for geometric normals if winding consistent).
 if len(a)!=len(b):return False
 def canon(t):
  k=np.argmin(t,axis=1);t=t[np.arange(len(t))[:,None],(k[:,None]+np.arange(3))%3]
  return t[np.lexsort((t[:,2],t[:,1],t[:,0]))]
 return np.array_equal(canon(a),canon(b))
def cert(P,S,T):
 if same(S,T):return dict(bound=0.,normal_bound=0.,cover=0.,sample=0.,splits=0,initial=0.)
 a=side(P[S],P[T]);b=side(P[T],P[S])
 return dict(bound=max(a['bound'],b['bound']),normal_bound=max(a['normal_bound'],b['normal_bound'])if a['normal_bound'] is not None and b['normal_bound'] is not None else None,cover=max(a['cover'],b['cover']),sample=max(a['sample'],b['sample']),splits=a['splits']+b['splits'],initial=max(a['initial'],b['initial']))
if __name__=='__main__':
 for k in ['carved','torus','lobes']:
  d=np.load(k+'.npz');P=d['P'];F=d['F'];H=json.load(open(k+'.hierarchy.json'))
  srcs=[];out=[];maxsphere=0;subsetfail=0;start=time.time()
  for i,n in enumerate(H['nodes']):
   t=np.array(n['tri']).reshape(-1,3);s=np.concatenate([srcs[j] for j in n['children']]) if n['children'] else t
   srcs.append(s);assert len(s)==n['source_tris']
   if n['children']:
    u=np.unique(np.concatenate([np.array(H['nodes'][j]['tri'])for j in n['children']]))
    if not np.all(np.isin(np.unique(t),u)):subsetfail+=1
   center=np.array(n['sphere'][:3]);rad=n['sphere'][3];err=float(np.max(np.linalg.norm(P[np.unique(s)]-center,axis=1))-rad);maxsphere=max(maxsphere,err)
   q=cert(P,s,t) if n['children'] else dict(bound=0.,normal_bound=0.,cover=0.,sample=0.,splits=0,initial=0.)
   # widen sphere by measured containment difference, plus explicit small tolerance for real-world evaluation.
   n['sphere'][3]=rad+max(0,err)+1e-6
   out.append(q)
   if i%50==0:print(k,i,len(H['nodes']),round(time.time()-start,1),flush=True)
  lod=[]
  for n in H['lods']:
   t=np.array(n['tri']).reshape(-1,3)
   q=cert(P,F,t)
   lod.append(q)
  assert subsetfail==0
  json.dump(dict(nodes=out,lods=lod,sphere_excess=maxsphere,subsetfail=subsetfail),open(k+'.cert.json','w'))
  json.dump(H,open(k+'.safehier.json','w'))
  print('DONE',k,len(H['nodes']),H['levels'],H['fallback'],maxsphere,time.time()-start,flush=True)
