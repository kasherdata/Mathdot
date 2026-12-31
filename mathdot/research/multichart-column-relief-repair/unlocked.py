"""Negative control only: independently reduce adjacent charts without seam locks."""
import ctypes as C,numpy as np,os,sys,json
from author_v2 import chart,seam_bank,N
root=os.path.dirname(__file__);lib=C.CDLL(root+'/meshopt_unlocked.so');lib.simplify.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.c_void_p,C.c_void_p,C.c_void_p,C.c_size_t,C.POINTER(C.c_float)];lib.simplify.restype=C.c_size_t
rows=[]
for m in [0,1]:
 seam=seam_bank(m,N);charts=[chart(k,m,N,seams=seam) for k in range(4)];used=[];counts=[]
 for v,f,b in charts:
  p=np.ascontiguousarray(v[:,:3]);a=np.ascontiguousarray(v[:,3:]);idx=f.ravel().copy();dst=np.empty_like(idx);w=np.array([.35,.35,.35,.2,.2,.2,.1],np.float32);lock=np.zeros(len(v),np.uint8);err=C.c_float()
  n=lib.simplify(dst.ctypes.data,idx.ctypes.data,len(idx),p.ctypes.data,len(v),a.ctypes.data,w.ctypes.data,lock.ctypes.data,16384*3,C.byref(err));used.append(set(np.unique(dst[:n])));counts.append(n//3)
 q=np.arange((N+1)**2).reshape(N+1,N+1);pairs=[]
 for k in range(4):
  a={j for j,i in enumerate(q[:,-1]) if i in used[k]};b={j for j,i in enumerate(q[:,0]) if i in used[(k+1)%4]}
  pairs.append({'seam':k,'a_count':len(a),'b_count':len(b),'different_selected_samples':len(a^b),'identical':a==b,'full_source_chain_both':len(a)==len(b)==N+1})
 rows.append({'motif':m,'triangle_counts':counts,'pairs':pairs});print(rows[-1],flush=True)
json.dump(rows,open(sys.argv[1]+'/unlocked.json','w'),indent=2)
