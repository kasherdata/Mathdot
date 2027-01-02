"""Original CPU-only global sparse Q1 comparison. Axis-aligned box only.
No mesh generation, physical native acceptance, or GPU/performance claim.
Returns no candidate on invalid inputs, capped active sets, or failed KKT.
"""
from dataclasses import dataclass
import numpy as np
from scipy import sparse as sp
from scipy.sparse.linalg import splu

EPS=np.finfo(np.float32).eps
FAR=1e10
GRAM=np.array([[4,2,2,1],[2,4,1,2],[2,1,4,2],[1,2,2,4.]],float)
class Refused(ValueError):pass

def need(ok,msg):
    if not ok:raise Refused(msg)
def mx(x):return float(np.max(np.abs(x),initial=0))
def fin(*x):return all(np.all(np.isfinite(v)) for v in x)

def assemble(faces,stiffness,h,n,owners):
    """Explicit Q1 face incidence and owner consistency; no coincident-node merge."""
    faces=np.asarray(faces);ks=np.asarray(stiffness,float);owners=np.asarray(owners)
    need(n>0 and owners.shape==(n,) and faces.ndim==2 and faces.shape[1]==4 and ks.shape==(len(faces),), 'shape')
    need(np.issubdtype(faces.dtype,np.integer) and np.issubdtype(owners.dtype,np.integer),'integer identity')
    need(fin(ks,h) and h>0 and np.all(ks>0) and np.all(faces>=0) and np.all(faces<n),'material/indices')
    rows=[];cols=[];vals=[];local_lower=np.zeros(n);seen=set()
    for f,k in zip(faces,ks):
        key=tuple(sorted(map(int,f)))
        need(len(set(key))==4 and key not in seen and np.all(owners[f]==owners[f[0]]),'duplicate face/node or cross-owner incidence')
        seen.add(key)
        weight=k*h*h/36.
        for i,ni in enumerate(f):
            local_lower[ni]+=weight
            for j,nj in enumerate(f):
                rows.append(ni);cols.append(nj);vals.append(weight*GRAM[i,j])
    need(np.all(local_lower>0),'unsupported orphan base node')
    S=sp.coo_matrix((vals,(rows,cols)),shape=(n,n)).tocsc()
    need(np.all(np.isfinite(S.data)) and (S-S.T).nnz==0,'surface assembly')
    return S,local_lower

@dataclass
class Result:
    q:np.ndarray
    active:np.ndarray
    gradient:np.ndarray
    iterations:int
    kkt_tolerance:float
    kkt_residual_bound:float

