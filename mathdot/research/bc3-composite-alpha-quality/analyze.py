import json,numpy as np
D=json.load(open('native.json'));R=D['rows'];src=np.array([r['input'] for r in R])/255;dec=np.array(json.load(open('decoded.json'))).reshape(-1,4,16,4)/255
def lin(c):
    return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def error(a,b):
    # RGBA both linear RGB, straight alpha
    delta=a[...,3:4]-b[...,3:4]
    d=b[...,:3]*b[...,3:4]-a[...,:3]*a[...,3:4]
    mean=np.sum(d*d+d*delta+delta*delta/3,axis=-1)
    worst=np.sum(np.maximum(d*d,(d+delta)**2),axis=-1)
    return mean,worst,np.sum(delta*delta,axis=-1)
def lc(x):
    return np.concatenate([lin(x[...,:3]),x[...,3:4]],-1)
def metrics(a,b):
    m,w,z=error(a,b)
    return np.stack([m.sum(-1),w.sum(-1),w.max(-1),z.sum(-1),z.max(-1)],-1)
ref=lc(src)[:,None]
v=lc(dec);m=metrics(ref,v)
print('native bytes mismatch',D['native_failures'],'us/block scalar and joint',D['us_per_block'])
print('SSE mean background, worst corner, peak worst, alpha SSE, peak alpha')
print('all',m.sum(0).tolist())
print('max/worst',m[:,:,2].max(0),'alpha peak',m[:,:,4].max(0))
print('guard regressions',np.sum(m>m[:,0:1]+1e-14,axis=0).tolist())
assert not np.any(m[:,2]>m[:,0]+1e-14)
assert not np.any(m[:,3,:3]>m[:,0,:3]+1e-14)
mask=((src[:,:,3]==0)|(src[:,:,3]==1))&(dec[:,0,:,3]==src[:,:,3])
assert (dec[:,2,:,3][mask]==src[:,:,3][mask]).all()
assert (dec[:,3,:,3][mask]==src[:,:,3][mask]).all()
print('changed',np.sum(np.any(dec!=dec[:,0:1],axis=(2,3)),axis=0),'protected endpoint texels',mask.sum())
# Independent exact evaluation of worst over 8 corners and uniform background quadrature.
from itertools import product
a=ref;b=v
corners=np.array(list(product([0,1],repeat=3)))
d=b[...,:3]*b[...,3:4]-a[...,:3]*a[...,3:4]
dd=a[...,3:4]-b[...,3:4]
exact=np.stack([np.sum((d+dd*c)**2,axis=-1) for c in corners])
mean,worst,_=error(a,b)
assert np.max(abs(exact.max(0)-worst))<1e-12
# Tensor 2-point Gauss integrates quadratic exactly.
g=[.5-.5/np.sqrt(3),.5+.5/np.sqrt(3)]
quad=np.stack([np.sum((d+dd*np.array(c))**2,axis=-1) for c in product(g,repeat=3)]).mean(0)
assert np.max(abs(quad-mean))<1e-12
# Hardware filters linear RGB and alpha separately, then straight-alpha composition.
def tiled(a):return a.reshape(6,8,4,4,4).transpose(0,2,1,3,4).reshape(24,32,4)
def sample(a,px,py):
    i=np.floor(px).astype(int);j=np.floor(py).astype(int);x=px-i;y=py-j
    return a[j%24,i%32]*(1-x)[:,None]*(1-y)[:,None]+a[j%24,(i+1)%32]*x[:,None]*(1-y)[:,None]+a[(j+1)%24,i%32]*(1-x)[:,None]*y[:,None]+a[(j+1)%24,(i+1)%32]*x[:,None]*y[:,None]
rng=np.random.default_rng(0x817ab1);px=rng.uniform(0,32,8192);py=rng.uniform(0,24,8192)
tot=np.zeros((4,4))
for f in range(8):
    r=tiled(lc(src[f*48:(f+1)*48]));ref=sample(r,px,py);ref2=sample(r,px+.317,py-.213)
    rows=[]
    for c in range(4):
        a=tiled(v[f*48:(f+1)*48,c]);b=sample(a,px,py);b2=sample(a,px+.317,py-.213);me,we,al=error(ref,b)
        # Motion composite error change: quadratic in common background.
        d=(b2[:,:3]*b2[:,3:4]-ref2[:,:3]*ref2[:,3:4])-(b[:,:3]*b[:,3:4]-ref[:,:3]*ref[:,3:4])
        da=(ref2[:,3:4]-b2[:,3:4])-(ref[:,3:4]-b[:,3:4])
        motion=np.sum(d*d+d*da+da*da/3)
        rows.append([me.sum(),we.sum(),we.max(),motion])
    rows=np.array(rows);tot[:,0:2]+=rows[:,0:2];tot[:,2]=np.maximum(tot[:,2],rows[:,2]);tot[:,3]+=rows[:,3]
    print('family',f,'filter mean/worst/peak/motion',rows.tolist())
print('total filter',tot.tolist())
