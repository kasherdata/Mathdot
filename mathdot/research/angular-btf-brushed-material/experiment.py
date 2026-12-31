"""Matched direct-view radiance captures and equal-residency BTF low-rank/analytic-residual tests."""
from pathlib import Path
import ctypes as C,math,time,json,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from author import mesh
ROOT=Path(__file__).parent;lib=C.CDLL(str(ROOT/'tracer.so'))
class Stats(C.Structure):_fields_=[(k,C.c_uint64) for k in ('primary','shadow_rays','primary_hits','shadow_hits','node_tests','tri_tests','height_samples')]
lib.set_mesh.argtypes=[C.c_int,C.c_void_p,C.c_void_p,C.c_int];lib.set_mesh.restype=C.c_int
lib.btf_capture.argtypes=[C.c_void_p,C.c_void_p,C.c_int,C.c_int,C.c_void_p,C.c_void_p,C.POINTER(Stats)]
lib.btf_maps.argtypes=[C.c_int,C.c_int,C.c_void_p]
E=np.array([22.,48.,75.]);AZ=np.arange(8)*math.pi/4
HX=np.array([-.48,-.20,-.055,.055,.20,.48]);HY=np.array([-.30,-.070,.070,.30])
def direction(e,a):
 e=math.radians(e);return np.array([math.cos(e)*math.cos(a),math.cos(e)*math.sin(a),math.sin(e)],float)
def norm(v):return v/np.maximum(1e-12,np.linalg.norm(v,axis=-1,keepdims=True))
def half_light(V,x,y):
 H=norm(np.array([x,y,1.]));return 2*np.dot(V,H)*H-V
def capture(V,L,n,aa):
 rgb=np.empty((n,n,3),np.float32);mask=np.empty((n,n),np.float32);s=Stats();t=time.perf_counter()
 V=np.ascontiguousarray(V,dtype=np.float64);L=np.ascontiguousarray(L,dtype=np.float64)
 lib.btf_capture(V.ctypes.data,L.ctypes.data,n,aa,rgb.ctypes.data,mask.ctypes.data,C.byref(s))
 assert np.isfinite(rgb).all() and (rgb>=0).all()
 if L[2]>0:assert mask.min()==1.
 return rgb,{'seconds':time.perf_counter()-t}|{k:int(getattr(s,k)) for k,_ in s._fields_}
def maps(n,aa):
 a=np.empty((n,n,9),np.float32);lib.btf_maps(n,aa,a.ctypes.data);assert np.isfinite(a).all();return a
def pbr(m,V,L,g):
 if L[2]<=0:return np.zeros_like(m[...,:3])
 N=norm(m[...,:3]);Y,X=np.mgrid[:len(m),:len(m)];X=-.65+1.3*(X+.5)/len(m)
 T0=norm(np.stack((np.ones_like(X),-.338*np.cos(2.6*X),np.zeros_like(X)),-1));T=norm(T0-N*np.sum(T0*N,-1,keepdims=True));B=np.cross(N,T)
 H=norm(V+L);nv=np.sum(N*V,-1);nl=np.sum(N*L,-1);nh=np.sum(N*H,-1)
 rough=m[...,6];a=rough**2
 vx=np.maximum(0,m[...,7]-(N[...,0]/np.maximum(.05,N[...,2]))**2);vy=np.maximum(0,m[...,8]-(N[...,1]/np.maximum(.05,N[...,2]))**2)
 # Strong independent moment-style ellipse calibrated on train, not an exact distribution.
 ax=np.sqrt(a*a+g*vx);ay=np.sqrt(a*a+g*vy);ax=np.minimum(ax,1);ay=np.minimum(ay,1)
 hx=np.sum(H*T,-1)/ax;hy=np.sum(H*B,-1)/ay;D=1/(math.pi*ax*ay*np.maximum(1e-8,hx*hx+hy*hy+nh*nh)**2)
 def ell(w):
  u=ax*np.sum(T*w,-1);v=ay*np.sum(B*w,-1);z=np.sum(N*w,-1);return np.sqrt(u*u+v*v+z*z)
 vis=.5/np.maximum(1e-8,nl*ell(V)+nv*ell(L));F=m[...,3:6]+(1-m[...,3:6])*(1-np.clip(np.dot(V,H),0,1))**5
 return (F*(D*vis*np.maximum(nl,0))[...,None]*((nv>0)&(nl>0)&(nh>0))[...,None]).astype(np.float32)
