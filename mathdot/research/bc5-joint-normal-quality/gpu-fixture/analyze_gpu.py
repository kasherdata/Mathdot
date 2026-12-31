import numpy as np,json,sys
from pathlib import Path
d=json.load(open('fixture.json'))['images'];options=['raw','native','scalar','strict','guarded_scalar','hybrid']
W,H=32,24;N=4096;C=W*H
p=Path(sys.argv[1] if len(sys.argv)>1 else 'gpu-captures');q=np.fromfile(p/'query.f32','<f4').astype(float).reshape(-1,2)
assert q.shape==(C+2*N,2)
def ideal(block):
    o=np.zeros((16,2))
    for c in range(2):
        a,b=block[8*c:8*c+2];v=[a,b]
        if a>b:v.extend(((7-k)*a+k*b)/7 for k in range(1,7))
        else:v.extend(((5-k)*a+k*b)/5 for k in range(1,5));v.extend([0,255])
        code=int.from_bytes(bytes(block[8*c:8*c+8]),'little')
        o[:,c]=[v[(code>>(16+3*i))&7] for i in range(16)]
    return o
def tiled(a):return np.array(a).reshape(6,8,4,4,2).transpose(0,2,1,3,4).reshape(H,W,2)
def untile(a):return a.reshape(6,4,8,4).transpose(0,2,1,3).reshape(48,16)
def normal(a):
    xy=2*a-1;z=np.sqrt(np.maximum(0,1-np.sum(xy*xy,axis=-1,keepdims=True)))
    v=np.concatenate([xy,z],axis=-1);return v/np.linalg.norm(v,axis=-1,keepdims=True)
def sample(a):
    px=q[:,0]*W-.5;py=q[:,1]*H-.5;i=np.floor(px).astype(int);j=np.floor(py).astype(int);x=px-i;y=py-j
    return a[j%H,i%W]*(1-x)[:,None]*(1-y)[:,None]+a[j%H,(i+1)%W]*x[:,None]*(1-y)[:,None]+a[(j+1)%H,i%W]*(1-x)[:,None]*y[:,None]+a[(j+1)%H,(i+1)%W]*x[:,None]*y[:,None]
def metric(v,r):
    e=np.sum((v-r)**2,axis=-1);return np.array([e.sum(),e.max(),np.sum(((v[1::2]-v[::2])-(r[1::2]-r[::2]))**2)])
fail=[];tot=np.zeros((6,3));max_native=0;max_linear=0;strict_bad=0;hold_bad=0
for item in d:
    point=[];filtered=[];rpoint=None;rfilter=None
    for k in options:
        v=np.fromfile(p/(item['name']+'_'+k+'.f32'),'<f4').astype(float).reshape(-1,4)
        assert v.shape==(len(q),4) and np.isfinite(v).all()
        cent=v[:C,:2].reshape(H,W,2)
        if k=='raw':
            expect=np.array(item[k]).reshape(H,W,2)/255
            if np.max(abs(cent-expect))>2e-6:fail.append((item['name'],k,'raw point mismatch'))
            rpoint=normal(cent);rfilter=normal(v[C:,2:])
        else:
            ep=tiled([ideal(item[k][i:i+16]) for i in range(0,len(item[k]),16)])/255
            err=np.max(abs(cent-ep));max_native=max(max_native,err)
            if err>1.01/255:fail.append((item['name'],k,'BC5 point deviation',float(err)))
        err=np.max(abs(sample(cent)-v[:,2:]));max_linear=max(max_linear,err)
        # Hardware sampler subtexel coordinate precision can differ from binary64 reconstruction.
        if err>2.1/255:fail.append((item['name'],k,'linear mismatch',float(err)))
        if item['family']==7 and np.max(abs(cent-np.array(item['raw']).reshape(H,W,2)/255))>2e-6:fail.append((item['name'],k,'constant endpoint mismatch'))
        point.append(untile(np.sum((normal(cent)-rpoint)**2,axis=-1)))
        filtered.append(metric(normal(v[C:,2:]),rfilter))
    a=np.array(point);m=np.array(filtered)
    bad=(a[3].sum(1)>a[1].sum(1)+1e-12)|(a[3].max(1)>a[1].max(1)+1e-12)
    strict_bad+=np.count_nonzero(bad)
    if np.any(m[5]>m[4]+1e-12) or np.any(m[5]>m[1]+1e-12):
        hold_bad+=1;fail.append((item['name'],'hybrid','hardware filtered family regression'))
    tot[:,0]+=m[:,0];tot[:,1]=np.maximum(tot[:,1],m[:,1]);tot[:,2]+=m[:,2]
    print(item['name'],'texel RMS deg-equiv',np.sqrt(a.mean((1,2)))*180/np.pi,'filtered SSE/max/motion',m.tolist())
if strict_bad:fail.append(('strict','hardware per-block texel regression',strict_bad))
if not tot[5,0]<tot[1,0] or not tot[5,2]<tot[1,2]:fail.append(('hybrid','no nontrivial hardware improvement'))
print('max point ideal deviation',max_native,'max linear decoder residual',max_linear,'strict bad blocks',strict_bad,'hybrid bad families',hold_bad)
print('total heldout',tot.tolist(),'failures',fail)
sys.exit(bool(fail))
