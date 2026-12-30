"""Actual R8 code/packed-metadata payload for one public rock and wood crop.
Regenerate from hash-verified source PNGs; no external images redistributed.
"""
import sys,json,hashlib,base64,math
from pathlib import Path
import numpy as np
import height_codec as H
P=Path(sys.argv[1]).resolve();H.P=P
out={}
for k,a in H.public():
 if k not in ['rock_04-heldout','wood_floor-heldout']:continue
 M=H.mips(a);code=bytearray();meta=bytearray();levels=[]
 for l,A in enumerate(M):
  n=len(A);B=min(16,n);g=n//B;Q=np.empty((n,n),np.uint8);D=np.empty_like(A);M0=np.empty((g,g),'<u4')
  for y in range(g):
   for x in range(g):
    s=np.s_[y*B:(y+1)*B,x*B:(x+1)*B];v=np.rint(A[s]).astype(np.int64);base=int(v.min());step=max(1,math.ceil((int(v.max())-base)/255));q=np.clip(np.rint((v-base)/step),0,255).astype(np.uint8);z=base+q.astype(np.int64)*step
    assert step<=257;Q[s]=q;D[s]=np.minimum(z,65535);M0[y,x]=base|(step<<16)|(int(np.any(z>65535))<<25)
  cb=Q.tobytes();mb=M0.tobytes();levels.append({'level':l,'size':n,'block':B,'code_offset':len(code),'code_bytes':len(cb),'meta_offset':len(meta),'meta_bytes':len(mb),'fine':H.cert(A,D,.1),'material':H.cert(A,D,.02)});code.extend(cb);meta.extend(mb)
 for name,b in [('code',code),('meta',meta)]:
  z=base64.b64encode(b).decode()
  for i in range(0,len(z),12000):(P/(k+'-'+name+'-'+str(i//12000)+'.b64')).write_text(z[i:i+12000]+'\n')
 out[k]={'code_bytes':len(code),'meta_bytes':len(meta),'level_descriptor_bytes':16*len(M),'code_sha256':hashlib.sha256(code).hexdigest(),'meta_sha256':hashlib.sha256(meta).hexdigest(),'levels':levels}
(P/'payload-manifest.json').write_text(json.dumps(out,indent=2))
