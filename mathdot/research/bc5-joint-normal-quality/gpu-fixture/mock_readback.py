# CPU simulation of analytic/byte-floor sampling solely to validate analyzer wiring.
# Neither outputs nor logs are GPU evidence.
import numpy as np,json,sys
from pathlib import Path
d=json.load(open('fixture.json'))['images'];options=['raw','native','scalar','strict','guarded_scalar','hybrid'];W,H=32,24;N=4096
state=0x6aed2391
def rnd():
    global state
    state=(state^(state<<13))&0xffffffff;state=(state^(state>>17))&0xffffffff;state=(state^(state<<5))&0xffffffff
    return state/4294967296
q=[((x+.5)/W,(y+.5)/H) for y in range(H) for x in range(W)]
for i in range(N):
    x=rnd()*W;y=rnd()*H
    q.extend([((x+.5)/W,(y+.5)/H),((x+.5+.317)/W,(y+.5-.213)/H)])
q=np.array(q,dtype='<f4')
# Independent mock decode, actual analyzer still has its own implementation.
def decode(b):
    a=np.empty((16,2))
    for c in range(2):
        t=b[c*8:c*8+8];a0=t[0];a1=t[1];k=7 if a0>a1 else 5
        pal=[a0,a1]+[(a0*(k-i)+a1*i)/k for i in range(1,k)]
        if k==5:pal.extend([0,255])
        bits=sum(x<<(8*i) for i,x in enumerate(t[2:]))
        a[:,c]=[pal[(bits>>(3*i))&7] for i in range(16)]
    return a
for mode in ['ideal','floor']:
    p=Path('mock-'+mode);p.mkdir(exist_ok=True);q.tofile(p/'query.f32')
    for item in d:
        for k in options:
            if k=='raw':a=np.array(item[k]).reshape(H,W,2)/255
            else:
                v=[decode(item[k][i:i+16]) for i in range(0,len(item[k]),16)]
                a=np.array(v).reshape(6,8,4,4,2).transpose(0,2,1,3,4).reshape(H,W,2)
                if mode=='floor':a=np.floor(a+1e-8)
                a/=255
            uv=q.astype(float)
            near=a[np.floor(uv[:,1]*H).astype(int)%H,np.floor(uv[:,0]*W).astype(int)%W]
            x=uv[:,0]*W-.5;y=uv[:,1]*H-.5;i=np.floor(x).astype(int);j=np.floor(y).astype(int);x=x-i;y=y-j
            lin=a[j%H,i%W]*(1-x)[:,None]*(1-y)[:,None]+a[j%H,(i+1)%W]*x[:,None]*(1-y)[:,None]+a[(j+1)%H,i%W]*(1-x)[:,None]*y[:,None]+a[(j+1)%H,(i+1)%W]*x[:,None]*y[:,None]
            np.column_stack([near,lin]).astype('<f4').tofile(p/(item['name']+'_'+k+'.f32'))
