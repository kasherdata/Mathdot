import study as s
import json,hashlib,struct,io
from PIL import Image
import numpy as np
root=s.ROOT;r=json.loads((root/'results.json').read_text())
for i,(name,row) in enumerate(r.items()):
 src=(root/'payloads'/f'{name}-source.rg8').read_bytes();p=(root/'payloads'/f'{name}-godot.bc5').read_bytes()
 n=32;os=ob=0;chain=[];dec=[]
 while n:
  a=np.frombuffer(src[os:os+n*n*2],np.uint8).reshape(n,n,2);h,_=s.encode_std(a);pbytes=max(4,n)**2
  chain.append(a);dec.append(s.decode(h,p[ob:ob+pbytes],n));os+=n*n*2;ob+=pbytes;n//=2
 assert os==len(src) and ob==len(p)
 row['payloads']['godot']={'bytes':len(p),'sha256':hashlib.sha256(p).hexdigest()}
 row['metrics']['godot']=s.evaluate(chain,{'godot':dec},1429+i)['godot']
(root/'results.json').write_text(json.dumps(r,indent=2))
# Validate every decoded palette entry against independent Pillow BC5 decoder.
b=io.BytesIO();Image.fromarray(np.zeros((4,4,3),np.uint8)).save(b,format='DDS',pixel_format='BC5');raw=b.getvalue();off=148 if raw[84:88]==b'DX10' else 128;h=bytearray(raw[:off]);struct.pack_into('<I',h,12,1024);struct.pack_into('<I',h,16,1024);struct.pack_into('<I',h,20,65536*16)
iv=sum((k%8)<<(3*k) for k in range(16)).to_bytes(6,'little');payload=b''.join(bytes((a,b))+iv+bytes((a,b))+iv for a in range(256) for b in range(256));out=np.asarray(Image.open(io.BytesIO(bytes(h)+payload)).convert('RGB'))[:,:,0].reshape(256,4,256,4).transpose(0,2,1,3).reshape(65536,16)[:,:8]
a=np.repeat(np.arange(256),256);b=np.tile(np.arange(256),256);p=np.stack([a,b]+[np.where(a>b,((7-k)*a+k*b)//7,((5-k)*a+k*b)//5 if k<=4 else (0 if k==5 else 255)) for k in range(1,7)],-1)
assert np.array_equal(p,out)
(root/'palette-audit.json').write_text(json.dumps({'endpoint_pairs':65536,'palette_entries':524288,'mismatch':0,'Pillow':Image.__version__},indent=2))
for name,row in r.items():
 print(name,round(row['seconds'],3),[(k,round(v['base_point']['angle_deg']['rms'],4),round(v['random_trilinear']['angle_deg']['rms'],4),round(v['aniso_proxy']['angle_deg']['rms'],4),round(v['motion_vector_residual']['rms'],6)) for k,v in row['metrics'].items()])
