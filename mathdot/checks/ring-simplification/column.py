import sys,ctypes as C,numpy as np
from PIL import Image,ImageDraw,ImageFont
D='DOTS_COLUMN_FOLDER';sys.path.insert(0,D);sys.argv=['x','./out','256']
exec(open(D+'/render_v2.py').read().replace('os.path.dirname(__file__)',repr(D)).split('rows=[]')[0])
import author_v2 as A
U=C.CDLL('./u.so');P=C.c_void_p;S=C.c_size_t
U.sel.argtypes=[P,P,S,P,S,P,P,S,C.c_uint,P];U.upd.argtypes=[P,S,P,S,P,P,S,C.c_uint,P];U.sel.restype=U.upd.restype=S
W=np.array([.35,.35,.35,.2,.2,.2,.1],np.float32)
def weld(ch):
 V=np.concatenate([c[0] for c in ch]);o=0;F=[]
 for c in ch:F.append(c[1]+o);o+=len(c[0])
 F=np.concatenate(F);_,i,inv=np.unique(V.view([('',V.dtype)]*10).ravel(),return_index=True,return_inverse=True)
 return np.ascontiguousarray(V[i]),inv.ravel()[F].astype(np.uint32)
def sel(V,F,t,w=W,opt=1):
 cur=F.ravel().copy();p=np.ascontiguousarray(V[:,:3]);a=np.ascontiguousarray(V[:,3:]);e=C.c_float()
 while len(cur)//3>t:
  tt=max(t,len(cur)//6);d=np.empty_like(cur);k=U.sel(d.ctypes.data,cur.ctypes.data,len(cur),p.ctypes.data,len(p),a.ctypes.data,w.ctypes.data,tt*3,opt,C.byref(e))
  if k>=len(cur)*.98:break
  cur=d[:k].copy()
 return V,cur.reshape(-1,3)
def upd(V,F,t):
 cur=F.ravel().copy();p=V[:,:3].copy();a=V[:,3:].copy();e=C.c_float()
 k=U.upd(cur.ctypes.data,len(cur),p.ctypes.data,len(p),a.ctypes.data,W.ctypes.data,t*3,1,C.byref(e))
 a[:,:3]/=np.maximum(np.linalg.norm(a[:,:3],axis=1,keepdims=True),1e-9)
 return np.concatenate([p,a],1).astype(np.float32),cur[:k].reshape(-1,3)
def put(k,m):
 a=np.ascontiguousarray(m[0][m[1],:6],np.float32);i=np.zeros(len(a),np.int32);assert lib.set_mesh(k,a.ctypes.data,i.ctypes.data,len(a))>0
def uverr(m):
 q=m[0][m[1]].astype(float).mean(1);t=np.arctan2(q[:,6-0],q[:,7]);T=np.arctan2(q[:,1],q[:,0]);d=np.abs((t-T+np.pi)%(2*np.pi)-np.pi)*.65;z=np.abs(q[:,8]*.62-q[:,2]);r=np.hypot(d,z)/(4.084/2048)
 return 'uv error at triangle centers, 2K texels p95 %.2f'%np.quantile(r,.95)
GW=np.array([1,1,1,0,0,0,0],np.float32)
def dots(fine,t):return [local(simplify_(x,t),k) for k,x in enumerate(fine)]
def simplify_(x,t):return A.simplify(x,t,mo)[0]
def local(r,k):return A.local_repair(r,k)[0]
def cyl(n,h):return A.chart
sheet=[]
def show(name,m,refs,slot=1):
 put(slot,m);o=[render(slot,p,256) for p in views];r=[metric(x,y)for x,y in zip(o,refs)]
 used=len(np.unique(m[1]));tr=len(m[1])
 print(f"{name:52s} tris {tr:6d} verts {used:6d} | color {np.round([x['rgb_RMS'] for x in r],4)} mean {np.mean([x['rgb_RMS'] for x in r]):.4f} | outline {np.mean([x['coverage'] for x in r]):.4f} | material {np.mean([x['material_RMS'] for x in r]):.4f} | {uverr(m)}",flush=True)
 return o
if __name__=='__main__':
 for m in (0,1):
  lib.set_motif(m);s=A.seam_bank(m,256);fine=[A.chart(k,m,256,seams=s) for k in range(4)];VF=weld(fine)
  put(5,VF);refs=[render(5,p,256) for p in views];print('MOTIF',m,'welded',VF[0].shape,VF[1].shape)
  for t in (16384,24576):
   d=dots(fine,t);raw=weld([simplify_(x,t) for x in fine]);dw=weld(d)
   show('before Dots repair',raw,refs);show('Dots repaired',dw,refs)
   show('Godot today (weights 1, whole column)',sel(*VF,4*t,GW),refs)
   show('ordinary, Dots weights, whole column',sel(*VF,4*t),refs)
   show('points may move, same triangles',upd(*VF,4*t),refs)
   show('points may move, same memory',upd(*VF,int(4*t*.6)),refs)
  print(' with a perfect normal map:')
  show('Dots repaired + normal map',weld(dots(fine,16384)),refs,0)
  for t in (32768,16384,8192,4096):show('points may move + normal map',upd(*VF,t),refs,0)
  for n in (64,16):
   c=weld([A.chart(k,m,n,0,A.seam_bank(m,n,0)) for k in range(4)]);show('smooth cylinder + normal map',c,refs,0)
