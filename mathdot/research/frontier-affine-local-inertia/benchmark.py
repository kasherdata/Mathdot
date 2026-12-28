"""Original local-coordinate mass property transform for synthetic disjoint tets.
No mesh validation, collisions, physics integration or engine code."""
import json
import numpy as np
from math import sqrt
W=np.array([[.5854101966249685 if i==j else .1381966011250105 for j in range(4)] for i in range(4)])
def inertia(S):
    # Avoid trace(S)-S_ii cancellation for long thin bodies.
    return np.array([[S[1,1]+S[2,2],-S[0,1],-S[0,2]],[-S[0,1],S[0,0]+S[2,2],-S[1,2]],[-S[0,2],-S[1,2],S[0,0]+S[1,1]]])
def tetra_moments(t):
    # Independent degree-two barycentric integral from transformed vertices.
    dif=t[:,1:]-t[:,:1]
    v=np.abs(np.linalg.det(dif))/6
    if (v<=0).any() or not np.all(np.isfinite(v)):return None
    m=v.sum()
    q=np.einsum('ij,tjk->tik',W,t)
    c=(v[:,None]*q.mean(axis=1)).sum(axis=0)/m
    d=q-c
    S=np.einsum('t,tik,til->kl',v/4,d,d)
    return m,c,S
def local_analytic(t):
    e=t[:,1:]-t[:,:1]; v=np.abs(np.linalg.det(e))/6
    c_t=t.mean(axis=1); m=v.sum(); c=(v[:,None]*c_t).sum(axis=0)/m
    # Dirichlet(1,1,1,1) barycentric covariance gives centered tetra second moment.
    d=t-c_t[:,None,:]
    S=np.einsum('t,tik,til->kl',v/20,d,d)+np.einsum('t,tk,tl->kl',v,c_t-c,c_t-c)
    return m,c,S
def rotation(r):
    q,_=np.linalg.qr(r.normal(size=(3,3))); return q
def make(r,fam,i):
    t=[]
    for j in range(3):
        R=rotation(r); sc=r.uniform(.2,.7,3)
        base=np.vstack((np.zeros(3),np.eye(3)))@np.diag(sc)@R.T+np.array([3*j,0.,0.])+r.uniform(-.1,.1,3)
        t.append(base)
    # storage of original mesh in local binary32: interpret resulting coordinates exactly
    t=np.array(t).astype(np.float32).astype(np.float64)
    if fam==0:scale=np.exp(r.uniform(np.log(.25),np.log(4),3))
    elif fam==1:scale=np.exp(r.uniform(-4,4,3))
    else:scale=np.array([1e-5,1.,1e5])
    A=rotation(r)@np.diag(scale)@rotation(r)
    if i%2:A[0,:]*=-1
    return t,A
def errors(q,ref):
    if q is None:return None
    m,c,S=q; mr,cr,Sr=ref
    I,Ir=inertia(S),inertia(Sr)
    er_m=abs(m-mr)/mr; er_c=np.linalg.norm(c-cr)/max(1.,np.linalg.norm(cr)); er_I=np.linalg.norm(I-Ir)/np.linalg.norm(Ir)
    return np.array([er_m,er_c,er_I])
def run(seed):
    r=np.random.default_rng(seed);rows=[]
    for fam in range(3):
        counts={}; max_condition=0.; reflections=0; max_local=0.; max_naive_small=0.; min_eig_ratio=1.
        for i in range(96):
            t,A=make(r,fam,i);m,c,S=local_analytic(t);check=tetra_moments(t)
            max_local=max(max_local,errors((m,c,S),check).max())
            J=abs(np.linalg.det(A));pred=(m*J,A@c,J*(A@S@A.T));ref=tetra_moments(t@A.T)
            condition=np.linalg.cond(A);max_condition=max(max_condition,condition);reflections+=np.linalg.det(A)<0
            Ip=inertia(pred[2]); naive=np.trace(pred[2])*np.eye(3)-pred[2]
            eig=np.linalg.eigvalsh(Ip); neig=np.linalg.eigvalsh(naive); min_eig_ratio=min(min_eig_ratio,eig[0]/max(eig[-1],1e-300));max_naive_small=max(max_naive_small,abs(neig[0]-eig[0])/max(abs(eig[0]),1e-300))
            for off in (0.,1e6,1e9,1e12):
                shift=np.array([off,-off,.5*off])
                world=t@A.T+shift
                candidate={'affine_local':pred,'direct_world64_recenter':tetra_moments(world-shift),'direct_world32_recenter':tetra_moments(world.astype(np.float32).astype(np.float64)-shift)}
                for k,v in candidate.items():
                    key=f'{off:.0e}/{k}';row=counts.setdefault(key,{'n':0,'ok':0,'invalid':0,'max':[0.,0.,0.]});row['n']+=1
                    er=errors(v,ref)
                    if er is None or not np.all(np.isfinite(er)):row['invalid']+=1;continue
                    row['ok']+=bool(np.all(er <= np.array([1e-4,1e-4,1e-4])))
                    row['max']=np.maximum(row['max'],er).tolist()
        rows.append({'family':fam,'cases':96,'maxCondition':max_condition,'reflections':int(reflections),'maxLocalCheck':max_local,'minInertiaEigRatio':min_eig_ratio,'maxTraceSubtractSmallEigDifference':max_naive_small,'stats':counts})
    return rows
x={'training':run(83121),'holdout':run(888137)}
print(json.dumps(x,indent=2))
if any(r['maxLocalCheck']>1e-10 or any(v['ok']!=v['n'] for k,v in r['stats'].items() if k.endswith('affine_local')) for split in x.values() for r in split if r['family']<2):raise SystemExit(1)
