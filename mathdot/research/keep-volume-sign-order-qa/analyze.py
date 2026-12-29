import json,numpy as np,itertools
from scipy.spatial.transform import Rotation
D=json.load(open('fixture.json'))['rows'];N=json.load(open('native.json'))
rng=np.random.default_rng(0x77dd82)
def extract(b):
    # Direct shader branch transcription (CPU emulation), preserving its Gram-Schmidt order.
    x=b[:,0]/np.linalg.norm(b[:,0]);y=b[:,1]-x*np.dot(x,b[:,1]);y=y/np.linalg.norm(y);z=np.cross(x,y)
    trace=x[0]+y[1]+z[2]
    if trace>0:q=np.array([y[2]-z[1],z[0]-x[2],x[1]-y[0],1+trace])
    elif x[0]>y[1] and x[0]>z[2]:q=np.array([1+x[0]-y[1]-z[2],x[1]+y[0],z[0]+x[2],y[2]-z[1]])
    elif y[1]>z[2]:q=np.array([x[1]+y[0],1+y[1]-x[0]-z[2],y[2]+z[1],z[0]-x[2]])
    else:q=np.array([z[0]+x[2],y[2]+z[1],1+z[2]-x[0]-y[1],x[1]-y[0]])
    q=q.astype(b.dtype);q/=np.linalg.norm(q)
    return q,np.column_stack([x,y,z]).T@b
def dual(q,t):
    return .5*np.r_[t*q[3]+np.cross(t,q[:3]),-t@q[:3]]
def source(q,w,order):
    r=np.zeros(4,dtype=q.dtype);s=np.ones(len(q),dtype=q.dtype)
    for i in order:
        if w[i]<=0:continue
        if q[i]@r<0:s[i]=-1
        r+=q[i]*s[i]*w[i]
    return s
def anchor(q,w):
    i=np.argmax(w);return np.where(q@q[i]<0,-1.,1.)
def optimal(q,w):
    i=np.argmax(w);others=[j for j in range(len(w)) if j!=i];ss=np.ones((2**len(others),len(w)))
    for j,signs in enumerate(itertools.product([-1.,1.],repeat=len(others))):ss[j,others]=signs
    sq=(ss*w)@q;norm=np.sum(sq*sq,axis=1);ix=np.argsort(-norm,kind='stable')
    return ss[ix[0]],norm[ix[0]],norm[ix[0]]-norm[ix[1]]
def transform(q,d,scale,w,s,p):
    qq=np.sum((w*s)[:,None]*q,axis=0);dd=np.sum((w*s)[:,None]*d,axis=0);norm=np.linalg.norm(qq)
    if norm<1e-8:return np.array([0.,0.,0.,1.]),np.zeros(3),np.zeros(3),norm
    qq/=norm;dd/=norm
    t=2*(qq[3]*dd[:3]-dd[3]*qq[:3]+np.cross(qq[:3],dd[:3]))
    x=Rotation.from_quat(qq).apply(scale@p)+t
    return qq,t,x,norm
def dist(q,r):
    q=np.array(q,dtype=float,copy=True);r=np.array(r,dtype=float,copy=True);q/=np.linalg.norm(q);r/=np.linalg.norm(r)
    return 4*np.arcsin(min(1.,min(np.linalg.norm(q-r),np.linalg.norm(q+r))*.5))*180/np.pi
def geo(q,qs,w):return np.sum(w*(2*np.arccos(np.clip(abs(qs@q),0,1)))**2)
def intrinsic(q,w,starts):
    # Multi-start geodesic descent on SO(3), diagnostic not certified global.
    Rs=Rotation.from_quat(q);best=float('inf');br=None
    for a in starts:
        r=Rotation.from_quat(a)
        val=geo(r.as_quat(),q,w)
        for _ in range(40):
            delta=np.sum((r.inv()*Rs).as_rotvec()*w[:,None],axis=0)
            if np.linalg.norm(delta)<1e-9:break
            step=1.
            for k in range(10):
                cand=r*Rotation.from_rotvec(delta*step);cv=geo(cand.as_quat(),q,w)
                if cv<=val+1e-14:r=cand;val=cv;break
                step*=.5
            else:break
        if val<best:best=val;br=r.as_quat()
    return br,best
