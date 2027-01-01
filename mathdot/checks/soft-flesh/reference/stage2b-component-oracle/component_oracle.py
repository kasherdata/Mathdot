"""CPU double one-component reference; no engine/GPU calls or arbitrary meshes."""
from dataclasses import dataclass
from fractions import Fraction
import math
import numpy as np

BASE=(0,2,4,6)
UPPER=(1,3,5,7)
DOFS=tuple((i,a) for a in range(2) for i in BASE)+tuple((i,a) for i in UPPER for a in range(3))
INDEX={v:j for j,v in enumerate(DOFS)}
MAX_ACTIVE=8
MAX_ITER=32

@dataclass
class Recipe:
    h: float=.03125
    rho: float=1000.
    mount: float=35000.
    ks: float=35000.
    alpha: float=.5
    lo: tuple=(-.125,-.125,-.125)
    hi: tuple=(.125,.125,0.)
    travel: float=.05

@dataclass
class State:
    x: np.ndarray
    v: np.ndarray
    reaction: np.ndarray
    def copy(self):
        return State(self.x.copy(),self.v.copy(),self.reaction.copy())

@dataclass
class Step:
    dt: float
    lag: float
    drag: float
    force: np.ndarray
    pull: np.ndarray
    total_hold: np.ndarray # unquantized total after lean and muscle, before existing floor
    reach_index: np.ndarray # native near_skin >>1, before shader's min(...,31)
    planes: tuple=() # fixed, common, actual holder-frame halfspaces (n,offset)
    friction: float=0.

def zero():
    return State(np.zeros((8,3)),np.zeros((8,3)),np.zeros(4))

def rest(r):
    return np.array([[r.h*int(bool(i&4)),r.h*int(bool(i&2)),r.h*int(bool(i&1))] for i in range(8)])

def pack(x):
    return np.array([x[i,a] for i,a in DOFS])

def unpack(q):
    x=np.zeros((8,3))
    for j,(i,a) in enumerate(DOFS):
        x[i,a]=q[j]
    return x

def exact(v):
    return Fraction(float(v))

def physical_feasible(r,s,x):
    """Exact rational endpoint certificate for represented double inputs and outputs."""
    h=exact(r.h)
    for i,p in enumerate(x):
        if any(not np.isfinite(a) for a in p):
            return False
        q=[h*int(bool(i&(4>>a)))+exact(p[a]) for a in range(3)]
        if i in BASE and exact(p[2])!=0:
            return False
        # All upper nodes must remain above the actual finite holder footprint,
        # not artificially be pushed sideways by a fabricated vertical wall.
        if any(q[a]<exact(r.lo[a]) or q[a]>exact(r.hi[a]) for a in range(2)):
            return False
        if q[2]<0 or sum(exact(a)**2 for a in p)>exact(r.travel)**2:
            return False
        for n,b in s.planes:
            if sum(exact(n[a])*q[a] for a in range(3))<exact(b):
                return False
    return True

def valid(r,s,old):
    if r.alpha==0:
        return 'legacy'
    if not all(np.isfinite([r.h,r.rho,r.mount,r.ks,r.alpha,r.travel,s.dt,s.lag,s.drag,s.friction])):
        return 'material'
    if min(r.h,r.rho,r.mount,r.ks,r.travel,s.dt)<=0 or not 0<r.alpha<=1 or min(s.lag,s.drag)<0 or s.friction!=0:
        return 'material'
    if len(r.lo)!=3 or len(r.hi)!=3 or not all(np.isfinite([*r.lo,*r.hi])) or r.lo[2]>=0 or r.hi[2]!=0 or any(r.lo[a]>0 or r.hi[a]<r.h for a in range(2)):
        return 'holder'
    m=r.rho*r.h**3/8
    if not np.isfinite(m) or m<1e-9:
        return 'mass'
    for a in [old.x,old.v,s.force,s.pull]:
        if a.shape!=(8,3) or not np.all(np.isfinite(a)):
            return 'state'
    if not np.all(old.x[list(BASE),2]==0) or not np.all(old.v[list(BASE),2]==0):
        return 'normal'
    if s.total_hold.shape!=(8,) or not np.all(np.isfinite(s.total_hold)) or np.any(s.total_hold<0):
        return 'hold'
    if s.reach_index.shape!=(8,) or not np.all(np.isfinite(s.reach_index)) or np.any(s.reach_index<0) or not np.all(s.reach_index==np.floor(s.reach_index)):
        return 'reach'
    if len(s.planes)>3:
        return 'walls'
    for n,b in s.planes:
        if len(n)!=3 or not all(np.isfinite([*n,b])) or abs(np.linalg.norm(n)-1)>1e-12:
            return 'walls'
    if not physical_feasible(r,s,old.x):
        return 'initial'
    return 'ok'

