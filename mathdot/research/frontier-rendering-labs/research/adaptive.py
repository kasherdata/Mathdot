"""Synthetic reciprocal passive transport: scalar return response only.
Adaptive Lanczos bracket + optional exact declared stationary pole.
Educational research, not a renderer or floating-point certified bound.
"""
import math,json,time
import numpy as np
from scipy import sparse
from scipy.linalg import eigh

rng=np.random.default_rng(82937)
Q=np.array([.25,.5,.8,.9,.95,.97,.99,.995,.999,.9999])

def graph(n,kind,closed):
    # Connected benign graph; one cyclic backbone with independent positive weights.
    # Geometry isn't simulated: this is only a reversible nonnegative operator.
    K=np.zeros((n,n),dtype=np.float64)
    for i in range(n):
        j=(i+1)%n; K[i,j]=K[j,i]=.03+rng.random()*.18
        if kind=="cluster":
            for j in range(i+1,min((i//16+1)*16,n)):
                K[i,j]=K[j,i]=.1+rng.random()
        elif kind=="pair":
            j=(i+n//2)%n
            K[i,j]=K[j,i]=5.0
        elif kind=="local":
            for j in ((i+2)%n,(i+3)%n):
                K[i,j]=K[j,i]=.04+rng.random()*.18
        elif kind=="dense":
            K[i,i+1:]=K[i+1:,i]=rng.uniform(.1,1,n-i-1)
    # Symmetric row substochastic. Deliberately closed if requested; open with leakage.
    K*= (.98 if closed else .93)/np.max(K.sum(1))
    if closed:K[np.diag_indices(n)]=1-K.sum(1)
    return K

def fraction(a,b,q):
    d=1-q*a[-1]
    for i in range(len(a)-2,-1,-1):
        d=1-q*a[i]-q*q*b[i]*b[i]/d
    return 1/d

def bounds(a,b,q):
    low=fraction(a,b,q)
    if len(a)==1:
        return low,1/(1-q)
    # Right Radau fix: last diagonal uses T_prev - I Schur complement.
    d=a[0]-1
    for i in range(1,len(a)-1):
        d=a[i]-1-b[i-1]*b[i-1]/d
    ar=a.copy();ar[-1]=1+b[-1]*b[-1]/d
    high=fraction(ar,b,q)
    return low,high

def sketch(K,e,q,closed,max_m=32,target=.01):
    op=sparse.csr_matrix(K)
    n=len(e)
    pole=e.sum()**2/n if closed else 0.
    r=e-e.mean() if closed else e.copy()
    weight=float(np.dot(r,r))
    if weight==0:return np.full(len(q),pole/(1-q)),np.full(len(q),pole/(1-q)),0
    v=r/math.sqrt(weight); prev=np.zeros(n); beta=0.; basis=[];aa=[];bb=[]
    a0=pole/(1-q)
    for m in range(1,max_m+1):
        basis.append(v.copy())
        w=op@v-beta*prev
        alpha=float(v@w);w-=alpha*v
        # twice modified Gram-Schmidt, bounded numerical prototype
        for _ in range(2):
            for u in basis:w-=float(u@w)*u
        aa.append(alpha)
        beta=float(np.linalg.norm(w))
        av=np.asarray(aa);bv=np.asarray(bb)
        if beta<=1e-13:
            x=a0+weight*fraction(av,bv,q)
            return x,x,m
        lo,hi=bounds(av,bv,q)
        lo=a0+weight*lo;hi=a0+weight*hi
        if np.all(np.isfinite(lo)) and np.all(np.isfinite(hi)) and np.all((hi-lo)/lo<=target):
            return lo,hi,m
        if m==max_m:return lo,hi,m
        bb.append(beta);prev,v=v,w/beta
    raise RuntimeError

def exact(K,e,q):
    vals,vec=eigh(K,check_finite=False)
    weights=(vec.T@e)**2
    return np.sum(weights[:,None]/(1-vals[:,None]*q),axis=0)

def baseline(K,e,q,closed,m):
    # Same stationary pole and same m-1 powered operator applications.
    op=sparse.csr_matrix(K);n=len(e)
    pole=e.sum()**2/n if closed else 0.
    r=e-e.mean() if closed else e.copy()
    norms=np.dot(r,r)
    w=r.copy();resp=np.full(len(q),norms)
    for j in range(1,m):
        w=op@w;resp+=q**j*np.dot(r,w)
    z=q/(1+np.sqrt(1-q*q))
    cheb=np.full(len(q),norms)
    prev=r.copy()
    cur=op@r
    if m>=2:
        cheb+=2*z*np.dot(r,cur)
    for j in range(2,m):
        prev,cur=cur,2*(op@cur)-prev
        cheb+=2*z**j*np.dot(r,cur)
    return pole/(1-q)+resp,pole/(1-q)+cheb/np.sqrt(1-q*q)

results=[];worst_violation=0.
for n in [48,192,512]:
    for kind in ["dense","local","cluster","pair"]:
        for closed in [False,True]:
            for case in range(6):
                K=graph(n,kind,closed);e=np.zeros(n);e[case%n]=1
                t=time.perf_counter();lo,hi,m=sketch(K,e,Q,closed);ts=(time.perf_counter()-t)*1e3
                t=time.perf_counter();truth=exact(K,e,Q);te=(time.perf_counter()-t)*1e3
                # Independent direct solve spot checks.
                if case==0:
                    direct=np.linalg.solve(np.eye(n)-Q[-1]*K,e)@e
                    assert abs(direct-truth[-1])/truth[-1]<1e-9
                t=time.perf_counter();b,c=baseline(K,e,Q,closed,m);tb=(time.perf_counter()-t)*1e3
                violation=max(float(np.max(np.maximum(lo-truth,truth-hi)/truth)),0.)
                worst_violation=max(worst_violation,violation)
                width=(hi-lo)/lo
                accepted=width<=.01
                err=np.abs((lo+hi)/2-truth)/truth
                results.append(dict(n=n,kind=kind,closed=closed,case=case,m=m,accepted=accepted.tolist(),width=width.tolist(),error=err.tolist(),neumann=(np.abs(b-truth)/truth).tolist(),chebyshev=(np.abs(c-truth)/truth).tolist(),sketch_ms=ts,eigen_ms=te,neumann_ms=tb,violation=violation))
assert worst_violation<1e-8,worst_violation
print(json.dumps({"q":Q.tolist(),"worst_relative_interval_violation":worst_violation,"cases":results},allow_nan=False))
