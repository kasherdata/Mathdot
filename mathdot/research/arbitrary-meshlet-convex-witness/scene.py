import numpy as np,json,math
from collections import defaultdict
K=['carved','torus','lobes'];FOV=300.;W=384;NEAR=.08;PIX=.75
def box(a,b):
 v=np.array([[a[0],a[1],a[2]],[b[0],a[1],a[2]],[a[0],b[1],a[2]],[b[0],b[1],a[2]],[a[0],a[1],b[2]],[b[0],a[1],b[2]],[a[0],b[1],b[2]],[b[0],b[1],b[2]]])
 faces=[[0,2,3,1],[4,5,7,6],[0,1,5,4],[2,6,7,3],[0,4,6,2],[1,3,7,5]]
 P=[];N=[];T=[]
 for q in faces:
  x=v[q];n=np.cross(x[2]-x[0],x[1]-x[0]);n/=np.linalg.norm(n)
  if n@(x.mean(0)-v.mean(0))<0:x=x[::-1];n=-n
  j=len(P);P.extend(x);N.extend([n]*4);T.extend([[j,j+1,j+2],[j,j+2,j+3]])
 return np.array(P),np.array(N),np.array(T),[v[q]for q in faces]
walls=[box(np.array([-.38,-.95,-.01]),np.array([.38,-.78,1.02])),box(np.array([-2.1,1.35,-.01]),np.array([-1.5,1.55,.97]))]
def corners(lo,hi):return np.array([[x,y,z]for x in [lo[0],hi[0]]for y in [lo[1],hi[1]]for z in [lo[2],hi[2]]])
def rot(a):a=np.radians(a);return np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
INST=[(0,[-1.4,0,.56],1.0,11),(1,[0,.05,.55],1.05,25),(2,[1.4,.20,.52],1.0,-12),(2,[-1.65,3.1,.60],1.1,48),(0,[.0,3.0,.6],1.1,-24),(1,[1.7,3.2,.5],.92,77)]
INST=[(k,np.array(t),s,rot(a))for k,t,s,a in INST]
cams=[]
for x,y,z in [(-1.6,-3.8,1.2),(-1.0,-3.8,1.2),(-.4,-3.8,1.2),(.2,-3.8,1.2),(.8,-3.8,1.2),(1.4,-3.8,1.2),(1.4,-6.,1.5),(1.4,-9.,1.9)]:
 eye=np.array([x,y,z]);target=np.array([0,.9,.5]);d=target-eye;d/=np.linalg.norm(d);right=np.cross(d,[0,0,1]);right/=np.linalg.norm(right);up=np.cross(right,d)
 cams.append((eye,np.stack([right,up,d],1)))
class Object:
 def __init__(self,k):
  d=np.load(K[k]+'.npz');self.P=d['P'];self.N=d['N'];self.F=d['F'];H=json.load(open(K[k]+'.safehier.json'));C=json.load(open(K[k]+'.cert.json'));pad=json.load(open(K[k]+'.paddedhier.json'))
  for aa,bb in zip(H['nodes']+H['lods'],pad['nodes']+pad['lods']):
   assert aa['tri']==bb['tri'] and aa['refs']==bb['refs'];aa['tri_bytes']=bb['tri_bytes']
  self.root=H['root'];self.nodes=[];self.lods=[]
  src=[]
  for n,c in zip(H['nodes'],C['nodes']):
   t=np.array(n['tri']).reshape(-1,3);s=np.concatenate([src[j]for j in n['children']])if n['children'] else t;src.append(s)
   q=self.P[np.unique(s)];n.update(c);n['tri']=t;n['vid']=set(t.ravel());n['corners']=corners(q.min(0),q.max(0));n['children']=list(n['children']);self.nodes.append(n)
  for n,c in zip(H['lods'],C['lods']):
   n.update(c);t=np.array(n['tri']).reshape(-1,3);n['tri']=t;n['vid']=set(t.ravel());n['corners']=corners(self.P.min(0),self.P.max(0))
   # Source whole-object sphere from root, never selected coarse vertices only.
   n['sphere']=self.nodes[self.root]['sphere'];self.lods.append(n)
  self.meta_tree=sum(64+4*len(n['children'])for n in self.nodes);self.meta_lod=64*len(self.lods)
  self.disk_tree=12*len(self.P)+self.meta_tree+sum(self.geombytes(n) for n in self.nodes)
  self.disk_lod=12*len(self.P)+self.meta_lod+sum(self.geombytes(n) for n in self.lods)
 @staticmethod
 def geombytes(n):return n['tri_bytes']+4*n['refs']+64*n['meshlets']
