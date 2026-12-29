from pathlib import Path
import numpy as np,json
exec(Path('analyze.py').read_text().split("ref=lc(src)")[0])
def ideal(q):
    a,b=q[:2];pa=[a,b]
    if a>b:pa.extend(((7-k)*a+k*b)/7 for k in range(1,7))
    else:pa.extend(((5-k)*a+k*b)/5 for k in range(1,5));pa.extend([0,255])
    def rgb565(c):return np.array([(c>>11)/31,((c>>5)&63)/63,(c&31)/31])
    c=rgb565(q[8]|q[9]<<8);d=rgb565(q[10]|q[11]<<8)
    pc=[c,d,(2*c+d)/3,(c+2*d)/3]
    ai=int.from_bytes(bytes(q[2:8]),'little');ci=int.from_bytes(bytes(q[12:16]),'little')
    return np.array([np.r_[pc[(ci>>(2*i))&3],pa[(ai>>(3*i))&7]/255] for i in range(16)])
ide=np.array([[ideal(r[k]) for k in ['native','scalar','strict','author']] for r in R])
data=[lc(dec),lc(ide)];ref=lc(src)
tex=np.stack([metrics(ref[:,None],x) for x in data],axis=2)
print('ideal guard regressions',np.sum(tex[:,:,1]>tex[:,0:1,1]+1e-14,axis=0).tolist())
def tiled(a):return a.reshape(6,8,4,4,4).transpose(0,2,1,3,4).reshape(24,32,4)
def sample(a,px,py):
    i=np.floor(px).astype(int);j=np.floor(py).astype(int);x=px-i;y=py-j
    return a[j%24,i%32]*(1-x)[:,None]*(1-y)[:,None]+a[j%24,(i+1)%32]*x[:,None]*(1-y)[:,None]+a[(j+1)%24,i%32]*(1-x)[:,None]*y[:,None]+a[(j+1)%24,(i+1)%32]*x[:,None]*y[:,None]
def met(a,r,r2,px,py):
    b=sample(a,px,py);b2=sample(a,px+.317,py-.213)
    m,w,z=error(r,b)
    d=(b2[:,:3]*b2[:,3:4]-r2[:,:3]*r2[:,3:4])-(b[:,:3]*b[:,3:4]-r[:,:3]*r[:,3:4])
    da=(r2[:,3:4]-b2[:,3:4])-(r[:,3:4]-b[:,3:4])
    motion=np.sum(d*d+d*da+da*da/3)
    return np.array([m.sum(),w.sum(),w.max(),motion,z.sum(),z.max()])
rng=np.random.default_rng(0x374f8b1);px=rng.uniform(0,32,4096);py=rng.uniform(0,24,4096)
rng=np.random.default_rng(0x10398cf);hx=rng.uniform(0,32,16384);hy=rng.uniform(0,24,16384)
tot=np.zeros((3,2,6));counts=[0,0];holdfail=0;relativefail=0
def add(t,a):
    t[:,[0,1,3,4]]+=a[:,[0,1,3,4]];t[:,2]=np.maximum(t[:,2],a[:,2]);t[:,5]=np.maximum(t[:,5],a[:,5])
for f in range(8):
    o=f*48;r0=tiled(ref[o:o+48]);r=sample(r0,px,py);r2=sample(r0,px+.317,py-.213);hr=sample(r0,hx,hy);hr2=sample(r0,hx+.317,hy-.213)
    imgs=[x[o:o+48,0].copy() for x in data];now=np.stack([met(tiled(i),r,r2,px,py) for i in imgs]);choice=np.zeros(48,dtype=int)
    rawalpha=src[o:o+48,:,3];protected=((rawalpha==0)|(rawalpha==1))&(dec[o:o+48,0,:,3]==rawalpha)
    def hold():return np.stack([met(tiled(i),hr,hr2,hx,hy) for i in imgs])
    h0=hold();add(tot[0],h0)
    for st,k in enumerate([1,2]):
        for i in range(48):
            if np.any(tex[o+i,k]>tex[o+i,0]+1e-14) or np.any(tex[o+i,k]>tex[o+i,choice[i]]+1e-14):continue
            if np.any(dec[o+i,k,:,3][protected[i]]!=rawalpha[i][protected[i]]):continue
            if np.all(tex[o+i,k]==tex[o+i,choice[i]]):continue
            trial=[img.copy() for img in imgs]
            for j,img in enumerate(trial):img[i]=data[j][o+i,k]
            m=np.stack([met(tiled(i),r,r2,px,py) for i in trial])
            if np.all(m<=now+1e-14) and np.any(m<now-1e-14):imgs=trial;now=m;choice[i]=k;counts[st]+=1
        h=hold();add(tot[st+1],h)
        if np.any(h>h0+1e-14):holdfail+=1
        if st==0:hs=h.copy()
        elif np.any(h>hs+1e-14):relativefail+=1
        print('family',f,'stage',st,'holdout',h.tolist(),'raw',h0.tolist())
print('counts',counts,'native family-stage holdout fail',holdfail,'hybrid relative fail',relativefail)
print('total heldout CPU/ideal metrics raw/scalar/hybrid',tot.tolist())