class Coupling:
    """Use sparse augmented SPD algebra; factor through CPU SuperLU only.
    T=S+alpha*D, K=D-alpha*D*T^-1*D+P.
    H's Schur is A=Mbar+c*K. No artificial diagonal regularization."""
    def __init__(self,S,local_lower,mass,D,P,alpha,dt,lag,drag):
        self.S=S;self.n=S.shape[0]
        m,d,p,lb=map(lambda a:np.asarray(a,float),(mass,D,P,local_lower))
        n=self.n
        need(all(a.shape==(n,) for a in (m,d,p,lb)) and fin(m,d,p,lb,alpha,dt,lag,drag),'inputs')
        need(np.all(m>0) and np.all(d>0) and np.all(p>=0) and np.all(lb>0) and alpha>=0 and dt>0 and lag>=0 and drag>=0,'material')
        self.d=d;self.p=p;self.c=dt*(dt+lag);self.a=alpha
        self.mbar=m*(1+dt*drag)
        self.tol_lower=float(max(self.mbar+self.c*p)) # <= ||A||_infinity
        B=self.mbar+self.c*(d+p)
        need(fin(B,self.c,self.tol_lower),'nonfinite')
        self.B=B
        # Preserve the original strict 1e-6 relative pivot admissibility in
        # exact algebra through stronger sufficient eigenvalue certificates.
        # Any Schur/pivot of SPD >= mu I is >= mu. Bound each original S, C,
        # A from the local face spectral lower bound and diagonal values.
        # This is conservative: uncertain matrices are refused.
        smin=float(np.min(lb)); smaxd=float(np.max(S.diagonal()))
        cmin=1./float(np.max(d))
        cmaxd=1./float(np.min(d))+alpha/smin
        amin=float(np.min(self.mbar+self.c*p))
        need(smin>1e-6*smaxd and cmin>1e-6*cmaxd and amin>1e-6*float(np.max(B)),'original SPD pivot certificate')
        if alpha==0:
            self.T=None;self.tfac=None;self.H=sp.diags(B,format='csc')
            self.tmin=0;self.cross=np.zeros(n)
        else:
            self.T=(S+sp.diags(alpha*d,format='csc')).tocsc()
            # GRAM eigenvalues [1,3,3,9]. Sum face contributions, valid
            # for arbitrary conforming shared node incidence and owners.
            self.tmin=float(np.min(lb+alpha*d))
            self.cross=-np.sqrt(self.c*alpha)*d
            need(self.tmin>1e-6*float(np.max(self.T.diagonal())) and fin(self.cross,self.T.data),'T pivot certificate')
            self.augmented_lower=min(amin,self.tmin)/(1+mx(self.cross)/self.tmin)**2
            need(self.augmented_lower>0 and fin(self.augmented_lower),'augmented SPD certificate')
            X=sp.diags(self.cross,format='csc')
            self.H=sp.bmat([[sp.diags(B,format='csc'),X],[X,self.T]],format='csc')
            self.tfac=self._factor(self.T)
        self.hfac=self._factor(self.H)
    @staticmethod
    def _factor(A):
        need(A.shape[0]>0 and np.all(np.isfinite(A.data)),'factor input')
        try:return splu(A)
        except (ValueError,RuntimeError) as e:raise Refused('factor failed') from e
    @staticmethod
    def _solve(A,fac,b):
        v=fac.solve(b)
        r=A@v-b
        scale=mx(np.asarray(abs(A).sum(axis=1)).ravel())*mx(v)+mx(b)
        # internal binary64 factor residual stricter than original float32
        need(fin(v,r,scale) and mx(r)<=64*np.finfo(float).eps*scale,'linear backward residual')
        return v
    def apply_k(self,x):
        x=np.asarray(x,float)
        need(x.shape==(self.n,) and fin(x),'K input')
        if self.a==0:return (self.d+self.p)*x
        z=self._solve(self.T,self.tfac,self.d*x)
        return (self.d+self.p)*x-self.a*self.d*z
    def apply_a(self,x):
        return self.mbar*x+self.c*self.apply_k(x)
    def solve_a(self,b):
        b=np.asarray(b,float)
        need(b.shape==(self.n,) and fin(b),'A input')
        rhs=b if self.a==0 else np.r_[b,np.zeros(self.n)]
        v=self._solve(self.H,self.hfac,rhs)[:self.n]
        # lower bound on true A norm ensures unchanged or stricter
        r=self.apply_a(v)-b
        scale=self.tol_lower*mx(v)+mx(b)
        need(fin(r,scale) and mx(r)<=64*EPS*scale,'Schur solve residual')
        return v
    def gradient(self,q,target):
        delta=q-target
        if self.a==0:return self.B*delta,0.
        rhs=-self.cross*delta
        y=self._solve(self.T,self.tfac,rhs)
        residual=self.T@y-rhs
        # Exact-real residual-based auxiliary error bound, evaluated in
        # binary64 (not outward rounded; not an interval-certified proof).
        bound=mx(self.cross)*float(np.linalg.norm(residual))/self.tmin
        return self.B*delta+self.cross*y,bound
    def project(self,target,lo,hi,cap=8,iteration_limit=None):
        n=self.n
        t,l,u=map(lambda a:np.asarray(a,float),(target,lo,hi))
        need(all(a.shape==(n,) for a in (t,l,u)) and fin(t,l,u) and np.all(l<=u) and mx(t)<FAR*.5,'box')
        need(isinstance(cap,int) and cap>=0,'active cap')
        if iteration_limit is None:iteration_limit=8*n+32
        need(isinstance(iteration_limit,int) and iteration_limit>0,'iteration cap')
        if np.all(t>=l) and np.all(t<=u):return Result(t.copy(),np.zeros(n,np.int8),np.zeros(n),0,0.,0.)
        q=np.clip(t,l,u);status=np.zeros(n,np.int8)
        status[t<l]=-1;status[t>u]=1;status[l==u]=2 # fixed equality
        seen=set()
        for k in range(iteration_limit):
            key=bytes(status)
            need(key not in seen,'active-set cycle')
            seen.add(key)
            free=np.flatnonzero(status==0);fixed=np.flatnonzero(status!=0)
            # Solve exact reduced unconstrained system on free physical and
            # all auxiliary indices; fixed variables represented as delta.
            if len(free)>0:
                idx=free if self.a==0 else np.r_[free,np.arange(n,2*n)]
                reduced=self.H[idx,:][:,idx].tocsc()
                rhs=-(self.H[idx,:][:,fixed]@(q[fixed]-t[fixed]))
                candidate=q.copy()
                candidate[free]=t[free]+self._solve(reduced,self._factor(reduced),rhs)[:len(free)]
                blockers=[]
                for i in free:
                    if candidate[i]<l[i]:
                        blockers.append(((l[i]-q[i])/(candidate[i]-q[i]),int(i),-1))
                    elif candidate[i]>u[i]:
                        blockers.append(((u[i]-q[i])/(candidate[i]-q[i]),int(i),1))
                if blockers:
                    frac,i,side=min(blockers)
                    need(np.isfinite(frac) and 0<=frac<=1,'invalid blocker')
                    q[free]=(1-frac)*q[free]+frac*candidate[free]
                    # Exact bound coordinate; other roundoff excursions
                    # are refused rather than silently clipping.
                    q[i]=l[i] if side==-1 else u[i]
                    status[i]=side
                    need(np.all(q>=l) and np.all(q<=u),'nonblocking numerical infeasibility')
                    continue
                q=candidate
            g,err=self.gradient(q,t)
            # Same 64*EPS multiplier, conservative lower bound on true
            # ||A||inf; charge the residual error against it.
            tol=64*EPS*self.tol_lower*(mx(q)+mx(t))
            need(fin(q,g,err,tol) and np.all(q>=l) and np.all(q<=u),'infeasible/nonfinite')
            wrong=np.where(status==-1,np.maximum(-g,0),np.where(status==1,np.maximum(g,0),0))
            release_tol=64*np.finfo(float).eps*self.tol_lower*(mx(q)+mx(t))
            if mx(wrong)>max(0.,release_tol-err):
                # Deterministic most violated release; no perturbations or
                # relaxation. Exact ties use lowest global index.
                status[int(np.argmax(wrong))]=0
                continue
            residual=max(mx(g[status==0]),mx(wrong))+err
            need(residual<=tol,'global KKT')
            objective=float((q-t)@g)
            need(fin(objective) and objective>=0.,'objective negative/nonfinite')
            # A coupled active coordinate can equal target yet carry a
            # nonzero multiplier. Count every active working-set status.
            active_count=int(np.count_nonzero(status!=0))
            need(active_count<=cap,'active cap exceeded')
            return Result(q,status,g,k+1,tol,residual)
        raise Refused('iteration cap exceeded')
