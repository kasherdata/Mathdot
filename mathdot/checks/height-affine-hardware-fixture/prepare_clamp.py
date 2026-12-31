"""Additional original synthetic clamp-flag case, not a real material or performance result.
Uses same actual native codecs as prepare.py; selected R16 route only diagnostic.
"""
import sys,json,io,hashlib,ctypes as C,struct,math
from pathlib import Path
import numpy as np
from PIL import Image
old=Path(sys.argv[1]).resolve();P=Path(sys.argv[2]).resolve();sys.path.insert(0,str(old));import height_codec as H
lib=C.CDLL(str(old/'bc4-opt.so'));fn=lib.encode_bc4_opt;fn.restype=C.c_int;fn.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_int]
D=P/'assets'/'clamp';D.mkdir(parents=True,exist_ok=True);y,x=np.mgrid[:128,:128];src0=np.where((x+y)%2==0,1,65534).astype(np.uint16);M=H.mips(src0)
files={k:bytearray() for k in ['code.r8','meta.bin','source.r16','decoded.r16','bc4.bin','bc4_opt.bin','bc5.bin']};bases=[];routes=[];levels=[]
def sha(b):return hashlib.sha256(b).hexdigest()
def b5(A,hilo):
 n=len(A);p=max(n,4);q=np.rint(A).astype(np.uint16)
 if hilo:a=(q>>8).astype(np.uint8);b=(q&255).astype(np.uint8)
 else:a=np.rint(q.astype(float)/257).astype(np.uint8);b=a
 v=np.pad(np.stack((a,b,b),-1),((0,p-n),(0,p-n),(0,0)),mode='edge');f=io.BytesIO();Image.fromarray(v).save(f,format='DDS',pixel_format='BC5');raw=f.getvalue();off=148 if raw[84:88]==b'DX10' else 128;return raw[off:]
for l,A in enumerate(M):
 n=len(A);B=min(n,16);g=n//B;Q=np.empty((n,n),np.uint8);D0=np.empty_like(A,dtype='<u2');meta=np.empty((g,g),'<u4')
 for y in range(g):
  for x in range(g):
   s=np.s_[y*B:(y+1)*B,x*B:(x+1)*B];v=np.rint(A[s]).astype(np.int64);base=int(v.min());step=max(1,math.ceil((int(v.max())-base)/255));q=np.clip(np.rint((v-base)/step),0,255).astype(np.uint8);z=base+q.astype(np.int64)*step
   meta[y,x]=base|(step<<16)|(int(np.any(z>65535))<<25);Q[s]=q;D0[s]=np.minimum(z,65535)
 bases.append(len(files['meta.bin'])//4);routes.append(0)
 files['code.r8'].extend(Q.tobytes());files['meta.bin'].extend(meta.tobytes());files['source.r16'].extend(np.rint(A).astype('<u2').tobytes());files['decoded.r16'].extend(D0.tobytes())
 r=b5(A,False);files['bc4.bin'].extend(b''.join(r[j:j+8] for j in range(0,len(r),16)));files['bc5.bin'].extend(b5(A,True))
 q=np.ascontiguousarray(A,dtype=np.float64);size=math.ceil(n/4)**2*8;b=np.zeros(size,np.uint8);dec=np.empty_like(q);assert fn(q.ctypes.data,n,b.ctypes.data,dec.ctypes.data,1)==size;files['bc4_opt.bin'].extend(b.tobytes())
 c=H.cert(A,D0,.1);assert c['height_max']<=.0005 and c['angle_bound_deg']<=1.;levels.append({'l':l,'n':n,'clamp_flags':int(np.sum((meta>>25)&1)),'decoded_affine':c})
files['levels.bin']=struct.pack('<16I',*(bases+routes))
for k,v in files.items():(D/k).write_bytes(v)
m=json.loads((P/'manifest.json').read_text());m['clamp']={'asset':'synthetic-clamp-control','profile':'fine','amplitude':.1,'height_eps':.0005,'normal_deg':1.,'source_hash':sha(src0.astype('<u2').tobytes()),'metadata_words':len(files['meta.bin'])//4,'mip_base':bases,'routes':routes,'native_fallback_logical_bytes':43706,'files':{k:{'bytes':len(v),'sha256':sha(v)} for k,v in files.items()},'levels':levels}
(P/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
print('clamp flags',levels[0]['clamp_flags'],'all guard fallback at base',flush=True)
