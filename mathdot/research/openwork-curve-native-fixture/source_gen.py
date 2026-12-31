"""Reproduce exact original openwork geometry and native-call QEM target-count source arrays."""
from pathlib import Path
import numpy as np,ctypes as C,json,struct,time
from author import shape,norm
ROOT=Path(__file__).parent;lib=C.CDLL(str(ROOT/'meshopt.so'))
lib.simplify.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p];lib.simplify.restype=C.c_size_t
def indexed(t,ids,nv):
 out={}
 for k in np.unique(ids):
  T=t[ids==k];v=T[::2,0];assert len(v)%nv==0;v=v.reshape(-1,nv,6);U,V=v.shape[:2]
  idx=np.arange(U*V).reshape(U,V);j=np.roll(idx,-1,0);h=np.roll(idx,-1,1);jh=np.roll(j,-1,1)
  F=np.stack((np.stack((idx,h,jh),-1),np.stack((idx,jh,j),-1)),-2).reshape(-1,3)
  q=v.reshape(-1,6)[F];g=np.cross(q[:,1,:3]-q[:,0,:3],q[:,2,:3]-q[:,0,:3]);rev=np.sum(g*q[:,:,3:].mean(1),-1)<0;F[rev]=F[rev][:,[0,2,1]]
  assert np.array_equal(v.reshape(-1,6)[F],T)
  center=v[...,:3].mean(1);D=norm(np.roll(center,-1,0)-np.roll(center,1,0));N=norm(v[...,3:6]);Ta=norm(D[:,None,:]-N*np.sum(D[:,None,:]*N,-1,keepdims=True))
  out[int(k)]=(v.reshape(-1,6),Ta.reshape(-1,3).astype(np.float32),F.astype(np.uint32))
 return out
def qem(a,Ta,F,target):
 p=np.ascontiguousarray(a[:,:3],np.float32);N=np.ascontiguousarray(a[:,3:6],np.float32);weights=np.array([.5,.5,.5],np.float32);idx=np.ascontiguousarray(F.reshape(-1),np.uint32);dst=np.empty_like(idx);err=C.c_float()
 n=int(lib.simplify(dst.ctypes.data,idx.ctypes.data,len(idx),p.ctypes.data,len(p),N.ctypes.data,weights.ctypes.data,target*3,C.byref(err)));assert n%3==0 and n>0 and n<=len(idx)
 used,inv=np.unique(dst[:n],return_inverse=True);return a[used],Ta[used],inv.reshape(-1,3).astype(np.uint32),float(err.value)
def godot_axes(p):return np.stack((p[...,0],p[...,2],-p[...,1]),-1).astype('<f4')
def combine(data):
 mats=[]
 for k in range(4):
  ps=[];ns=[];ts=[];fs=[];off=0
  for j,(a,Ta,F) in data.items():
   if j%4!=k:continue
   p=godot_axes(a[:,:3]);n=godot_axes(a[:,3:]);t=godot_axes(Ta)
   tang=np.concatenate((t,np.ones((len(t),1),np.float32)),-1).astype('<f4')
   # Source ray mesh has outward CCW triangles; Godot front convention is clockwise. Coordinate map determinant+1.
   f=F[:,[0,2,1]].astype(np.int64)+off
   ps.append(p);ns.append(n);ts.append(tang);fs.append(f.astype('<i4'));off+=len(p)
  A=np.concatenate(ps);B=np.concatenate(ns);C=np.concatenate(ts);D=np.concatenate(fs)
  assert np.isfinite(A).all() and np.isfinite(B).all() and np.isfinite(C).all() and D.max()<len(A)
  mats.append((A,B,C,D))
 return mats
def main():
 forms={};meta={};t0=time.perf_counter()
 for k,name in enumerate(('low','mid','fine')):
  t,i,m=shape(k);forms[name]=indexed(t,i,[6,10,16][k]);meta[name]=m
 for name in ('low','mid'):
  data={};records=[]
  for k,(a,Ta,F) in forms['fine'].items():
   target=len(forms[name][k][2]);q,t,qf,er=qem(a,Ta,F,target);data[k]=(q,t,qf);records.append({'component':k,'target':target,'actual':len(qf),'error':er})
  forms['qem_'+name]=data;meta['qem_'+name]={'components':records,'triangles':sum(len(q[2]) for q in data.values()),'vertices_indexed':sum(len(q[0]) for q in data.values())}
 path=ROOT/'fixture/source_meshes.bin';rows={}
 with path.open('wb') as f:
  f.write(b'ORN1');f.write(struct.pack('<I',len(forms)))
  for name,data in forms.items():
   b=name.encode();f.write(struct.pack('<I',len(b)));f.write(b);mats=combine(data);f.write(struct.pack('<I',len(mats)));rows[name]=[]
   for p,n,t,i in mats:
    f.write(struct.pack('<II',len(p),i.size))
    for x in (p,n,t,i):f.write(np.ascontiguousarray(x).tobytes())
    rows[name].append({'vertices':len(p),'triangles':i.size//3})
 result={'source':meta,'material_surfaces':rows,'source_binary_bytes':path.stat().st_size,'seconds_CPU':time.perf_counter()-t0}
 (ROOT/'fixture/generated/source_counts.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:[sum(r['vertices'] for r in v),sum(r['triangles'] for r in v)] for k,v in rows.items()}))
if __name__=='__main__':main()
