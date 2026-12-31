from pathlib import Path
import ctypes as C, numpy as np, json, time,hashlib,sys
from PIL import Image
root=Path(__file__).parent
class Stats(C.Structure):_fields_=[(x,C.c_uint64) for x in ('hits','blocks','endpoint_tests','score_terms','pruned')]
lib=C.CDLL(str(root/'search.so'));lib.encode.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_int,C.POINTER(Stats)];lib.encode.restype=None
st=time.perf_counter();lib.setup();init_time=time.perf_counter()-st
def chain(a):
 while True:
  yield a
  if len(a)==1:break
  n=len(a)//2;a=np.rint(a.astype(float).reshape(n,2,n,2,2).mean((1,3))).astype(np.uint8)
def encode(a,mode):
 n=len(a);b=np.zeros(((n+3)//4)**2*16,np.uint8);s=Stats();t=time.perf_counter();lib.encode(a.ctypes.data,n,b.ctypes.data,mode,C.byref(s));return b.tobytes(),{k:getattr(s,k) for k,_ in s._fields_}|{'seconds':time.perf_counter()-t}
def rec(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
sources=json.loads((root/'sources.json').read_text());records={};timings={'setup_seconds':init_time,'cases':{}}
for name,row in sources.items():
 p=root/'public'/(name+'.png');raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==row['sha256']
 # Nonoverlapping with previous 32² crops at (256,256),(768,768).
 a=np.asarray(Image.open(p).convert('RGB'))[800:928,576:704,:2].copy();assert a.shape==(128,128,2)
 src=list(chain(a));out=root/'assets'/name;out.mkdir(parents=True,exist_ok=True)
 bsrc=b''.join(x.tobytes() for x in src);(out/'source.rg8').write_bytes(bsrc)
 bs=[];log=[]
 for i,x in enumerate(src):
  # Alternate run order to reduce systematic warm-cache bias.
  modes=[0,1,2] if i%2==0 else [2,1,0];r={m:encode(x,m) for m in modes};assert r[0][0]==r[1][0]==r[2][0]
  bs.append(r[0][0]);log.append({'n':len(x),'modes':{str(m):r[m][1] for m in (0,1,2)}})
 b=b''.join(bs);(out/'exhaustive.bc5').write_bytes(b)
 records[name]={'source':row,'crop':[576,800,128,128],'files':{'source.rg8':rec(bsrc),'exhaustive.bc5':rec(b)},'logical_bytes_rg8':len(bsrc),'logical_bytes_bc5':len(b)}
 timings['cases'][name]=log
 (root/'manifest.json').write_text(json.dumps(records,indent=2));(root/'search-results.json').write_text(json.dumps(timings,indent=2));print(name,log[0],flush=True)
# Tiny adversarial checks of exact tie and repeated sorted-histogram permutation. Full 4x4 BC5 mode comparisons.
rng=np.random.default_rng(7814);controls=[]
for i in range(40):
 if i<16:a=np.full((4,4,2),i*17,np.uint8)
 elif i<24:
  a=rng.choice([0,127,128,255],size=(4,4,2)).astype(np.uint8)
 else:a=rng.integers(0,256,(4,4,2),dtype=np.uint8)
 r=[encode(a,m) for m in (0,1,2)];assert r[0][0]==r[1][0]==r[2][0];controls.append(i)
# All blocks share identical histogram, spatial order varies. Cache exact endpoint, indices recomputed.
a=np.empty((16,16,2),np.uint8);values=np.arange(16,dtype=np.uint8)*17
for y in range(0,16,4):
 for x in range(0,16,4):
  for c in range(2):a[y:y+4,x:x+4,c]=rng.permutation(values).reshape(4,4)
r=[encode(a,m) for m in (0,1,2)];assert r[0][0]==r[1][0]==r[2][0]
timings['controls']={'exact_blocks':len(controls),'permuted_histogram':{str(m):r[m][1] for m in (0,1,2)}};(root/'search-results.json').write_text(json.dumps(timings,indent=2))
