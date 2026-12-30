import sys,hashlib, numpy as np
from PIL import Image
from pathlib import Path
p=Path(sys.argv[1]); raw=p.read_bytes()
a=np.asarray(Image.open(p).convert('RGB'))
if a.shape!=(33,1089,3):raise ValueError(a.shape)
x,y=np.meshgrid(np.arange(1089),np.arange(33))
expected=np.floor(np.stack((x%33,y,x//33),-1)*255/32+.5).astype('uint8')
print(dict(sha256=hashlib.sha256(raw).hexdigest(),pixels=33*1089,channel_mismatches=int(np.count_nonzero(a!=expected)),endpoints=[a[0,0].tolist(),a[-1,-1].tolist()],axis=a[0,:33,0].tolist()))
