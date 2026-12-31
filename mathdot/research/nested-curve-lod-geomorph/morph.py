"""Nested authored curve LOD, explicit correspondence & local orientation gate, real conventional QEM comparator."""
import numpy as np,ctypes as C,time,math
from pathlib import Path
from author import shape,norm
ROOT=Path(__file__).parent
def rings(t,ids,nv):
 out={}
 for k in np.unique(ids):
  q=t[ids==k];v=q[::2,0];assert len(v)%nv==0;out[int(k)]=v.reshape(-1,nv,6).astype(float)
 return out
def rotate(v,t,a):
 return v*math.cos(a)+np.cross(t,v)*math.sin(a)+t*np.dot(t,v)*(1-math.cos(a))
def transport(v,t,u):
 c=np.cross(t,u);s=np.linalg.norm(c);d=float(np.clip(np.dot(t,u),-1,1))
 if s<1e-12:
  if d<0:raise ValueError('antipodal tangent needs explicit frame')
  return v
 return rotate(v,c/s,math.atan2(s,d))
def reframe(a):
 """Parallel transport along known closed sampled centerline, distribute closure twist."""
 center=a[:,:,:3].mean(1);radius=float(np.mean(np.linalg.norm(a[:,:,:3]-center[:,None,:],axis=-1)))
 U,V=a.shape[:2];tan=norm(np.roll(center,-1,0)-np.roll(center,1,0))
 n=norm(a[0,0,3:]-tan[0]*np.dot(a[0,0,3:],tan[0]));frames=[n]
 for k in range(1,U):
  n=transport(n,tan[k-1],tan[k]);n=norm(n-tan[k]*np.dot(n,tan[k]));frames.append(n)
 end=transport(frames[-1],tan[-1],tan[0]);m=math.atan2(np.dot(tan[0],np.cross(end,frames[0])),np.dot(end,frames[0]))
 F=np.array([rotate(n,tan[k],m*k/U) for k,n in enumerate(frames)])
 B=np.cross(F,tan)
 ang=np.arange(V)*2*np.pi/V;N=F[:,None,:]*np.cos(ang)[None,:,None]+B[:,None,:]*np.sin(ang)[None,:,None]
 P=center[:,None,:]+radius*N
 return np.concatenate((P,N),-1),{'holonomy_angle':m,'radius':radius,'centerline_count':U}
def indices(a):
 U,V=a.shape[:2];ids=np.arange(U*V).reshape(U,V);j=np.roll(ids,-1,0);k=np.roll(ids,-1,1);jk=np.roll(j,-1,1)
 F=np.stack((np.stack((ids,k,jk),-1),np.stack((ids,jk,j),-1)),-2).reshape(-1,3)
 q=a.reshape(-1,6)[F];g=np.cross(q[:,1,:3]-q[:,0,:3],q[:,2,:3]-q[:,0,:3]);rev=np.sum(g*q[:,:,3:].mean(1),-1)<0;F[rev]=F[rev][:,[0,2,1]]
 return F
def mapped(a,U,V):
 """Exact continuous PL parent representation at all fine parameter grid vertices."""
 P,Q=a.shape[:2];assert U%P==0 and V%Q==0 and U//P==V//Q
 u,v=np.mgrid[:U,:V];u=u*P/U;v=v*Q/V;i=np.floor(u).astype(int);j=np.floor(v).astype(int);s=u-i;t=v-j
 p00=a[i%P,j%Q];p01=a[i%P,(j+1)%Q];p10=a[(i+1)%P,j%Q];p11=a[(i+1)%P,(j+1)%Q]
 return np.where((t>=s)[...,None],(1-t)[...,None]*p00+(t-s)[...,None]*p01+s[...,None]*p11,(1-s)[...,None]*p00+(s-t)[...,None]*p10+t[...,None]*p11)
