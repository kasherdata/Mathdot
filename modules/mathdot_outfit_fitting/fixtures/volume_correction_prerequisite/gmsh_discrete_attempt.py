import ctypes as C, json, pathlib, hashlib, itertools, collections, numpy as np
L=C.CDLL('libgmsh.so.4.13')
I=C.c_int; Z=C.c_size_t; D=C.c_double; P=C.POINTER; V=C.c_void_p; S=C.c_char_p
def make(n,types,r=None):
 f=getattr(L,n); f.argtypes=types+[P(I)]; f.restype=r
 def call(*args):
  err=I(); out=f(*args,C.byref(err))
  if err.value: raise RuntimeError((n,err.value))
  return out
 return call
initialize=make('gmshInitialize',[I,P(S),I,I]); finalize=make('gmshFinalize',[])
add=make('gmshModelAdd',[S]); remove=make('gmshModelRemove',[])
discrete=make('gmshModelAddDiscreteEntity',[I,I,P(I),Z],I)
addnodes=make('gmshModelMeshAddNodes',[I,I,P(Z),Z,P(D),Z,P(D),Z])
addelems=make('gmshModelMeshAddElementsByType',[I,I,P(Z),Z,P(Z),Z])
generate=make('gmshModelMeshGenerate',[I]); option=make('gmshOptionSetNumber',[S,D])
getnodes=make('gmshModelMeshGetNodes',[P(P(Z)),P(Z),P(P(D)),P(Z),P(P(D)),P(Z),I,I,I,I])
getelems=make('gmshModelMeshGetElementsByType',[I,P(P(Z)),P(Z),P(P(Z)),P(Z),I,Z,Z])
L.gmshFree.argtypes=[V];L.gmshFree.restype=None
def take(ptr,n):
 a=np.ctypeslib.as_array(ptr,shape=(n.value,)).copy() if n.value else np.empty(0)
 if ptr: L.gmshFree(ptr)
 return a
def arr(x,t): return np.ascontiguousarray(x).ctypes.data_as(P(t))
def nodes():
 ids=P(Z)();ni=Z(); p=P(D)();np_=Z();q=P(D)();nq=Z()
 getnodes(C.byref(ids),C.byref(ni),C.byref(p),C.byref(np_),C.byref(q),C.byref(nq),-1,-1,0,0)
 a,b=take(ids,ni),take(p,np_).reshape(-1,3);take(q,nq)
 return a,b
def elems(typ,tag,width):
 ids=P(Z)();ni=Z(); p=P(Z)();np_=Z()
 getelems(typ,C.byref(ids),C.byref(ni),C.byref(p),C.byref(np_),tag,0,1)
 return take(ids,ni),take(p,np_).reshape(-1,width)
root=pathlib.Path('outfit-exact-weight-audit/modules/mathdot_outfit_fitting/fixtures')
names=['A_base','B_tall_lean','C_short_broad','D_upper_broad','E_fuller_mid']
initialize(0,None,0,0)
try:
 option(b'General.NumThreads',1)
 option(b'Mesh.MeshOnlyEmpty',1);option(b'Mesh.ElementOrder',1)
 for name in names:
  raw=(root/(name+'.json')).read_bytes();d=json.loads(raw)
  v=np.array(d['vertices'],np.float64); f=np.array(d['triangles_clockwise'],np.uint64); ff=np.ascontiguousarray(f[:,[0,2,1]]+1)
  ids=np.arange(1,len(v)+1,dtype=np.uint64);faceids=np.arange(1,len(f)+1,dtype=np.uint64)
  try:
   add(name.encode());surface=discrete(2,1,None,0);volume=discrete(3,1,(I*1)(surface),1)
   addnodes(2,surface,arr(ids,Z),ids.size,arr(v,D),v.size,None,0)
   addelems(surface,2,arr(faceids,Z),faceids.size,arr(ff,Z),ff.size)
   generate(3)
   ni,xyz=nodes(); fi,fs=elems(2,surface,3);ti,ts=elems(4,volume,4)
   order=np.argsort(ni);ni=ni[order];xyz=xyz[order]
   assert np.array_equal(ni,np.arange(1,len(ni)+1,dtype=np.uint64)),'node tags noncontiguous'
   co_equal=np.array_equal(xyz[:len(v)],v); fsort=np.argsort(fi)
   faces_equal=np.array_equal(fi[fsort],faceids) and np.array_equal(fs[fsort],ff)
   orig={tuple(sorted(x)) for x in ff}; counts=collections.Counter(tuple(sorted(t[j] for j in comb)) for t in ts for comb in itertools.combinations(range(4),3))
   boundary={k for k,n in counts.items() if n==1}; nonman=sum(n>2 for n in counts.values())
   tet=xyz[ts.astype(np.int64)-1]; mat=tet[:,1:]-tet[:,:1];det=np.linalg.det(mat)
   tri=v[f.astype(int)];origvol=-np.einsum('ij,ij->i',tri[:,0],np.cross(tri[:,1],tri[:,2])).sum()/6
   tetvol=np.sum(det)/6
   scaled=det/np.prod(np.linalg.norm(mat,axis=2),axis=1)
   print('GMSH',name,'nodes',len(ni),'T',len(ts),'X_exact',co_equal,'source_F_exact',faces_equal,'boundary_missing',len(orig-boundary),'boundary_extra',len(boundary-orig),'nonman',nonman,'negative',int(np.sum(det<=0)),'min_det',float(det.min()),'min_scaled',float(scaled.min()),'vol',tetvol,'relvol',abs(tetvol-origvol)/origvol,flush=True)
   if not (co_equal and faces_equal and orig==boundary and nonman==0 and np.all(det>0) and abs(tetvol-origvol)/origvol<=1e-9):
    print('REFUSE',name,'boundary or positive volume gate',flush=True); continue
   M=np.transpose(mat,(0,2,1)); inv=np.linalg.inv(M); a=tet[:,0]
   anchors=[];bad=[]
   for b in d['bones']:
    for t in (.25,.5,.75):
     p=(1-t)*np.array(b['head'])+t*np.array(b['tail']);w=np.einsum('tij,tj->ti',inv,p-a); w=np.column_stack((1-w.sum(1),w)); m=w.min(1); best=int(m.argmax())
     if m[best]<-1e-10: bad.append((b['name'],t,float(m[best])))
     else:
      err=np.linalg.norm((w[best,:,None]*tet[best]).sum(0)-p);anchors.append((b['name'],t,float(m[best]),float(err)))
   print('GMSH_ANCHORS',name,'pass',len(anchors),'bad',bad,'min_bc',min((x[2] for x in anchors),default=0),'max_recon',max((x[3] for x in anchors),default=0),'max_cond',np.linalg.cond(M).max(),flush=True)
  except Exception as e:
   print('REFUSE',name,repr(e),flush=True)
  finally:
   remove()
finally:finalize()
