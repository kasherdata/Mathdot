import sys,ctypes as C,numpy as np
R=__import__('os').environ['DOTS_CURVE_LOD']  # mathdot/research/nested-curve-lod-geomorph of that branch, built;sys.path.insert(0,R)
import run as r
from morph import rings,reframe,indices
from author import shape
L=C.CDLL('./w.so')
for f in(L.simp,L.upd):f.restype=C.c_size_t
P=C.c_void_p;S=C.c_size_t;L.simp.argtypes=[P,P,S,P,S,P,P,S,C.c_uint,P];L.upd.argtypes=[P,S,P,S,P,P,S,C.c_uint,P]
W=np.ones(3,np.float32)
t,i,_=shape(2);comp=[reframe(a)[0] for a in rings(t,i,16).values()]
def soup(list_):
 return np.concatenate([a.reshape(-1,6)[indices(a)] for a in list_]).astype(np.float32)
fine=soup(comp);V=np.concatenate([a.reshape(-1,6) for a in comp]).astype(np.float32)
o=0;F=[]
for a in comp:F.append(indices(a)+o);o+=a.shape[0]*a.shape[1]
F=np.concatenate(F).astype(np.uint32).ravel()
p=np.ascontiguousarray(V[:,:3]);n=np.ascontiguousarray(V[:,3:])
def godot(target):
 cur=F.copy()
 while len(cur)//3>target:
  tt=max(target,len(cur)//6);d=np.empty_like(cur);e=C.c_float()
  k=L.simp(d.ctypes.data,cur.ctypes.data,len(cur),p.ctypes.data,len(p),n.ctypes.data,W.ctypes.data,tt*3,1|2|8,C.byref(e))
  if k>=len(cur)*.98:break
  cur=d[:k].copy()
 return V[cur.reshape(-1,3)]
def moved(target):
 cur=F.copy();q=p.copy();m=n.copy();e=C.c_float()
 k=L.upd(cur.ctypes.data,len(cur),q.ctypes.data,len(q),m.ctypes.data,W.ctypes.data,target*3,0,C.byref(e))
 m/=np.maximum(np.linalg.norm(m,axis=1,keepdims=True),1e-9)
 return np.concatenate([q,m],1)[cur[:k].reshape(-1,3)]
def put(k,x):
 x=np.ascontiguousarray(x,np.float32);z=np.zeros(len(x),np.int32);assert r.lib.set_mesh(k,x.ctypes.data,z.ctypes.data,len(x))>0
put(2,fine)
views=[(az,el,d,az+40,30) for d in(4.4,8.,14.) for az,el in((15,18),(80,-10),(140,40),(230,5))]
N=192;ref=[r.down(r.render(2,v,N,3,True),N,3) for v in views]
imgs={}
for name,cv in(('half',lambda a:a[::2,::2]),('u4v2',lambda a:a[::4,::2]),('quarter',lambda a:a[::4,::4])):
 c=soup([cv(a) for a in comp]);T=len(c)
 for lab,m in(('dots curve',c),('godot',godot(T)),('meshopt moving vertices',moved(T))):
  put(0,m);out=[]
  for v,f in zip(views,ref):
   x=r.down(r.render(0,v,N,3,True),N,3);out.append(r.metric(x,f))
   if v is views[0]:imgs[name,lab]=x[0]
  print(name,lab,len(m),'rms by distance',[round(float(np.mean([o['rgb_RMS'] for o in out[j:j+4]])),4) for j in(0,4,8)],'outline',[round(float(np.mean([o['coverage_IoU'] for o in out[j:j+4]])),4) for j in(0,4,8)],flush=True)
labs=['dots curve','godot','meshopt moving vertices']
# close render for looking
v=(15,18,4.4,55,30);rows=[];
f=r.down(r.render(2,v,384,3,True),384,3)[0]
for name,cv in(('half',lambda a:a[::2,::2]),('u4v2',lambda a:a[::4,::2]),('quarter',lambda a:a[::4,::4])):
 c=soup([cv(a) for a in comp]);row=[f]
 for m in(c,godot(len(c)),moved(len(c))):put(0,m);row.append(r.down(r.render(0,v,384,3,True),384,3)[0])
 rows.append(row)
r.sheet(rows,['Full 304,256 triangles','Dots: thin along curves','Godot today','meshoptimizer, may move points'],['76,064 triangles','38,032 triangles','19,016 triangles'],'cmp.jpg',384,'Dots own ring ornament, same triangle count in each row (drawn on the CPU)')
