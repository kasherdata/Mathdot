import numpy as np,json,hashlib
from microdetail_corrected import *
out={}
for name in ['wood_floor','fabric_leather_01','rock_04']:
 A=R.public(name);D=[residual(A[y:y+N,x:x+N]) for x,y in [(0,0),(512,0),(0,512),(512,512)]]
 for count,rank,phys in [(64,2,False),(128,3,True),(128,3,False)]:
  W,meta=fit(D,count,rank,phys);W,nb=wave_pack(W);blob=bytearray()
  for x,y,c,b in W:
   blob.extend(np.array([x,y],dtype='<i2').tobytes());blob.extend(np.stack((c.real,c.imag),-1).astype('<f2').tobytes())
  words=np.frombuffer(blob,'<u4');assert len(words)==8*len(W)
  out[f'{name}-{count}-'+('height' if phys else 'full')]=dict(wave_count=len(W),seed=607,detail_period=128,cell_size=64,words=[int(x) for x in words],sha256=hashlib.sha256(blob).hexdigest(),model=meta)
print(json.dumps(out))