stats={};cert=0;certfail=0;dualcheck=0;quat_native=0;fp32_gap=0
for row,dat in zip(D,N):
    r=np.array(dat['r']);t=np.array(dat['t']);p=np.array(row['p']);w=np.array(dat['w']);wf=w/w.sum()
    if abs(w.sum()-1)>1e-6:raise RuntimeError('unexpected weight sum')
    qs,scl=zip(*(extract(x) for x in r));q=np.array(qs);scl=np.array(scl);scale=np.einsum('i,ijk->jk',w,scl)
    d=np.array([dual(a,b) for a,b in zip(q,t)])
    qn=np.array(dat['native_quaternion']);qn/=np.linalg.norm(qn,axis=1,keepdims=True)
    quat_native=max(quat_native,max(dist(a,b) for a,b in zip(q,qn)))
    s0=source(q,w,np.arange(len(w)));sa=anchor(q,w);so,opt,gap=optimal(q,w)
    sources=[transform(q,d,scale,w,s,p) for s in [s0,sa,so]]
    # Exact sign optimizer objective independently check all tested source orders <= optimum.
    ps=list(itertools.permutations(range(len(w)))) if len(w)==4 else [tuple(range(len(w))),tuple(reversed(range(len(w))))]+[tuple(rng.permutation(len(w))) for _ in range(62)]
    base=sources[0];err=[0.,0.,0.];mind=abs(np.dot(q[0],q[1]));worstnorm=opt
    aligned=q*sa[:,None];dots=aligned@aligned.T
    eligible=np.min(dots[np.triu_indices(len(q),1)])>1e-5
    if eligible:cert+=1
    for perm in ps:
        s=source(q,w,perm);z=transform(q,d,scale,w,s,p)
        err[0]=max(err[0],dist(base[0],z[0]));err[1]=max(err[1],np.linalg.norm(base[1]-z[1]));err[2]=max(err[2],np.linalg.norm(base[2]-z[2]))
        if z[3]*z[3]>opt+1e-12:dualcheck+=1
        worstnorm=min(worstnorm,z[3]*z[3])
    if eligible and (err[0]>1e-6 or err[1]>1e-10 or err[2]>1e-10):certfail+=1
    # Source signs evaluated in float32 extraction/accumulation: point drift, not actual GPU.
    q32,s32=zip(*(extract(x.astype('f4')) for x in r));q32=np.array(q32);d32=np.array([dual(a,b.astype('f4')) for a,b in zip(q32,t)]).astype('f4')
    w32=w.astype('f4');ss32=source(q32,w32,np.arange(len(w)))
    z32=transform(q32,d32,np.einsum('i,ijk->jk',w32,np.array(s32)),w32,ss32,p.astype('f4'))
    fp32_gap=max(fp32_gap,np.linalg.norm(z32[2]-base[2]))
    km,kg=intrinsic(q,wf,[*q,*[z[0] for z in sources]])
    geos=np.array([geo(z[0],q,wf)-kg for z in sources])
    target=row['target']
    if target:
        qr=Rotation.from_matrix(target['r']).as_quat();tr=np.array(target['t']);x=Rotation.from_quat(qr).apply(p)+tr
        target_err=np.array([[dist(z[0],qr),np.linalg.norm(z[1]-tr),np.linalg.norm(z[2]-x)] for z in sources])
        lbs=np.sum((np.einsum('ijk,k->ij',r,p)+t)*w[:,None],axis=0)
        lbs_err=np.linalg.norm(lbs-x)
    else:target_err=np.full((3,3),np.nan);lbs_err=np.nan
    stats.setdefault(row['family'],[]).append((err,gap,opt-worstnorm,geos,target_err,lbs_err,eligible,dist(base[0],sources[2][0]),np.linalg.norm(base[1]-sources[2][1])))