def tone(x):
 z=np.maximum(0,x)*1.8;z=z/(1+z);return np.where(z<=.0031308,12.92*z,1.055*z**(1/2.4)-.055)
def metric(a,b):
 d=tone(a)-tone(b);lin=a-b
 return (float(np.sqrt(np.mean(d*d))),float(np.quantile(abs(d),.99)),float(np.sqrt(np.mean(lin*lin))),float(np.mean(a)),float(np.mean(b)))
def brackets(x,arr,periodic=False):
 if periodic:
  x=x%(2*math.pi);i=int(math.floor(x/(math.pi/4)));j=(i+1)%len(arr);f=x/(math.pi/4)-i
 else:
  if x<arr[0]-1e-9 or x>arr[-1]+1e-9:return None
  i=np.clip(np.searchsorted(arr,x)-1,0,len(arr)-2);j=i+1;f=np.clip((x-arr[i])/(arr[j]-arr[i]),0,1)
 return ((int(i),1-f),(int(j),f))
def angular_weights(V,L,kind):
 ve=math.degrees(math.asin(V[2]));va=math.atan2(V[1],V[0])
 if kind=='ordinary':
  le=math.degrees(math.asin(L[2]));la=math.atan2(L[1],L[0]);bs=[brackets(ve,E),brackets(va,AZ,True),brackets(le,E),brackets(la,AZ,True)]
 else:
  H=norm(V+L);u=H[0]/H[2];v=H[1]/H[2];bs=[brackets(ve,E),brackets(va,AZ,True),brackets(u,HX),brackets(v,HY)]
 if any(k is None for k in bs):return None
 dims=(3,8,3,8) if kind=='ordinary' else (3,8,6,4);ids=[];weights=[]
 for a,wa in bs[0]:
  for b,wb in bs[1]:
   for c,wc in bs[2]:
    for d,wd in bs[3]:
     ids.append(np.ravel_multi_index((a,b,c,d),dims));weights.append(wa*wb*wc*wd)
 return np.array(ids),np.array(weights,np.float32)
def directions(kind):
 for e in E:
  for a in AZ:
   V=direction(e,a)
   for c in (E if kind=='ordinary' else HX):
    for d in (AZ if kind=='ordinary' else HY):
     L=direction(c,d) if kind=='ordinary' else half_light(V,c,d)
     yield V,L
def capture_table(kind,n,aa):
 start=time.perf_counter();rs=[];ps=[];stats={'primary':0,'shadow_rays':0,'shadow_hits':0,'seconds':0}
 for i,(V,L) in enumerate(directions(kind)):
  q,s=capture(V,L,n,aa);rs.append(q);ps.append((V,L));stats={k:stats[k]+s[k] for k in stats}
  if i%96==0:print('capture',kind,i,flush=True)
 print('captured',kind,len(rs),time.perf_counter()-start,flush=True)
 return np.array(rs),ps,stats
def pca(table,rank,transform='raw'):
 A=table.reshape(len(table),-1).copy()
 if transform=='log':A=np.log1p(8*np.maximum(A,0))
 mu=A.mean(0);A-=mu
 # Exact sample-side symmetric eigenvalue/SVD basis (strong ordinary PCA).
 G=A@A.T;w,Q=np.linalg.eigh(G);idx=np.argsort(w)[::-1][:rank];U=Q[:,idx];s=np.sqrt(np.maximum(w[idx],1e-12));basis=(U.T@A)/s[:,None];coeff=U*s
 # Actual float16 packed representation, including independent mean and coefficients.
 mu=mu.astype(np.float16);basis=basis.astype(np.float16);coeff=coeff.astype(np.float16)
 assert np.isfinite(mu).all() and np.isfinite(basis).all() and np.isfinite(coeff).all()
 return {'mu':mu,'basis':basis,'coeff':coeff,'transform':transform,'bytes':mu.nbytes+basis.nbytes+coeff.nbytes}
