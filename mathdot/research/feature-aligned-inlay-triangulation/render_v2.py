import os,sys,json,time,math,ctypes as C
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from author_v2 import generate,triangles
ROOT=os.path.dirname(__file__);out=sys.argv[1];os.makedirs(out,exist_ok=True);N=int(sys.argv[2]) if len(sys.argv)>2 else 256
class Stats(C.Structure):_fields_=[(x,C.c_uint64) for x in ('primary','shadow_rays','primary_hits','shadow_hits','node_tests','tri_tests','height_samples')]
lib=C.CDLL(ROOT+'/tracer.so');mo=C.CDLL(ROOT+'/meshopt.so');mo.simplify.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.c_void_p,C.c_void_p,C.c_void_p,C.c_size_t,C.POINTER(C.c_float)];mo.simplify.restype=C.c_size_t
lib.set_mesh.argtypes=[C.c_int,C.c_void_p,C.c_void_p,C.c_int];lib.set_mesh.restype=C.c_int;lib.make_top.argtypes=[C.c_int];lib.make_top.restype=C.c_int;lib.set_motif.argtypes=[C.c_int];lib.set_camera.argtypes=[C.c_double]*4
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
 x,c,d,l,_=a;y,C,D,L,_=b;mask=(c+C)>0;common=(c>0)&(C>0);er=display(x)[mask]-display(y)[mask];energy=np.mean(display(y),axis=2);bright=mask&(energy>=np.quantile(energy[mask],.90))
 return dict(rgb_RMS=float(np.sqrt(np.mean(er**2))),rgb_p99=float(np.quantile(abs(er),.99)),coverage=float(np.sqrt(np.mean((c[mask]-C[mask])**2))),depth_RMS=float(np.sqrt(np.mean((d[common]-D[common])**2))),material_RMS=float(np.sqrt(np.mean((l[mask]-L[mask])**2))),bright_ref_RMS=float(np.sqrt(np.mean((display(x)[bright]-display(y)[bright])**2))))
views=[(70,2.18,.45,0,-.85),(16,1.02,2.45,.28,-.4),(39,.78,1.30,.10,-1.2)]
labels={1:'Baked normal',2:'Strong height',3:'Uniform + fine normal',4:'Uniform geometry',5:'Fine reference',6:'Meshopt geometry',7:'Meshopt + fine normal',8:'Feature geometry',9:'Feature + fine normal',10:'Meshopt selected + Delaunay',11:'Meshopt Delaunay + fine normal'}
records=[]
for motif in [0,1]:
 lib.set_motif(motif);meshes,meta=generate(motif,mo);print('SETUP',meta,flush=True)
 for k,mesh in enumerate(meshes):
  a=triangles(mesh);ids=np.zeros(len(a),np.int32);assert lib.set_mesh(k,a.ctypes.data,ids.ctypes.data,len(a))>0
 assert lib.make_top(768)==0
 rec={'meta':meta,'views':[]}
 for v,p in enumerate(views):
  row={k:render(k,p,N) for k in labels}
  r={str(k):{'metric':metric(q,row[5]),'stats':q[4]} for k,q in row.items()};rec['views'].append({'cam':p,'modes':r})
  for k,q in row.items():Image.fromarray(np.uint8(np.clip(display(q[0])*255+.5,0,255))).save(f'{out}/{motif}-{v}-{k}.png')
  print('VIEW',motif,v,[(k,round(x['metric']['rgb_RMS'],5)) for k,x in r.items()],flush=True)
 records.append(rec);json.dump(records,open(out+'/results.json','w'),indent=2)
