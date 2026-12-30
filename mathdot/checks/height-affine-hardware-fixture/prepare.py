"""Build native texture payloads from prior verified public authored height fixture.
Usage: python prepare.py <prior-height-codec-dir> <this-dir>
No external source images redistributed; actual derived CC0 raw mip payloads only.
"""
import sys,io,json,base64,hashlib,ctypes as C,math,struct
from pathlib import Path
import numpy as np
from PIL import Image
old=Path(sys.argv[1]).resolve();P=Path(sys.argv[2]).resolve();sys.path.insert(0,str(old))
import height_codec as H
H.P=old
lib=C.CDLL(str(old/'bc4-opt.so'));fn=lib.encode_bc4_opt;fn.restype=C.c_int;fn.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_int]
prev=json.loads((old/'payload-manifest.json').read_text())
def payload(k,kind):
 return base64.b64decode(''.join(p.read_text().strip() for p in sorted(old.glob(k+'-'+kind+'-*.b64'))))
def native(a,kind):
 n=len(a);p=max(n,4);q=np.rint(a).astype(np.uint16)
 if kind=='BC4':
  x=np.rint(q.astype(float)/257).astype(np.uint8);v=np.stack((x,x,x),-1)
 else:
  x=(q>>8).astype(np.uint8);y=(q&255).astype(np.uint8);v=np.stack((x,y,y),-1)
 v=np.pad(v,((0,p-n),(0,p-n),(0,0)),mode='edge');buf=io.BytesIO();Image.fromarray(v).save(buf,format='DDS',pixel_format='BC5');raw=buf.getvalue();hdr=148 if raw[84:88]==b'DX10' else 128;b=raw[hdr:];assert len(b)==math.ceil(n/4)**2*16
 d=np.asarray(Image.open(buf))[:n,:n].astype(np.uint16)
 if kind=='BC4':return b''.join(b[j:j+8] for j in range(0,len(b),16)),d[:,:,0].astype(float)*257
 return b,d[:,:,0].astype(float)*256+d[:,:,1]
def opt(a,objective):
 n=len(a);src=np.ascontiguousarray(a,dtype=np.float64);size=((n+3)//4)**2*8;b=np.zeros(size,np.uint8);q=np.empty_like(src);assert fn(src.ctypes.data,n,b.ctypes.data,q.ctypes.data,objective)==size
 p=max(n,4);buf=io.BytesIO();Image.fromarray(np.zeros((p,p,3),np.uint8)).save(buf,format='DDS',pixel_format='BC5');raw=buf.getvalue();hdr=148 if raw[84:88]==b'DX10' else 128
 d=np.asarray(Image.open(io.BytesIO(raw[:hdr]+b''.join(b[j:j+8].tobytes()*2 for j in range(0,size,8)))))[:n,:n,0].astype(float)*257
 return b.tobytes(),d,q
def digest(b):return hashlib.sha256(b).hexdigest()
out={}
for k,a in H.public():
 if k not in ['rock_04-heldout','wood_floor-heldout']:continue
 case='rock' if k.startswith('rock') else 'wood';profile='fine' if case=='rock' else 'material';eps,deg,amp=H.PROFILES[profile];M=H.mips(a);D=P/'assets'/case;D.mkdir(parents=True,exist_ok=True)
 code=payload(k,'code');meta=payload(k,'meta');assert digest(code)==prev[k]['code_sha256'] and digest(meta)==prev[k]['meta_sha256']
 files={'code.r8':code,'meta.bin':meta};src=bytearray();dec=bytearray();bc4=bytearray();bc5=bytearray();bopt=bytearray();routes=[];bases=[];levels=[]
 for l,A in enumerate(M):
  n=len(A);B=min(16,n);g=n//B;p=prev[k]['levels'][l];co=p['code_offset'];mo=p['meta_offset'];bb=np.frombuffer(code[co:co+n*n],np.uint8).reshape(n,n);mm=np.frombuffer(meta[mo:mo+g*g*4],'<u4').reshape(g,g);y,x=np.mgrid[:n,:n];h=mm[y//B,x//B]
  q=np.minimum(65535,(h&65535).astype(np.uint32)+bb.astype(np.uint32)*((h>>16)&511)).astype('<u2')
  r=np.rint(A).astype('<u2');src.extend(r.tobytes());dec.extend(q.tobytes());bases.append(mo//4)
  c4,d4=native(A,'BC4');c5,d5=native(A,'BC5');opts=[opt(A,j) for j in (0,1)]
  def cert(v):z=H.cert(A,v,amp);z['qualifies']=z['height_max']<=eps and z['angle_bound_deg']<=deg;return z
  # choose actual Pillow-decoded endpoint payload with strongest source-relative qualification first.
  j=min(range(2),key=lambda j:(not cert(opts[j][1])['qualifies'],cert(opts[j][1])['height_max'],cert(opts[j][1])['angle_bound_deg']))
  cO,dO,iO=opts[j];bc4.extend(c4);bc5.extend(c5);bopt.extend(cO)
  candidates=[(len(r.tobytes()),0,cert(r)),(len(c4),1,cert(d4)),(len(cO),2,cert(dO)),(len(c5),3,cert(d5))]
  route=min([z for z in candidates if z[2]['qualifies']],key=lambda z:(z[0],z[2]['height_max']))[1];routes.append(route)
  cq=cert(q);assert cq['qualifies']
  levels.append({'l':l,'n':n,'code_offset':co,'meta_word_offset':mo//4,'source':cert(r),'decoded_affine':cq,'BC4':cert(d4),'BC4_opt_actual':cert(dO),'BC4_opt_ideal':cert(iO),'BC5_HILO':cert(d5),'opt_objective':j,'native_fallback_route':route})
 files.update({'source.r16':bytes(src),'decoded.r16':bytes(dec),'bc4.bin':bytes(bc4),'bc4_opt.bin':bytes(bopt),'bc5.bin':bytes(bc5),'levels.bin':struct.pack('<16I',*(bases+routes))})
 for n,b in files.items():(D/n).write_bytes(b)
 out[case]={'asset':k,'profile':profile,'amplitude':amp,'height_eps':eps,'normal_deg':deg,'source_hash':digest(a.astype('<u2').tobytes()),'metadata_words':len(meta)//4,'mip_base':bases,'routes':routes,'native_fallback_logical_bytes':16+sum([2*(128>>l)**2 if q==0 else (((128>>l)+3)//4)**2*(16 if q==3 else 8) for l,q in enumerate(routes)]),'files':{n:{'bytes':len(v),'sha256':digest(v)} for n,v in files.items()},'levels':levels}
 print(case,'route',routes,'bytes',{n:len(v) for n,v in files.items()},flush=True)
(P/'manifest.json').write_text(json.dumps(out,indent=2)+'\n')