def recon(m,weights,shape):
 ids,w=weights;v=m['mu'].astype(np.float32)+((w@m['coeff'][ids].astype(np.float32))@m['basis'].astype(np.float32))
 if m['transform']=='log':v=np.expm1(np.clip(v,-20,20))/8
 return v.reshape(shape)
def sample_image(x,n):
 if len(x)==n:return x
 out=np.empty((n,n,3),np.float32)
 for i in range(3):out[...,i]=np.array(Image.fromarray(x[...,i].astype(np.float32),'F').resize((n,n),Image.Resampling.BILINEAR))
 return out
def evaluate_model(name,m,weights,base,shape,valid):
 if weights is None or not np.all(valid[weights[0][weights[1]>1e-7]]):return base.copy(),False
 if name=='full':
  ids,w=weights;return np.tensordot(w,np.asarray(m[ids],np.float32),axes=1),True
 r=recon(m,weights,shape)
 if name=='residual':r+=base
 return np.maximum(0,r),True
def sheet(rows,labels,rowlabels,path,n,title):
 font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14);bold=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',16);pad=34;head=40
 im=Image.new('RGB',(len(labels)*n,head+len(rows)*(n+pad)),(22,25,29));d=ImageDraw.Draw(im);d.text((8,8),title,fill=(244,244,244),font=bold)
 for y,row in enumerate(rows):
  for x,img in enumerate(row):
   im.paste(Image.fromarray(np.rint(np.clip(tone(img),0,1)*255).astype(np.uint8)),(x*n,head+y*(n+pad)));d.text((x*n+5,head+y*(n+pad)+n+2),labels[x],fill=(242,242,242),font=font);d.text((x*n+5,head+y*(n+pad)+n+18),rowlabels[y],fill=(193,202,214),font=font)
 im.save(path,quality=91,subsampling=1)