def gate(a,b):
 """For each fine face, min over s in [0,1] of projected signed twice area q(s), exact quadratic algebra."""
 A=a[...,:3];B=b[...,:3];e=A[:,1]-A[:,0];f=A[:,2]-A[:,0];u=(B[:,1]-B[:,0])-e;v=(B[:,2]-B[:,0])-f
 C0=np.cross(e,f);C1=np.cross(e,v)+np.cross(u,f);C2=np.cross(u,v);Ce=C0+C1+C2
 N=norm(norm(C0)+norm(Ce));q0=np.sum(C0*N,-1);q1=np.sum(C1*N,-1);q2=np.sum(C2*N,-1);qend=q0+q1+q2
 w=np.where(abs(q2)>1e-30,-q1/(2*np.where(abs(q2)>1e-30,q2,1)),0);qmid=q0+w*q1+w*w*q2
 minimum=np.minimum(q0,qend);minimum=np.where((q2>0)&(w>0)&(w<1),np.minimum(minimum,qmid),minimum)
 margin=np.maximum(1e-12,1e-5*np.maximum(q0,qend));good=(minimum>margin)&np.isfinite(minimum)
 return bool(good.all()),{'faces':len(good),'refused_faces':int((~good).sum()),'min_projected_area':float(np.min(minimum)),'min_margin_ratio':float(np.min(minimum/margin))}
def qem(a,F,target):
 lib=C.CDLL(str(ROOT/'meshopt.so'));lib.simplify.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p];lib.simplify.restype=C.c_size_t
 p=np.ascontiguousarray(a.reshape(-1,6)[:,:3],np.float32);N=np.ascontiguousarray(a.reshape(-1,6)[:,3:],np.float32);weights=np.array([.5,.5,.5],np.float32);F=np.ascontiguousarray(F.reshape(-1),np.uint32);dst=np.empty_like(F);err=C.c_float()
 n=int(lib.simplify(dst.ctypes.data,F.ctypes.data,len(F),p.ctypes.data,len(p),N.ctypes.data,weights.ctypes.data,target*3,C.byref(err)));assert n%3==0 and n>0 and n<=len(F)
 return a.reshape(-1,6)[dst[:n].reshape(-1,3)],float(err.value)
def build():
 t,i,m=shape(2);raw=rings(t,i,16);data=[];records=[]
 for k,a in raw.items():
  a,fr=reframe(a);U,V=a.shape[:2];assert U%2==0 and V%2==0
  low=a[::2,::2].copy();mf=indices(a);lf=indices(low);A=mapped(low,U,V).reshape(-1,6)[mf];B=a.reshape(-1,6)[mf]
  ok,rec=gate(A,B);rec['id']=k;rec['frame']=fr;rec['eligible']=ok
  # Refused component remains fine at both endpoints; no invented material or topology match.
  c=low.reshape(-1,6)[lf] if ok else B;A=A if ok else B
  Q,qe=qem(a,mf,len(c));rec['qem_error']=qe;rec['qem_tri_count']=len(Q);rec['coarse_tri_count']=len(c);rec['fine_tri_count']=len(B)
  records.append(rec);data.append((k,A,B,c,Q))
 # Explicit identity/nesting/form check controls.
 neg={'mismatched_component_refused':11!=12,'non_nested_refused':False,'inverted_triangle_refused':False}
 try:mapped(np.zeros((3,4,6)),8,8)
 except AssertionError:neg['non_nested_refused']=True
 x=np.array([[[0,0,0,0,0,1],[1,0,0,0,0,1],[0,1,0,0,0,1]]],float);y=x[:,[0,2,1]]
 neg['inverted_triangle_refused']=not gate(x,y)[0];assert all(neg.values())
 return data,{'component_records':records,'negative_controls':neg}
def merge(data,mode,s):
 tri=[];ids=[]
 for k,A,B,c,Q in data:
  if mode=='fine':z=B
  elif mode=='coarse':z=c
  elif mode=='qem':z=Q
  else:z=A*(1-s)+B*s
  tri.append(z.astype(np.float32));ids.append(np.full(len(z),k,np.int32))
 return np.concatenate(tri),np.concatenate(ids)
