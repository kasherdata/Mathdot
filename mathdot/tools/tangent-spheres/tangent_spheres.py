"""Offline double-precision external tangency solver for exactly four spheres.

Dependency: NumPy. No renderer, physics, or scene edits. Not certified exact.
All coordinates/radii are finite, radii nonnegative; candidate radius strictly positive.
"""
from dataclasses import dataclass
import math
import numpy as np

@dataclass(frozen=True)
class Sphere:
    center: tuple[float,float,float]
    radius: float

@dataclass(frozen=True)
class Result:
    status: str
    solutions: tuple[Sphere,...]=()
    note: str=""
    condition: float=math.inf

def _decimal_candidates(C,R,scale):
    """Adaptive standard-library high precision local solution; None means unresolved."""
    from decimal import Decimal as D, localcontext, InvalidOperation
    try:
        with localcontext() as ctx:
            ctx.prec=90
            S=D(float(scale))
            c=[[(D(float(v))-D(float(C[0,j])))/S for j,v in enumerate(row)] for row in C]
            r=[D(float(v))/S for v in R]
            a=[[2*v for v in ci]+[2*(ri-r[0]),sum(v*v for v in ci)-ri*ri+r[0]*r[0]] for ci,ri in zip(c[1:],r[1:])]
            pivots=[]
            # Pivot each successive column, free coordinate retained.
            for j in range(4):
                k=len(pivots)
                if k==3:break
                p=max(range(k,3),key=lambda i:abs(a[i][j]))
                if abs(a[p][j])<D('1e-75'):continue
                a[k],a[p]=a[p],a[k]
                m=a[k][j];a[k]=[v/m for v in a[k]]
                for i in range(3):
                    if i!=k:
                        m=a[i][j];a[i]=[x-m*y for x,y in zip(a[i],a[k])]
                pivots.append(j)
            if len(pivots)!=3:return None
            free=next(j for j in range(4) if j not in pivots)
            A=[D(0)]*4;B=[D(0)]*4;B[free]=D(1)
            for i,j in enumerate(pivots):A[j]=a[i][4];B[j]=-a[i][free]
            A[3]+=r[0]
            signs=[1,1,1,-1]
            aa=sum(s*v*v for s,v in zip(signs,B))
            bb=2*sum(s*u*v for s,u,v in zip(signs,A,B))
            cc=sum(s*v*v for s,v in zip(signs,A))
            if aa==0:
                if bb==0:return None if cc==0 else []
                roots=[-cc/bb]
            else:
                disc=bb*bb-4*aa*cc
                # Conservative near-zero rule; do not claim exact repeated classification.
                if abs(disc)<=D('1e-70')*max(D(1),abs(bb*bb),abs(4*aa*cc)):return None
                if disc<0:return []
                q=-(bb+(disc.sqrt() if bb>=0 else -disc.sqrt()))/2
                roots=[q/aa,cc/q] if q!=0 else [-bb/(2*aa)]
            out=[]
            for z in roots:
                x=[a+b*z for a,b in zip(A,B)];x[3]-=r[0]
                if x[3]>0:out.append(np.array([float(v) for v in x]))
            return out
    except (ArithmeticError,ValueError,OverflowError,InvalidOperation):return None

