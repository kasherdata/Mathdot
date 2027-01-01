# Locked input corpus and deterministic choices: no GPU retuning.
import gzip,json,numpy as np
from pathlib import Path
import sys
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path('..')
def nor(x):
    xy=x/127.5-1; z=np.sqrt(np.maximum(0,1-np.sum(xy*xy,axis=-1,keepdims=True)))
    v=np.concatenate([xy,z],axis=-1);return v/np.linalg.norm(v,axis=-1,keepdims=True)
def ideal(block):
    o=np.zeros((16,2))
    for c in range(2):
        a,b=block[8*c:8*c+2];p=[a,b]
        if a>b:p.extend(((7-k)*a+k*b)/7 for k in range(1,7))
        else:p.extend(((5-k)*a+k*b)/5 for k in range(1,5));p.extend([0,255])
        code=int.from_bytes(bytes(block[8*c:8*c+8]),'little')
        o[:,c]=[p[(code>>(16+3*i))&7] for i in range(16)]
    return o
def tiled(a):return a.reshape(6,8,4,4,2).transpose(0,2,1,3,4).reshape(24,32,2)
def sample(a,px,py):
    i=np.floor(px).astype(int);j=np.floor(py).astype(int);x=px-i;y=py-j
    return (a[j%24,i%32]*(1-x)[:,None]*(1-y)[:,None]+a[j%24,(i+1)%32]*x[:,None]*(1-y)[:,None]+a[(j+1)%24,i%32]*(1-x)[:,None]*y[:,None]+a[(j+1)%24,(i+1)%32]*x[:,None]*y[:,None])
def metrics(img,r,r2,px,py):
    v=nor(sample(img,px,py));v2=nor(sample(img,px+.317,py-.213));e=np.sum((v-r)**2,axis=1)
    return np.array([e.sum(),e.max(),np.sum(((v2-v)-(r2-r))**2)])
names=['native','scalar','joint','strict']; images=[]
for corpus in ['', 'coherent-case']:
    p=root/corpus
    R=json.load(gzip.open(p/'rows.json.gz')); dec=np.array(json.load(gzip.open(p/'decoded.json.gz'))).reshape(-1,4,16,2)
    src=np.array([np.stack([r['x'],r['y']],axis=-1) for r in R]); ide=np.array([[ideal(r[k]) for k in names] for r in R]);ref=nor(src)[:,None,:,:]
    data=[dec,ide];tex=[];counts=[0,0]
    for x in data:
        e=np.sum((nor(x)-ref)**2,axis=-1);tex.append(np.stack([e.sum(2),e.max(2)],axis=-1))
    tex=np.stack(tex,axis=2)
    rng=np.random.default_rng(781924);px=rng.uniform(0,32,4096);py=rng.uniform(0,24,4096)
    for f in range(8):
        o=f*48;a=tiled(src[o:o+48]);r=nor(sample(a,px,py));r2=nor(sample(a,px+.317,py-.213))
        imgs=[x[o:o+48,0].copy() for x in data];now=np.stack([metrics(tiled(img),r,r2,px,py) for img in imgs]);choice=np.zeros(48,dtype=int)
        out={'name':('coherent' if corpus else 'independent')+str(f),'family':f,'raw':a.astype(int).ravel().tolist()}
        for k in ['native','scalar','strict']:out[k]=[v for row in R[o:o+48] for v in row[k]]
        for st,k in enumerate([1,3]):
            for i in range(48):
                if np.any(tex[o+i,k]>tex[o+i,0]+1e-15) or np.any(tex[o+i,k]>tex[o+i,choice[i]]+1e-15) or np.all(tex[o+i,k]==tex[o+i,choice[i]]):continue
                trial=[img.copy() for img in imgs]
                for j,img in enumerate(trial):img[i]=data[j][o+i,k]
                m=np.stack([metrics(tiled(img),r,r2,px,py) for img in trial])
                if np.all(m<=now) and np.any(m<now):imgs=trial;now=m;choice[i]=k;counts[st]+=1
            out['guarded_scalar' if st==0 else 'hybrid']=[v for i,c in enumerate(choice) for v in R[o+i][names[c]]]
        images.append(out)
    assert counts==([244,41] if corpus else [307,69]),counts
assert len(images)==16
Path('fixture.json').write_text(json.dumps({'images':images},separators=(',',':')))
