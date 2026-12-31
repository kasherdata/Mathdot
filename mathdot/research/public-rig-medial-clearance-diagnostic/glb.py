"""Small independent GLB reader for two pinned public assets only.
Triangles, one skin/mesh, non-sparse accessors, LINEAR animations, TRS; reject other formats.
"""
import json,struct,numpy as np
from pathlib import Path
from scipy.spatial.transform import Rotation,Slerp
DT={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}
N={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
class Model:
 def __init__(self,path):
  b=Path(path).read_bytes();magic,v,n=struct.unpack('<4sII',b[:12]);assert magic==b'glTF' and v==2 and n==len(b)
  a,t=struct.unpack('<I4s',b[12:20]);assert t==b'JSON';self.j=json.loads(b[20:20+a]);l,t=struct.unpack('<I4s',b[20+a:28+a]);assert t==b'BIN\0';self.bin=b[28+a:28+a+l]
  j=self.j;self.nodes=j['nodes'];self.parent={}
  for k,n in enumerate(self.nodes):
   for c in n.get('children',[]):assert c not in self.parent;self.parent[c]=k
  assert len(j['skins'])==1 and len(j['meshes'])==1 and len(j['meshes'][0]['primitives'])==1
  self.skin=j['skins'][0];self.joints=self.skin['joints'];self.jmap={n:i for i,n in enumerate(self.joints)}
  self.ib=self.acc(self.skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
  self.bind=np.linalg.inv(self.ib)
  p=j['meshes'][0]['primitives'][0];assert p.get('mode',4)==4
  a=p['attributes'];self.V=self.acc(a['POSITION']).astype(float);self.J=self.acc(a['JOINTS_0']).astype(int);self.W=self.acc(a['WEIGHTS_0']).astype(float)
  self.F=(self.acc(p['indices']).astype(int).reshape(-1,3) if 'indices' in p else np.arange(len(self.V)).reshape(-1,3))
  self.Vh=np.c_[self.V,np.ones(len(self.V))]
  self.default=self.locals();self.G=self.globals(self.default)
 def acc(self,i):
  a=self.j['accessors'][i];assert 'sparse' not in a and 'bufferView' in a
  v=self.j['bufferViews'][a['bufferView']];assert v.get('buffer',0)==0
  dt=np.dtype(DT[a['componentType']]);k=N[a['type']];stride=v.get('byteStride',k*dt.itemsize)
  off=v.get('byteOffset',0)+a.get('byteOffset',0);n=a['count']
  x=np.ndarray((n,k),dt,buffer=self.bin,offset=off,strides=(stride,dt.itemsize)).copy()
  if a.get('normalized',False) and dt.kind in 'iu':
   info=np.iinfo(dt);x=np.maximum(-1,x.astype(float)/info.max)
  return x
 def locals(self,override=None):
  override=override or {};L=[]
  for i,n in enumerate(self.nodes):
   if 'matrix' in n:
    assert i not in override;M=np.array(n['matrix'],float).reshape(4,4).T
   else:
    q=dict(n);q.update(override.get(i,{}))
    T=np.array(q.get('translation',[0,0,0]));R=Rotation.from_quat(q.get('rotation',[0,0,0,1])).as_matrix();S=np.array(q.get('scale',[1,1,1]))
    M=np.eye(4);M[:3,:3]=R*S[None,:];M[:3,3]=T
   L.append(M)
  return np.array(L)
 def globals(self,L):
  memo={}
  def g(i):
   if i not in memo:memo[i]=(g(self.parent[i])@L[i] if i in self.parent else L[i])
   return memo[i]
  return np.array([g(i) for i in range(len(L))])
 def skinning(self,G,ib=None):
  if ib is None:ib=self.ib
  M=G[self.joints]@ib
  return np.einsum('vi,vijk,vk->vj',self.W,M[self.J],self.Vh)[:,:3]
 def animation(self,idx,t):
  a=self.j['animations'][idx];over={}
  for c in a['channels']:
   target=c['target'];node=target['node'];path=target['path'];sm=a['samplers'][c['sampler']]
   assert sm.get('interpolation','LINEAR')=='LINEAR' and path in ['translation','rotation','scale']
   ts=self.acc(sm['input']).ravel();vs=self.acc(sm['output']).astype(float)
   time=float(np.clip(t,ts[0],ts[-1]))
   if path=='rotation':q=Rotation.from_quat(vs);val=Slerp(ts,q)([time]).as_quat()[0]
   else:val=np.array([np.interp(time,ts,vs[:,i]) for i in range(vs.shape[1])])
   over.setdefault(node,{})[path]=val
  return self.locals(over)
 def times(self,idx):
  a=self.j['animations'][idx];return min(self.acc(s['input']).min() for s in a['samplers']),max(self.acc(s['input']).max() for s in a['samplers'])
 def corrected(self,local,node,delta):
  # Explicit hypothetical rest-global pivot translation, preserve all other rest-global joint matrices.
  # Recompute local offsets from IBM-defined bind matrices, not default pose animation.
  # Use exact local translation compensation on joint & immediate children; keep rotation/scale channels.
  j=self.jmap[node];p=self.parent.get(node)
  assert p in self.jmap
  delta=np.asarray(delta)
  L=local.copy()
  # Parent bind basis converts global delta to translations in parent child-local frame.
  L[node,:3,3]+=np.linalg.solve(self.bind[self.jmap[p],:3,:3],delta)
  # Child rest-local translation changes by negative joint global delta in inverse original joint basis.
  for child in self.nodes[node].get('children',[]):
   assert child in self.jmap
   L[child,:3,3]-=np.linalg.solve(self.bind[j,:3,:3],delta)
  B=self.bind.copy();B[j,:3,3]+=delta
  return self.globals(L),np.linalg.inv(B)
 def bind_local(self):
  # Build a node-local pose whose skeleton joint globals equal inverse bind matrices.
  # Non-joint ancestors remain in original default; this is admissible for these two assets only.
  L=self.default.copy();G=self.G.copy()
  for j,b in zip(self.joints,self.bind):G[j]=b
  for j,b in zip(self.joints,self.bind):
   p=self.parent.get(j);L[j]=np.linalg.solve(G[p],b) if p is not None else b
  return L
if __name__=='__main__':
 import sys
 for path in sys.argv[1:]:
  m=Model(path);V=m.skinning(m.G);D=np.linalg.norm(V-m.V,axis=1);B=m.globals(m.bind_local());err=np.max(np.linalg.norm(B[m.joints]-m.bind,axis=(1,2)))
  v=m.skinning(B)
  print(Path(path).stem,len(m.V),len(m.F),len(m.joints),'bbox',np.ptp(m.V,axis=0),'default difference bbox ratio max',D.max()/np.linalg.norm(np.ptp(m.V,axis=0)),'bind reconstruction matrix max',err,'rest skin max',np.linalg.norm(v-m.V,axis=1).max(),'weights',np.min(m.W.sum(1)),np.max(m.W.sum(1)))