def solve(centers, radii, *, obstacle_centers=None, obstacle_radii=None,
          residual_tolerance=1e-9, condition_limit=1e6):
    """Return finite positive-radius external tangent spheres, or explicit status.

    status: ok, no_valid_root, rank_deficient, inconsistent, ill_conditioned,
    uncertain (possibly valid subset), invalid_input. No claim of unique largest ball.
    residual_tolerance is relative to input extent (and candidate size for remote
    solutions). Optional obstacle spheres only filter overlap within this tolerance.
    """
    try:
        C=np.asarray(centers,dtype=np.float64);R=np.asarray(radii,dtype=np.float64)
        if C.shape!=(4,3) or R.shape!=(4,) or not np.isfinite(C).all() or not np.isfinite(R).all() or np.any(R<0):
            return Result("invalid_input",note="need 4 finite centers and nonnegative radii")
        if not math.isfinite(residual_tolerance) or not 0<residual_tolerance<=1e-4 or not math.isfinite(condition_limit) or not 1<condition_limit<=1e14:
            return Result("invalid_input",note="invalid numerical policy")
        if (obstacle_centers is None)!=(obstacle_radii is None): return Result("invalid_input",note="provide both obstacle arrays")
        OC=np.empty((0,3)) if obstacle_centers is None else np.asarray(obstacle_centers,dtype=np.float64)
        OR=np.empty(0) if obstacle_radii is None else np.asarray(obstacle_radii,dtype=np.float64)
        if OC.ndim!=2 or OC.shape[1]!=3 or OR.shape!=(len(OC),) or not np.isfinite(OC).all() or not np.isfinite(OR).all() or np.any(OR<0):
            return Result("invalid_input",note="invalid obstacle arrays")
    except (ValueError,TypeError,OverflowError):return Result("invalid_input",note="non-numeric arrays")
    with np.errstate(over='ignore',invalid='ignore',under='ignore'):
        origin=C[0]; local=C-origin; scale=max(np.max(abs(local)),np.max(R))
    if not np.isfinite(scale):return Result("ill_conditioned",note="coordinate subtraction overflow")
    if scale==0:return Result("rank_deficient",note="all four identical point spheres")
    c=local/scale; r=R/scale
    # paired nested concentric or nested spheres prohibit external tangency.
    # Use strict margin; near equality left to algebra.
    for i in range(4):
        for j in range(i):
            if abs(r[i]-r[j])-np.linalg.norm(c[i]-c[j])>residual_tolerance:
                return Result("no_valid_root",note="nested input spheres cannot both be externally tangent")
    L=np.c_[2*c[1:],2*(r[1:]-r[0])]
    rhs=np.sum(c[1:]**2,axis=1)-r[1:]**2+r[0]**2
    try: U,s,V=np.linalg.svd(L,full_matrices=True)
    except np.linalg.LinAlgError:return Result("ill_conditioned",note="SVD failure")
    eps=np.finfo(float).eps
    threshold=16*eps*max(1.,s[0])
    rank=int(np.sum(s>threshold))
    if rank<3:
        err=np.linalg.norm(U[:,rank:].T@rhs)
        if err>residual_tolerance*max(1.,np.linalg.norm(rhs)):
            return Result("inconsistent",note="rank-deficient subtracted constraints contradict")
        return Result("rank_deficient",note="rank <3: underdetermined or unresolved degenerate quadratic; no fabricated roots")
    cond=float(s[0]/s[-1])
    if cond>condition_limit:return Result("ill_conditioned",note="rank numerically too uncertain",condition=cond)
    part=V[:3].T@((U.T@rhs)/s)
    direction=V[3].copy()
    # Solve first equation in shifted radius coordinate.
    part=part.copy();part[3]+=r[0]
    J=np.array([1.,1.,1.,-1.])
    aa=math.fsum(float(v) for v in direction*direction*J)
    bb=2*math.fsum(float(v) for v in part*direction*J)
    cc=math.fsum(float(v) for v in part*part*J)
    coeff=max(abs(aa),abs(bb),abs(cc))
    if coeff==0:return Result("rank_deficient",note="line lies on light cone; continuum",condition=cond)
    # normalize only quadratic coefficients (avoids overflow in discriminant)
    a,b,g=aa/coeff,bb/coeff,cc/coeff
    uncertain=False
    zs=[]
    dec=None
    disc0=math.fsum([b*b,-4*a*g])
    # Error can be absolute in cone coefficient even when both discriminant terms are small.
    use_decimal=abs(disc0) <= 1024*eps*cond*cond or abs(a)<=1024*eps*cond
    if use_decimal:
        dec=_decimal_candidates(C,R,scale)
        if dec is None:return Result("uncertain",note="near-degenerate high precision branch unresolved",condition=cond)
    elif a==0:
        if b==0:
            return Result("uncertain" if abs(g)<64*eps else "no_valid_root",note="constant first-sphere equation",condition=cond)
        zs=[-g/b]
    else:
        disc=math.fsum([b*b,-4*a*g])
        ds=abs(b*b)+abs(4*a*g)
        # Deliberately do not pretend a near-double negative discriminant proves no root.
        if disc<0 and abs(disc)>64*eps*max(ds,np.finfo(float).tiny):
            return Result("no_valid_root",note="negative discriminant",condition=cond)
        if disc<=0:
            zs=[-b/(2*a)]
            uncertain=disc<0
        else:
            q=-.5*(b+math.copysign(math.sqrt(disc),b))
            if q==0:zs=[-b/(2*a)]
            else:zs=[q/a,g/q]
    sols=[]
    local_candidates=dec if use_decimal else [part+z*direction-np.array([0.,0.,0.,r[0]]) for z in zs]
    for x in local_candidates:
        v=x[3]
        if not np.isfinite(x).all(): uncertain=True;continue
        if v<=0: continue
        # Require actual unsquared distance consistency (not squared residual).
        tol=residual_tolerance*max(1.,v)
        err=max(abs(math.hypot(*(x[:3]-ci))-v-ri) for ci,ri in zip(c,r))
        if err>tol:uncertain=True;continue
        with np.errstate(over='ignore',invalid='ignore'):
            world=origin+x[:3]*scale;radius=v*scale;back=(world-origin)/scale
        if not np.isfinite(world).all() or not np.isfinite(radius) or radius<=0:uncertain=True;continue
        # Verify delivered, representable world-space coordinates.
        err=max(abs(math.hypot(*(back-ci))-radius/scale-ri) for ci,ri in zip(c,r))
        if err>tol:uncertain=True;continue
        # Explicitly supplied obstacles only. Compare scaled difference in separate
        # scale to avoid overflow for far-away centers or huge radii.
        blocked=False
        for oc,orr in zip(OC,OR):
            normscale=max(float(np.max(abs(oc))),float(np.max(abs(world))),float(orr),float(radius),float(scale))
            with np.errstate(over="ignore",invalid="ignore"):
                dif=oc-world
            diff=dif/normscale if np.isfinite(dif).all() else oc/normscale-world/normscale
            clearance=math.hypot(*diff)-radius/normscale-orr/normscale
            allowed=residual_tolerance*max(scale/normscale,radius/normscale,orr/normscale)
            if clearance < -allowed:blocked=True;break
        if blocked:continue
        sol=Sphere(tuple(float(v) for v in world),float(radius))
        if sol not in sols:sols.append(sol)
    sols.sort(key=lambda a:(a.radius,a.center))
    return Result("uncertain" if uncertain else ("ok" if sols else "no_valid_root"),tuple(sols),
                  "some numerical candidates failed residual validation" if uncertain else "",cond)