def assembly(r,s,old):
    """Native source-shaped equations, restricted uniform structural full cell."""
    m=r.rho*r.h**3/8
    h_s=math.floor(r.mount*r.h**2/(4*m))
    h0=np.floor(np.minimum(s.total_hold,5e5))
    # Raw structural + nonnegative extras before native prepare quantization.
    if h_s<=0 or np.any(s.total_hold[list(BASE)]<r.mount*r.h**2/(4*m)) or np.any(h0[list(BASE)]<h_s) or np.any(s.total_hold[list(BASE)]>=5e5):
        raise ValueError('hold')
    packed=h0+np.minimum(s.reach_index,31)/32
    packed_h=np.floor(packed)
    reach=(packed-packed_h)*.128
    # Existing nonlinear sheath evaluated at old displacement.
    r2=np.sum(old.x*old.x,axis=1)
    taut=np.zeros(8)
    nz=reach>0
    taut[nz]=10000.*np.minimum((r2[nz]/reach[nz]**2)**2,20.)
    full=packed_h+taut
    if not np.all(np.isfinite(full)):
        raise ValueError('hold')
    # Four orthonormal Q1 modes. Product Gram eigenvalues A/{4,12,12,36}.
    modes=np.array([[.5*(-1 if (j&i).bit_count()%2 else 1) for j in range(4)] for i in range(4)])
    ev=1/(1/(m*h_s)+r.alpha/(r.ks*r.h*r.h/np.array([4.,12.,12.,36.])))
    K_s=(modes*ev)@modes.T
    Kbase=K_s+np.diag(m*(full[list(BASE)]-h_s))
    K=np.zeros((20,20))
    K[:4,:4]=Kbase
    K[4:8,4:8]=Kbase
    K[8:,8:]=np.diag(np.repeat(m*full[list(UPPER)],3))
    A=np.eye(20)*m*(1+s.dt*s.drag)+s.dt*(s.dt+s.lag)*K
    x,v=pack(old.x),pack(old.v)
    b=m*v+s.dt*pack(s.force+m*s.pull)-s.dt*K@x
    # Two coupled blocks, upper scalar path.
    vstar=np.empty(20)
    L=np.linalg.cholesky(A[:4,:4])
    for j in (0,4):
        vstar[j:j+4]=np.linalg.solve(L.T,np.linalg.solve(L,b[j:j+4]))
    vstar[8:]=b[8:]/np.diag(A)[8:]
    if not np.all(np.isfinite(vstar)) or np.min(np.linalg.eigvalsh(A))<=0:
        raise ValueError('matrix')
    qstar=x+s.dt*vstar
    return A,K,qstar,h0,taut,reach

def constraints(r,s):
    rr=rest(r)
    rows=[]; bounds=[]
    def add(i,n,b):
        row=np.zeros(20)
        for a in range(3):
            if (i,a) in INDEX:
                row[INDEX[i,a]]=n[a]
        # Zero row is a genuine impossible hard normal if rhs>0.
        rhs=float(b-np.dot(n,rr[i]))
        if np.all(row==0):
            if rhs>0:
                raise ValueError('contradiction')
            return
        rows.append(row);bounds.append(rhs)
    for i in BASE:
        for a in range(2):
            e=np.eye(3)[a]
            add(i,e,r.lo[a]);add(i,-e,-r.hi[a])
    for i in UPPER:
        add(i,np.array([0.,0.,1.]),0.)
    for n,b in s.planes:
        for i in range(8):
            add(i,np.array(n,dtype=float),b)
    return np.stack(rows),np.array(bounds)

