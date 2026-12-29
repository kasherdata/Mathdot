"""F32 fixed-row candidate only. No actual sampler/storage/hardware."""
import json,numpy as np
from pathlib import Path
F=np.float32
data=json.loads(Path('fixture.json').read_text())
counts={0:0,1:0,2:0};mx=vis=0.;half_diffs=0
for row in data:
    n,f,u,s=map(F,row['params']);hi,lo,slope=map(F,row['root']);r=F(row['r'])
    if row['mode']!=0:status=0
    else:
        c=F(F(F(hi-r)+lo)*slope)
        if not ((c<0 and row['near']) or (c>0 and row['far'])):c=F(0)
        status=1 if np.isfinite(c) and abs(c)<=65504 else 2
        if status==1:
            e=abs(float(c)-row['ref']);mx=max(mx,e)
            if abs(row['ref'])<=32:vis=max(vis,e)
            assert e<=max(1e-4,abs(row['ref'])*4e-7)
            actual=int(np.float16(c).view(np.uint16));half_diffs+=actual!=row['half_bits']
            assert actual==row['half_bits']
    assert status==row['status'];counts[status]+=1
assert counts=={0:18,1:272,2:36} and vis<1e-4
base=[r for r in data if r['label']=='D32_focus'];d24=[r for r in data if r['label']=='D24_represented_proxy']
print('counts',counts,'max_error',mx,'visible',vis,'half_diffs',half_diffs)
print('D32 samples',len(set(r['r'] for r in base)),'D24 represented proxy',len(set(r['r'] for r in d24)),'CoC reference RMS deviation',np.sqrt(np.mean([(p['ref']-q['ref'])**2 for p,q in zip(base,d24)])))