O=[Object(k)for k in range(3)]
def trans(q,ii):k,t,s,R=INST[ii];return q@R.T*s+t
def proj(q,cam):
 eye,B=cam;p=(q-eye)@B;return p
def projected(p):return p[:,:2]*FOV/p[:,2:3]
def visibility(n,ii,cam,occ=True):
 p=proj(trans(n['corners'],ii),cam);z=p[:,2]
 # Conservative source AABB frustum.
 if np.max(z)<NEAR or any(np.all(sign*p[:,dim]>W/(2*FOV)*z+1e-9)for dim in [0,1]for sign in [-1,1]):return 'frustum'
 if not occ or np.min(z)<=NEAR:return 'visible'
 u=projected(p)
 for wall in walls:
  for poly in wall[3]:
   q=proj(poly,cam)
   if np.min(q[:,2])<=NEAR or np.min(z)<=np.max(q[:,2])+1e-5:continue
   v=projected(q);dv=np.roll(v,-1,axis=0)-v
   cross=dv[:,0,None]*(u[None,:,1]-v[:,1,None])-dv[:,1,None]*(u[None,:,0]-v[:,0,None])
   if np.all(cross>1e-5) or np.all(cross< -1e-5):return 'occluded'
 return 'visible'
def project_error(n,ii,cam,method):
 k,t,s,R=INST[ii];center=proj(trans(np.array([n['sphere'][:3]]),ii),cam)[0];rad=n['sphere'][3]*s
 depth=center[2]-rad
 if method.endswith('heuristic'):e=n['heuristic']
 elif method=='tree_normal':e=n['normal_bound'] if n['normal_bound'] is not None else float('inf')
 else:e=n['bound']
 if e==0:return 0.
 if depth<=NEAR:return float('inf')
 transverse=np.linalg.norm(center[:2])+rad
 return float(FOV*e*s/depth*np.sqrt(1+(transverse/depth)**2))
def rep(ii,j,tree):
 return O[INST[ii][0]].nodes[j]if tree else O[INST[ii][0]].lods[j]
def children(ii,j,tree):
 return rep(ii,j,tree)['children'] if tree else ([j-1]if j>0 else [])
def residency(active,tree):
 # Unique per object vertices and node or LOD representation, sharing across actual identical object instances.
 reps={(INST[i][0],j)for i,j in active};verts=defaultdict(set);geom=0
 for k,j in reps:
  n=O[k].nodes[j]if tree else O[k].lods[j];verts[k]|=n['vid'];geom+=O[k].geombytes(n)
 meta=sum(o.meta_tree if tree else o.meta_lod for o in O)
 return meta+geom+12*sum(map(len,verts.values())),reps,verts