def active_project(A,qstar,start,G,b):
    """Feasible-start deterministic bounded active-set; all constraints checked."""
    # Objective scaled by max diagonal; position scaling avoids small force tolerances.
    a=A/np.max(np.diag(A))
    z=start.copy()
    active=[]
    lam=np.empty(0)
    if np.min(G@z-b)<-1e-14:
        raise ValueError('initial')
    for it in range(MAX_ITER):
        if active:
            W=G[active]
            V=np.linalg.solve(a,W.T)
            S=W@V
            ev=np.linalg.eigvalsh(S)
            if ev[0]<=0 or ev[0]<ev[-1]*1e-11:
                raise ValueError('rank')
            lam=np.linalg.solve(S,b[active]-W@qstar)
            target=qstar+V@lam
        else:
            target=qstar.copy()
            lam=np.empty(0)
        p=target-z
        slack=G@z-b
        slope=G@p
        blocking=None; t=1.
        for j in range(len(b)):
            if j not in active and slope[j]<-1e-15 and slack[j]+slope[j]<-1e-14:
                u=max(0.,slack[j])/(-slope[j])
                if u<t:
                    t=max(0.,u);blocking=j
        if blocking is not None:
            z+=t*p
            if len(active)==MAX_ACTIVE:
                raise ValueError('active_cap')
            active.append(blocking)
            continue
        z=target
        if active and float(np.min(lam)) < -1e-12:
            active.pop(int(np.argmin(lam)))
            continue
        # Axis-aligned exactly represented static walls can snap the one solved
        # active coordinate. Recheck KKT and the actual rational constraints.
        for j in active:
            nz=np.flatnonzero(G[j])
            if len(nz)==1 and abs(G[j,nz[0]])==1:
                z[nz[0]]=b[j]/G[j,nz[0]]
        primal=G@z-b
        station=a@(z-qstar)-(G[active].T@lam if active else 0)
        res=float(np.max(np.abs(station)))
        comp=float(np.max(np.abs(lam*primal[active]))) if active else 0.
        if not np.all(np.isfinite(z)) or np.min(primal)<-1e-12 or res>1e-11 or comp>1e-13 or (active and np.min(lam)<-1e-12):
            raise ValueError('kkt')
        return z,dict(active=len(active),iterations=it+1,stationarity=res,complementarity=comp,primal=float(np.min(primal)),active_indices=tuple(active))
    raise ValueError('iteration_cap')

def advance(r,s,old,out):
    """Transactional fixture update; caller output unchanged for every refusal."""
    arrays=(out.x,out.v,out.reaction)
    if any(a.shape!=shape or a.dtype!=np.float64 or not a.flags.writeable for a,shape in zip(arrays,((8,3),(8,3),(4,)))) or any(np.shares_memory(arrays[i],arrays[j]) for i in range(3) for j in range(i+1,3)):
        return 'output',{}
    status=valid(r,s,old)
    if status!='ok':
        return status,{}
    try:
        A,K,qstar,h0,taut,reach=assembly(r,s,old)
        G,b=constraints(r,s)
        q,info=active_project(A,qstar,pack(old.x),G,b)
        xx=unpack(q)
        if not physical_feasible(r,s,xx):
            return 'endpoint',{}
        vfree=pack((xx-old.x)/s.dt)
        # A position endpoint on a static wall can still have penetrating
        # velocity from the preceding movement. Apply a second coupled
        # friction-zero unilateral velocity impulse at exact active rows.
        # This is intentionally distinct from x_new-x_old / dt at impacts.
        contacts=sorted(set(info['active_indices']) | {j for j in range(len(b)) if sum(exact(G[j,k])*exact(q[k]) for k in np.flatnonzero(G[j]))==exact(b[j])})
        if contacts:
            # First proof: all active actual planes must be axis-aligned.
            # Oblique inactive planes are admissible, but no active oblique
            # contact and hard-normal reaction bookkeeping claim yet.
            if any(sum(a!=0. for a in n)!=1 or max(abs(a) for a in n)!=1. for n,_ in s.planes):
                return 'active_oblique',{}
            Ga=G[contacts]
            v,vi=active_project(A,vfree,np.zeros(20),Ga,np.zeros(len(contacts)))
            if any(sum(exact(Ga[j,k])*exact(v[k]) for k in np.flatnonzero(Ga[j]))<0 for j in range(len(contacts))):
                return 'velocity_endpoint',{}
            info.update(velocity_active=vi['active'],velocity_stationarity=vi['stationarity'],velocity_iterations=vi['iterations'])
        else:
            v=vfree
            info.update(velocity_active=0,velocity_stationarity=0.,velocity_iterations=0)
        vv=unpack(v)
        # Travel-bound contact has no solver in this proof; outward velocity
        # at an exact radius is also refused rather than clipping silently.
        for i in range(8):
            if sum(exact(a)**2 for a in xx[i])==exact(r.travel)**2 and sum(exact(a)*exact(b) for a,b in zip(xx[i],vv[i]))>0:
                return 'travel_velocity',{}
        # Hard normal is eliminated; force-only retaining impulse is bilateral.
        # Axis-aligned active walls do not transmit z impulse into base normals.
        m=r.rho*r.h**3/8
        reaction=-s.dt*(s.force[list(BASE),2]+m*s.pull[list(BASE),2])
        if not (np.all(np.isfinite(vv)) and np.all(np.isfinite(reaction))):
            return 'state',{}
        out.x[:]=xx;out.v[:]=vv;out.reaction[:]=reaction
        info.update(min_spd=float(np.min(np.linalg.eigvalsh(A))))
        return 'ok',info
    except (ValueError,np.linalg.LinAlgError,OverflowError) as e:
        return str(e),{}