def run():
 pilot='--pilot' in sys.argv;n=32 if pilot else 64;aa=1 if pilot else 2;out=ROOT/('pilot' if pilot else 'results');out.mkdir(exist_ok=True)
 t=time.perf_counter();a,ids=mesh();nodes=lib.set_mesh(2,a.ctypes.data,ids.ctypes.data,len(a));assert nodes>0
 M=maps(n,4).astype(np.float16);M32=M.astype(np.float32);print('mesh',len(a),nodes,'seconds',time.perf_counter()-t,flush=True)
 tables={};pairs={};stat={};models={};valid={}
 for k in ('ordinary','half'):
  A,P,S=capture_table(k,n,aa);tables[k]=A;pairs[k]=P;stat[k]=S;valid[k]=np.array([L[2]>0 for V,L in P])
 # Calibrate ordinary analytic anisotropy exclusively from train; same gain for all comparators.
 # Both full train grids, stratified evenly to limit fit time.
 gs=[0.,.15,.4,1.,2.,4.];scores=[]
 for g in gs:
  er=[]
  for k in tables:
   for i,(V,L) in enumerate(pairs[k]):
    if i%5==0 and valid[k][i]:er.append(metric(pbr(M32,V,L,g),tables[k][i])[0])
  scores.append(float(np.mean(er)))
 g=gs[int(np.argmin(scores))];print('base fit',gs,scores,'chosen',g,flush=True)
 for k in tables:
  A=tables[k];B=np.array([pbr(M32,V,L,g) for V,L in pairs[k]])
  # rank9 residual + 9-channel map comparable byte budget to rank12 pure PCA;
  # pure PCA also charges analytic map for shared out-of-domain fallback (report both).
  models[k]={'pca':pca(A,12),'logpca':pca(A,12,'log'),'residual':pca(A-B,9),'full':A.astype(np.float16)}
  print('fit',k,[(q,m['bytes'] if isinstance(m,dict) else m.nbytes) for q,m in models[k].items()],flush=True)
 # Held-out view/light pairs: ordered mirror-glint sweep, grazing sweep, and general/off-domain control.
 queries=[]
 for i in range(18):
  t=i/17;V=direction(28+38*t,.19+1.9*t);L=half_light(V,-.15+.31*t,.035+.045*math.sin(6*t));queries.append(('glint',V,L))
 for i in range(16):
  t=i/15;V=direction(24+8*t,2.94+.36*t);L=half_light(V,-.12+.21*t,.08-.17*t);queries.append(('grazing',V,L))
 rng=np.random.default_rng(6731)
 for i in range(24):
  V=direction(rng.uniform(19,80),rng.uniform(0,2*math.pi));L=direction(rng.uniform(16,83),rng.uniform(0,2*math.pi));queries.append(('general',V,L))
 queries=[q for q in queries if q[2][2]>0]
 names=['iso','aniso']+[k+'_'+m for k in models for m in models[k]]
 rows={};previous={};summary=[];renders=[]
 for i,(group,V,L) in enumerate(queries):
  R,S=capture(V,L,n,aa);base=pbr(M32,V,L,g);pred={'iso':(pbr(M32,V,L,0),True),'aniso':(base,True)}
  for k in models:
   weights=angular_weights(V,L,k)
   for q,m in models[k].items():pred[k+'_'+q]=evaluate_model(q,m,weights,base,R.shape,valid[k])
  mo={}
  for k,(a,ok) in pred.items():
   d=tone(a)-tone(R);last=previous.get(k)
   mo[k]={'metrics':metric(a,R),'admitted':bool(ok),'motion_residual':float(np.sqrt(np.mean((d-last[1])**2))) if last and last[0]==group else None}
   previous[k]=(group,d)
  summary.append({'group':group,'V':V.tolist(),'L':L.tolist(),'stats':S,'methods':mo})
  if i in (6,15,23,32):renders.append((i,group,V,L,pred,R))
 print('tests',len(summary),flush=True)
 stats={}
 for group in ('all','glint','grazing','general'):
  z=[r for r in summary if group=='all' or r['group']==group];stats[group]={}
  for k in names:
   a=[r['methods'][k] for r in z];q=[r['motion_residual'] for r in a if r['motion_residual'] is not None]
   stats[group][k]={'mean_display_RMS':float(np.mean([r['metrics'][0] for r in a])),'mean_p99':float(np.mean([r['metrics'][1] for r in a])),'mean_linear_RMS':float(np.mean([r['metrics'][2] for r in a])),'admissions':sum(r['admitted'] for r in a),'n':len(a),'mean_motion_resid':float(np.mean(q)) if q else None}
 print('SUMMARY',json.dumps(stats['all']),flush=True)
 # Actual independently rendered high-res CPU reference and same-source high-res analytic normal baseline.
 # BTF predictions reconstructed from 64² captures, bilinear spatial reconstruction clearly labeled.
 N=128 if pilot else 256;Mhi=maps(N,4).astype(np.float16).astype(np.float32);panels=[];hi=[]
 labels=['High-res aniso PBR','Low-res aniso PBR','Standard log-PCA','Half-vector log-PCA','Residual BTF','Actual fine geometry']
 for i,group,V,L,pred,R in renders[:3]:
  ref,st=capture(V,L,N,2);base=pbr(Mhi,V,L,g)
  pics=[base,sample_image(pred['aniso'][0],N),sample_image(pred['ordinary_logpca'][0],N),sample_image(pred['half_logpca'][0],N),sample_image(pred['half_residual'][0],N),ref]
  panels.append(pics);hi.append({'i':i,'group':group,'metrics':[metric(a,ref) for a in pics],'capture':st})
 if panels:sheet(panels,labels,[z['group']+' '+str(z['i']) for z in hi],out/'comparison.jpg',N,'Original brushed bronze | directional CPU capture, heldout angles')
 payload={k:{q:m['bytes'] if isinstance(m,dict) else m.nbytes for q,m in a.items()} for k,a in models.items()}
 result={'n':n,'AA':aa*aa,'triangles':len(ids),'nodes':nodes,'mat_maps_bytes':M.nbytes,'gain_candidates':gs,'gain_scores':scores,'gain':g,'angular_grid_count':{k:len(v) for k,v in tables.items()},'valid_count':{k:int(v.sum()) for k,v in valid.items()},'capture_stats':stat,'payload_bytes_without_shared_fallback_maps':payload,'statistics':stats,'heldout':summary,'hi':hi}
 (out/'results.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':run()
