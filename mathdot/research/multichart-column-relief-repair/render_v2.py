import os,sys,json,time,math,ctypes as C
import numpy as np
from PIL import Image
from author_v2 import generate,tri_concat
ROOT=os.path.dirname(__file__);out=sys.argv[1];os.makedirs(out,exist_ok=True);N=int(sys.argv[2]) if len(sys.argv)>2 else 256
class Stats(C.Structure):_fields_=[(x,C.c_uint64) for x in ('primary','shadow_rays','primary_hits','shadow_hits','node_tests','tri_tests','height_samples')]
lib=C.CDLL(ROOT+'/tracer_v2.so');mo=C.CDLL(ROOT+'/meshopt.so');mo.simplify.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.c_void_p,C.c_void_p,C.c_void_p,C.c_size_t,C.POINTER(C.c_float)];mo.simplify.restype=C.c_size_t
lib.set_mesh.argtypes=[C.c_int,C.c_void_p,C.c_void_p,C.c_int];lib.set_mesh.restype=C.c_int;lib.set_motif.argtypes=[C.c_int];lib.set_camera.argtypes=[C.c_double]*4
lib.render.argtypes=[C.c_int,C.c_int,C.c_double,C.c_int,C.c_int,C.c_int,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.c_void_p,C.POINTER(Stats)]
def display(v):
 v=np.maximum(v,0);v=1.6*v/(1+1.6*v);return np.where(v<=.0031308,12.92*v,1.055*v**(1/2.4)-.055)
def render(mode,p,n):
 elev,span,ph,pan,az=p;lib.set_camera(elev,span,pan,az)
 rgb=np.empty((n,n,3),np.float32);cov=np.empty((n,n),np.float32);dep=cov.copy();lab=np.empty((n,n,5),np.float32);st=Stats();t=time.perf_counter()
 lib.render(mode,0,ph,n,n,2,384,rgb.ctypes.data,cov.ctypes.data,dep.ctypes.data,lab.ctypes.data,C.byref(st))
 assert np.isfinite(rgb).all() and np.isfinite(dep).all() and np.isfinite(lab).all()
 return rgb,cov,dep,lab,{'seconds_CPU':time.perf_counter()-t}|{k:int(getattr(st,k)) for k,_ in st._fields_}
def metric(a,b):
 x,c,d,l,_=a;y,C,D,L,_=b;mask=(c+C)>0;common=(c>0)&(C>0);er=display(x)[mask]-display(y)[mask];energy=np.mean(display(y),axis=2);bright=mask&(energy>=np.quantile(energy[mask],.90));seam=(L[:,:,4]>0)|(l[:,:,4]>0)
 return dict(rgb_RMS=float(np.sqrt(np.mean(er**2))),rgb_p99=float(np.quantile(abs(er),.99)),coverage=float(np.sqrt(np.mean((c[mask]-C[mask])**2))),depth_RMS=float(np.sqrt(np.mean((d[common]-D[common])**2))),material_RMS=float(np.sqrt(np.mean((l[mask,:3]-L[mask,:3])**2))),bright_ref_RMS=float(np.sqrt(np.mean((display(x)[bright]-display(y)[bright])**2))),seam_pixels=int(seam.sum()),seam_RMS=float(np.sqrt(np.mean((display(x)[seam]-display(y)[seam])**2))) if seam.any() else None,seam_missing_fg=int(np.count_nonzero((L[:,:,4]>0)&(c==0))))
views=[(14,1.58,.8,-100,.785),(8,.82,1.12,.785,1.85),(15,.57,.2,.785,.48)]
rows=[]
for m in [0,1]:
 lib.set_motif(m);groups,meta=generate(m,mo);print('SETUP',m,meta['triangle_counts'],flush=True)
 for k,g in enumerate(groups):
  a=tri_concat(g);ids=np.zeros(len(a),np.int32);assert lib.set_mesh(k,a.ctypes.data,ids.ctypes.data,len(a))>0
 rec={'meta':meta,'close':[],'motion':[]}
 for j,p in enumerate(views):
  q={k:render(k,p,N) for k in range(6)}
  row={str(k):{'metric':metric(x,q[5]),'stats':x[4]} for k,x in q.items()}
  for k,x in q.items():Image.fromarray(np.uint8(np.clip(display(x[0])*255+.5,0,255))).save(f'{out}/{m}-{j}-{k}.png')
  rec['close'].append({'view':p,'modes':row});print('VIEW',m,j,[(k,round(x['metric']['rgb_RMS'],5)) for k,x in row.items()],flush=True)
 prev={}
 for i,t in enumerate(np.linspace(0,1,8)):
  p=(8+6*np.sin(2*np.pi*t),.86+.20*t,.25+5.2*t,.785,.35+1.55*t);q={k:render(k,p,96) for k in range(6)}
  row={}
  for k,x in q.items():
   met=metric(x,q[5]);de=display(x[0])-display(q[5][0]);met['motion_error_delta_RMS']=None if k not in prev else float(np.sqrt(np.mean((de-prev[k])**2)));prev[k]=de;row[str(k)]=met
  rec['motion'].append(row);print('MOTION',m,i,[(k,round(x['rgb_RMS'],5)) for k,x in row.items()],flush=True)
 rows.append(rec);json.dump(rows,open(out+'/results.json','w'),indent=2)
