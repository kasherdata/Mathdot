import json,numpy as np
D=json.load(open('native.json')); R=D['rows']; dec=np.array(json.load(open('decoded.json'))).reshape(-1,4,16,2)
src=np.array([np.stack([r['x'],r['y']],axis=-1) for r in R])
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
ide=np.array([[ideal(r[k]) for k in ['native','scalar','joint','strict']] for r in R])
assert np.array_equal(dec,np.floor(ide+1e-8))
ref=nor(src)[:,None,:,:]
for title,x in [('native_cpu',dec),('ideal',ide)]:
    e=np.sum((nor(x)-ref)**2,axis=-1)
    print(title,'ALL rms chord degrees-equiv',np.sqrt(e.mean((0,2)))*180/np.pi,'max',np.sqrt(e.max((0,2)))*180/np.pi)
    print('sse regressions',np.sum(e.sum(2)>e[:,0:1,:].sum(2)+1e-15,axis=0),'max regressions',np.sum(e.max(2)>e[:,0:1,:].max(2)+1e-15,axis=0))
    for f in range(8):
        a=e[f*48:(f+1)*48];print(f,np.sqrt(a.mean((0,2)))*180/np.pi)
    assert not np.any(e[:,3].sum(1)>e[:,0].sum(1)+1e-15)
    assert not np.any(e[:,3].max(1)>e[:,0].max(1)+1e-15)
print('changed',np.sum(np.any(dec!=dec[:,0:1],axis=(2,3)),axis=0))
print('timing us/block',D['us_per_block'])
# 48 independently generated blocks per family arranged 8 x 6; sample across block boundaries.
def tiled(a):return a.reshape(6,8,4,4,2).transpose(0,2,1,3,4).reshape(24,32,2)
def sample(a,px,py):
    i=np.floor(px).astype(int);j=np.floor(py).astype(int);x=px-i;y=py-j
    return (a[j%24,i%32]*(1-x)[:,None]*(1-y)[:,None]+a[j%24,(i+1)%32]*x[:,None]*(1-y)[:,None]+a[(j+1)%24,i%32]*(1-x)[:,None]*y[:,None]+a[(j+1)%24,(i+1)%32]*x[:,None]*y[:,None])
rng=np.random.default_rng(183771)
px=rng.uniform(0,32,8192);py=rng.uniform(0,24,8192)
def ms(a,b):
    return np.sum((a-b)**2)
for title,data in [('cpu',dec),('ideal',ide)]:
    sums=np.zeros((4,3))
    for f in range(8):
        z=src[48*f:48*(f+1)];a=tiled(z);r=nor(sample(a,px,py));r2=nor(sample(a,px+.317,py-.213))
        rows=[]
        for c in range(4):
            a=tiled(data[48*f:48*(f+1),c]);v=nor(sample(a,px,py));v2=nor(sample(a,px+.317,py-.213))
            e=np.sum((v-r)**2,axis=1)
            rows.append([e.sum(),e.max(),ms(v2-v,r2-r)])
        rows=np.array(rows);sums[:,0]+=rows[:,0];sums[:,1]=np.maximum(sums[:,1],rows[:,1]);sums[:,2]+=rows[:,2]
        print(title,'filter family',f,rows.tolist())
    print(title,'filter total [SSE,max sq,motion SSE]',sums.tolist())