print('native quaternion extraction max orientation discrepancy deg',quat_native,'exact sign objective violations',dualcheck,'coherent fast certificates',cert,'certificate failures',certfail,'float32 source point max drift m',fp32_gap)
for f,rows in stats.items():
    e=np.array([r[0] for r in rows]);g=np.array([r[1] for r in rows]);loss=np.array([r[2] for r in rows]);geo0=np.array([r[3] for r in rows]);te=np.array([r[4] for r in rows]);lbs=np.array([r[5] for r in rows])
    print('family',f,'permutation max angle deg/translation m/point m',e.max(0),'count >1deg/1cm trans/1cm point',np.sum(e>np.array([1,.01,.01]),axis=0),'cert',sum(r[6] for r in rows),'exact objective gain vs worst source max',loss.max(),'near-tie count <1e-5',np.sum(g<1e-5))
    print('  excess intrinsic objective mean source/anchor/maxnorm',geo0.mean(0),'maxnorm angular/trans difference vs authored source',max(r[7] for r in rows),max(r[8] for r in rows))
    if np.isfinite(lbs).all():
        print('  planted target RMS source/anchor/maxnorm [angle deg,trans m,point m]',np.sqrt(np.mean(te*te,axis=0)).tolist(),'LBS point RMS',np.sqrt(np.mean(lbs*lbs)))
# Temporal sign switching near symmetric three rotations. Fourth weight zero; optimizer must ignore it for tie margin.
w=np.ones(3)/3;p=np.array([.2,0,0]);t=np.array([[.02,0,0],[0,.04,0],[0,0,.05]])
prev=None;jumps=np.zeros((3,3));min_gap=1
for delta in np.linspace(-5,5,201):
    R=Rotation.from_euler('z',np.array([0,120+delta,240-delta]).reshape(-1,1),degrees=True).as_matrix()
    q=np.array([extract(x)[0] for x in R]);d=np.array([dual(a,b) for a,b in zip(q,t)])
    ss=[source(q,w,np.arange(3)),anchor(q,w),optimal(q,w)[0]];gap=optimal(q,w)[2];min_gap=min(min_gap,gap)
    z=[transform(q,d,np.eye(3),w,s,p) for s in ss]
    if prev is not None:
        for k in range(3):jumps[k]=np.maximum(jumps[k],[dist(z[k][0],prev[k][0]),np.linalg.norm(z[k][1]-prev[k][1]),np.linalg.norm(z[k][2]-prev[k][2])])
    prev=z
print('temporal max consecutive [angle deg,translation m,point m] source/anchor/maxnorm',jumps.tolist(),'min sign objective gap',min_gap)
assert dualcheck==0 and certfail==0
# Anchor crossing counterexample: fixed largest weight's dot passes through zero.
def temporal_probe(kind):
    w=np.array([.6,.4]);p=np.array([.2,0,0]);t=np.array([[.02,0,0],[0,.04,0]])
    prev=None;jumps=np.zeros((3,3));min_gap=1
    frame=[]
    for delta in np.linspace(-5,5,201):
        R=Rotation.from_euler('z',np.array([0,180+delta]).reshape(-1,1),degrees=True).as_matrix()
        q=np.array([extract(x)[0] for x in R]);d=np.array([dual(a,b) for a,b in zip(q,t)])
        s=[source(q,w,np.arange(2)),anchor(q,w),optimal(q,w)[0]]
        gap=optimal(q,w)[2];min_gap=min(min_gap,gap)
        z=[transform(q,d,np.eye(3),w,z,p) for z in s]
        if prev is not None:
            for k in range(3):jumps[k]=np.maximum(jumps[k],[dist(z[k][0],prev[k][0]),np.linalg.norm(z[k][1]-prev[k][1]),np.linalg.norm(z[k][2]-prev[k][2])])
        prev=z
    print('anchor crossing temporal max consecutive [angle deg,translation m,point m]',jumps.tolist(),'min gap',min_gap)
temporal_probe(0)
