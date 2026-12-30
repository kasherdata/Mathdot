"""Verify packing the same clamp guard in unused step bits; hardware-shaped point metadata."""
import sys,json,runpy
from pathlib import Path
import numpy as np
P=Path(sys.argv[1]).resolve();sys.argv=['height_codec.py',str(P)]
import height_codec as H
H.P=P
def uniform(a,B):
 n=len(a);B=min(B,n);g=n//B;codes=np.empty((n,n),np.uint8);meta=np.empty((g,g),'<u4');expected=np.empty_like(a)
 for y in range(g):
  for x in range(g):
   s=np.s_[y*B:(y+1)*B,x*B:(x+1)*B];v=np.rint(a[s]).astype(np.int64);base=int(v.min());step=max(1,int(np.ceil((int(v.max())-base)/255)));q=np.clip(np.rint((v-base)/step),0,255).astype(np.uint8);z=base+q.astype(np.int64)*step
   assert step<=257
   meta[y,x]=base|(step<<16)|(int(np.any(z>65535))<<25);codes[s]=q;expected[s]=np.minimum(z,65535)
 packed=meta.tobytes();out=np.empty_like(expected)
 for y in range(n):
  for x in range(n):
   j=4*((y//B)*g+x//B);h=int.from_bytes(packed[j:j+4],'little');c=int(np.rint(np.float32(codes[y,x])/np.float32(255)*np.float32(255)));out[y,x]=min(65535,(h&65535)+c*((h>>16)&511))
 assert np.array_equal(expected,out)
 return {'points':a.size,'metadata_bytes':len(packed),'clamp_flags':int(np.sum((meta>>25)&1))}
out={}
for k,a in [(x,H.synthetic(x)) for x in ['plane','smooth','pits','brick','weave','rough']]+list(H.public()):
 out[k]={str(B):[uniform(m,B) for m in H.mips(a)] for B in (8,16)}
print(json.dumps(out,indent=2))