def select(cam,method,budget,occ=True):
 tree=method.startswith('tree');active=[];culls=defaultdict(int)
 for i,(k,*_)in enumerate(INST):
  j=O[k].root if tree else len(O[k].lods)-1
  v=visibility(rep(i,j,tree),i,cam,occ)
  if v=='visible':active.append((i,j))
  else:culls[v]+=len(rep(i,j,tree)['tri'])
 # Refine highest projected error, greedily fit resident budget. If node or child hidden, exact source cull.
 while True:
  choices=[]
  for i,j in active:
   ch=children(i,j,tree)
   if ch:
    er=project_error(rep(i,j,tree),i,cam,method)
    if er>PIX:choices.append((er,i,j,ch))
  if not choices:break
  choices.sort(reverse=True,key=lambda a:a[0]);done=False
  for e,i,j,ch in choices:
   keep=[(u,v)for u,v in active if (u,v)!=(i,j)];hidden=[]
   for v in ch:
    vis=visibility(rep(i,v,tree),i,cam,occ)
    if vis=='visible':keep.append((i,v))
    else:hidden.append((vis,len(rep(i,v,tree)['tri'])))
   mem,*_=residency(keep,tree)
   if mem<=budget:
    active=keep
    for kind,n in hidden:culls[kind]+=n
    done=True;break
  if not done:break
 mem,reps,verts=residency(active,tree);err=[project_error(rep(i,j,tree),i,cam,method)for i,j in active]
 # Infinite unresolved cert is explicit JSON null.
 return active,dict(bytes=mem,tris=sum(len(rep(i,j,tree)['tri'])for i,j in active),active=len(active),maxerr=max(err,default=0)if np.isfinite(max(err,default=0))else None,above=sum(e>PIX for e in err),culls=dict(culls)),reps,verts
def ref_full(cam,cull=False):
 a=[];c=defaultdict(int)
 for i,(k,*_)in enumerate(INST):
  for j,n in enumerate(O[k].nodes):
   if n['children']:continue
   v=visibility(n,i,cam,True)if cull else 'visible'
   if v=='visible':a.append((i,j))
   else:c[v]+=len(n['tri'])
 return a,c
def mesh(active,tree):
 P=[];N=[];T=[];off=0
 for i,j in active:
  k,t,s,R=INST[i];o=O[k];n=rep(i,j,tree);tri=n['tri'];ids=np.unique(tri);inv=np.full(len(o.P),-1,int);inv[ids]=np.arange(len(ids))+off
  P.append(trans(o.P[ids],i));N.append(o.N[ids]@R.T);T.append(inv[tri]);off+=len(ids)
 for p,n,t,_ in walls:P.append(p);N.append(n);T.append(t+off);off+=len(p)
 return np.concatenate(P),np.concatenate(N),np.concatenate(T)
def write(f,label,P,n,t):
 f.write(f'{label} {len(P)} {len(t)}\n');np.savetxt(f,np.column_stack([P,n]),fmt='%.10g');np.savetxt(f,t,fmt='%d')
if __name__=='__main__':
 print(json.dumps(dict(scene=True,objects=[dict(kind=K[k],nodes=len(o.nodes),source_tris=len(o.F),tree_disk=o.disk_tree,lod_disk=o.disk_lod,tree_meta=o.meta_tree,lod_meta=o.meta_lod)for k,o in enumerate(O)])),flush=True)
 prev={}
 for frame,cam in enumerate(cams):
  eye,B=cam;ref,_=ref_full(cam,False);culled,cul=ref_full(cam,True)
  with open(f'frame{frame}.txt','w')as f:
   f.write(' '.join(map(str,np.r_[eye,B.ravel()]))+'\n')
   write(f,'ref',*mesh(ref,True));write(f,'cull_full',*mesh(culled,True))
   for method in ['tree_heuristic','tree_cert','tree_normal','lod_heuristic','lod_cert']:
    for budget in [160*1024,320*1024]:
     a,r,reps,verts=select(cam,method,budget)
     tree=method.startswith('tree');key=method+str(budget)
     pr,pv=prev.get(key,(set(),{}))
     r['new_vertex_bytes']=12*sum(len(v-pv.get(k,set()))for k,v in verts.items())
     r['new_geometry_bytes']=sum(O[k].geombytes(O[k].nodes[j]if tree else O[k].lods[j])for k,j in reps-pr)
     prev[key]=(reps,verts)
     label=method+str(budget//1024);write(f,label,*mesh(a,tree))
     print(json.dumps(dict(frame=frame,method=method,budget=budget,**r)),flush=True)
   # Occlusion-only delta for candidate at same generous budget (frustum-only).
   a,r,*_=select(cam,'tree_cert',320*1024,False)
   print(json.dumps(dict(frame=frame,method='tree_cert_no_occ',budget=320*1024,**r,full_cull=dict(cul),full_unculled=sum(len(rep(i,j,True)['tri'])for i,j in ref))),flush=True)
