# Independent deterministic selection and holdout; finite sampled gates, not continuum proof.
import numpy as np,json
from pathlib import Path
exec(Path('analyze.py').read_text().split('for title,x in')[0])
def tiled(a):return a.reshape(6,8,4,4,2).transpose(0,2,1,3,4).reshape(24,32,2)
def sample(a,px,py):
    i=np.floor(px).astype(int);j=np.floor(py).astype(int);x=px-i;y=py-j
    return (a[j%24,i%32]*(1-x)[:,None]*(1-y)[:,None]+a[j%24,(i+1)%32]*x[:,None]*(1-y)[:,None]+a[(j+1)%24,i%32]*(1-x)[:,None]*y[:,None]+a[(j+1)%24,(i+1)%32]*x[:,None]*y[:,None])
def metrics(img,r,r2,px,py):
    v=nor(sample(img,px,py));v2=nor(sample(img,px+.317,py-.213));e=np.sum((v-r)**2,axis=1)
    return np.array([e.sum(),e.max(),np.sum(((v2-v)-(r2-r))**2)])
data=[dec,ide];tex=[]
for x in data:
    e=np.sum((nor(x)-ref)**2,axis=-1)
    tex.append(np.stack([e.sum(axis=2),e.max(axis=2)],axis=-1))
tex=np.stack(tex,axis=2)
rng=np.random.default_rng(781924); px=rng.uniform(0,32,4096);py=rng.uniform(0,24,4096)
rng2=np.random.default_rng(931244); hx=rng2.uniform(0,32,16384);hy=rng2.uniform(0,24,16384)
totals=np.zeros((3,2,3));fail=0;hold_fail=0;relative_fail=0;counts=[0,0];selected=[]
for f in range(8):
    o=f*48;a=tiled(src[o:o+48]);r=nor(sample(a,px,py));r2=nor(sample(a,px+.317,py-.213))
    hr=nor(sample(a,hx,hy));hr2=nor(sample(a,hx+.317,hy-.213))
    imgs=[x[o:o+48,0].copy() for x in data]
    now=np.stack([metrics(tiled(img),r,r2,px,py) for img in imgs])
    choice=np.zeros(48,dtype=int)
    def hold():
        return np.stack([metrics(tiled(img),hr,hr2,hx,hy) for img in imgs])
    hbase=hold()
    def add(sum0,b):
        sum0[:,0]+=b[:,0];sum0[:,1]=np.maximum(sum0[:,1],b[:,1]);sum0[:,2]+=b[:,2]
    add(totals[0],hbase)
    for stage,k in enumerate([1,3]):
        for i in range(48):
            if np.any(tex[o+i,k]>tex[o+i,0]+1e-15):continue
            # Stage 2 also requires better per-block dual-decoder texel SSE/max vs current block.
            if np.any(tex[o+i,k]>tex[o+i,choice[i]]+1e-15):continue
            if np.all(tex[o+i,k]==tex[o+i,choice[i]]):continue
            trial=[img.copy() for img in imgs]
            for j,img in enumerate(trial):img[i]=data[j][o+i,k]
            m=np.stack([metrics(tiled(img),r,r2,px,py) for img in trial])
            if np.all(m<=now) and np.any(m<now):
                imgs=trial;now=m;choice[i]=k;counts[stage]+=1
        h=hold();add(totals[stage+1],h)
        if np.any(h>hbase+1e-15):hold_fail+=1
        if stage==0: hs=h.copy()
        elif np.any(h>hs+1e-15):relative_fail+=1
        print('family',f,'stage',stage,'heldout',h.tolist(),'vs native',hbase.tolist())
    selected.extend(choice.tolist())
print('selected stage counts',counts,'holdout family-stage vs native regressions',hold_fail)
print('heldout totals raw/scalar-guard/hybrid',totals.tolist())
print('heldout hybrid vs scalar worse metrics',np.sum(totals[2]>totals[1]),'family regressions vs guarded scalar',relative_fail)
np.save('selection.npy',np.array(selected))
