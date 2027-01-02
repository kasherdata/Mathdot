"""DRAFT test-only N4 free-holder moving support (contact-free), ordinary BE.
Predeclared plan blob 4963197a00b41532e1a47b46a8f7b0e831149583.
Actual material/Ka source unchanged. Not production, native, side-press/hanging,
swept contact, real tissue calibration, or visual acceptance. No automatic retry.
CLI: python free_holder.py side.py reference.py fixture-4.json NEW_OUTPUT_DIR
      --mode zero-control | --mode pilot | --mode full
Pilot = one complete 60 Hz trajectory, full = all four fixed rates, both
require explicit operator approval. Zero-control = one exact static step per rate.
Independent exact boundary audit is mandatory before geometric acceptance.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import time
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve

SIDE_SHA = "98d1c016074088e0b453a4c1388fbba346ed11ce0f2d04f08069a49f82cc09d7"
REF_SHA = "ed59bace8d546bf7d01460773da7b39c8a7ddf591ccd931cce320dc27c408580"
MESH_SHA = "df1929a5fda06764ca6d08925e980d49ce97b2242d17bb4fb4786031f022a1bf"
PLAN_BLOB = "4963197a00b41532e1a47b46a8f7b0e831149583"
R = 0.065
CENTER = 1.08 * R
AMP = R / 10.0
END = 13
RELEASE = 1
ANCHOR = 0.2
TAU = 0.012
RATES = (20, 30, 60, 120)
ABS_WORK = 1e-10
ABS_FORCE = 1e-8
REL = 1e-8
AFFINE = 1e-10


class Refusal(RuntimeError):
    def __init__(self, reason, candidate=None):
        super().__init__(reason)
        self.candidate = None if candidate is None else np.array(candidate, copy=True)


def need(cond, reason, q=None):
    if not bool(cond):
        raise Refusal(reason, q)


def file_sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pin(path, digest):
    need(file_sha(path) == digest, "input SHA mismatch: " + str(path))


def mx(a):
    return float(np.max(np.abs(a), initial=0.0))


def dot(a, b):
    a, b = np.ravel(a), np.ravel(b)
    need(a.shape == b.shape, "dot shape")
    return math.fsum(float(x) * float(y) for x, y in zip(a, b))


def total(a):
    return math.fsum(float(x) for x in np.ravel(a))


def close(a, b, atol, label):
    err = abs(float(a)-float(b))
    need(np.isfinite(a) and np.isfinite(b) and err <= atol + REL*abs(float(b)),
         f"{label}: actual {a:.17g}, expected {b:.17g}, abs err {err:.17g}")
    return float(err)


def dev(C):
    return C - np.trace(C, axis1=1, axis2=2)[:, None, None] * np.eye(3) / 3


def matrix_work(p, A, B):
    return total(p.vol * np.sum(A*B, axis=(1,2)))


def same_bytes(a, b):
    return a.shape == b.shape and a.dtype == b.dtype and a.tobytes() == b.tobytes()


def drive(i, hz, zero=False):
    # Exact endpoint and peak in represented binary64. No accumulated time.
    if zero or i <= 0 or i >= hz:
        x = 0.0
    elif 2*i == hz:
        x = AMP
    else:
        x = AMP/2.0 * (1.0 - math.cos(2.0*math.pi*i/hz))
    return np.array([x, 0.0, 0.0], dtype=np.float64)


def fraction(x):
    return Fraction.from_float(float(x))


def strict_interval(a, b):
    # Inward rounding to the nearest *strictly* admissible represented bounds.
    # Equivalent to exact open real comparison for finite binary64 coordinates.
    need(a < b, "empty real interval")
    lo, hi = float(a), float(b)
    if fraction(lo) <= a:
        lo = float(np.nextafter(lo, np.inf))
    if fraction(hi) >= b:
        hi = float(np.nextafter(hi, -np.inf))
    need(np.isfinite(lo) and np.isfinite(hi) and lo <= hi and
         fraction(lo) > a and fraction(hi) < b, "empty represented interval")
    return lo, hi


def closed_interval(a, b):
    lo, hi = float(a), float(b)
    if fraction(lo) < a:
        lo = float(np.nextafter(lo, np.inf))
    if fraction(hi) > b:
        hi = float(np.nextafter(hi, -np.inf))
    need(lo <= hi and fraction(lo) >= a and fraction(hi) <= b,
         "empty represented closed interval")
    return lo, hi


class Holder:
    def __init__(self, side, fixture, reference):
        # Use SidePair only as the exact fixture+material+interface constructor:
        # __init__ and interface_controls. No _step/checks/simulate/plate bounds.
        self.s = side.SidePair(reference, fixture, ANCHOR, .02, TAU)
        self.p = p = self.s.P
        need(len(p.X)==405 and len(p.t)==1536 and len(p.cap)==81 and
             p.owner==104 and p.ndof==1215 and len(self.s.boundary)==512,
             "certified N4 fixture identity")
        need(np.all(np.isfinite(p.X)) and np.all(p.vol>0) and
             np.all(p.md>0) and np.all(p.mass>0), "rest assembly")
        need(np.array_equal(p.free,np.setdiff1d(np.arange(p.ndof),self.s.capz)),
             "free cap tangential / fixed normal contract")
        need(float(p.mu)==700.0 and self.s.lag==TAU and self.s.bulk==35000.0
             and self.s.rho==1000.0 and self.s.anchor==ANCHOR and
             self.s.interface_tau==TAU and self.s.slip==1.10*R,
             "frozen material and interface")
        self.Ka=self.s.Ka
        self.eta=p.mu*self.s.lag
        self.tol=1e-6*p.mu*R**2
        self.ctol=1e-8*p.mu*R**3
        need(self.s.tol==self.tol and self.s.ctol==self.ctol,
             "unchanged solver tolerances")
        close(total(p.vol), .000564953982993309, 1e-14, "rest volume")
        ones=np.zeros_like(p.X)
        ones[:,0]=1.0
        close(dot(ones,self.Ka@ones.ravel()),28.383732859031234,
              ABS_FORCE,"uniform cap stiffness")
        # Reference triangle Gram whitening for a diagnostic of maximum
        # principal stretch. Edge p95 and strict max are retained separately.
        tr=p.X[self.s.boundary]
        edge=np.stack((tr[:,1]-tr[:,0],tr[:,2]-tr[:,0]),axis=-1)
        vals,V=np.linalg.eigh(edge.transpose(0,2,1)@edge)
        need(np.all(vals>0),"nondegenerate rest boundary")
        self.white=(V*(1./np.sqrt(vals))[:,None,:])@V.transpose(0,2,1)

    def bounds(self,a):
        s,p=self.s,self.p
        af=[fraction(x) for x in a]
        sup=fraction(s.slip)
        half=fraction(.5*R)
        lim=fraction(.25)
        cx=fraction(CENTER)
        # q_x+center-a_x in (-.25,.25), q_y in(-.25,.25)
        xlo,xhi=strict_interval(-lim-cx+af[0],lim-cx+af[0])
        ylo,yhi=strict_interval(-lim,lim)
        original=[]
        supplementary=[]
        for j in s.capxy:
            axis=int(j)%3
            x=fraction(p.X.ravel()[j])+af[axis]
            original.append(strict_interval(x-sup,x+sup))
            supplementary.append(closed_interval(x-half,x+half))
        lo,hi=np.asarray(original).T
        hlo,hhi=np.asarray(supplementary).T
        return (xlo,xhi,ylo,yhi,lo,hi,hlo,hhi)

    def feasible(self,q,bb):
        p,s=self.p,self.s
        if q.shape != p.X.shape or not np.all(np.isfinite(q)):
            return "nonfinite/shape trial"
        if not same_bytes(q[p.cap,2],p.X[p.cap,2]):
            return "fixed cap normal changed"
        # No actual contact is permitted in this deliberately interior test.
        # Never classify a reached floor/slide bound as a no-contact result.
        if not np.all(q[s.noncap,2]>0.0) or not np.all(q[:,2]>=0.0):
            return "floor contact required"
        xlo,xhi,ylo,yhi,lo,hi,_,_=bb
        if not (np.all(q[:,0]>=xlo) and np.all(q[:,0]<=xhi)
                and np.all(q[:,1]>=ylo) and np.all(q[:,1]<=yhi)):
            return "outside finite holder"
        u=q.ravel()[s.capxy]
        if not (np.all(u>=lo) and np.all(u<=hi)):
            return "slide-bound contact required"
        return None

    def geometry(self,q,a,bb):
        p,s=self.p,self.s
        bad=self.feasible(q,bb);need(bad is None,bad or "",q)
        F,J=p.kinematics(q)
        need(np.all(np.isfinite(F)) and np.all(np.isfinite(J)) and
             np.min(J)>.05,"positive tetra Jacobian floor .05",q)
        vr=total(p.vol*J)/total(p.vol)
        need(abs(vr-1.0)<=.03,"per-pad volume >3%",q)
        ds=q-p.X-a
        u=q.ravel()[s.capxy]
        hlo,hhi=bb[-2:]
        need(np.all(u>=hlo) and np.all(u<=hhi),
             "supplementary small-motion .5R slide outside; not side feasibility",q)

        def measures(edges,rest):
            Z=np.linalg.norm(q[edges[:,1]]-q[edges[:,0]],axis=1)/rest
            need(np.all(np.isfinite(Z)) and np.all(Z>0),"invalid edge length",q)
            n=max(1,int(math.ceil(.05*len(Z))))
            tail=np.sort(Z)[-n:]
            return dict(p95=float(np.quantile(Z,.95)),worst5_mean=float(tail.mean()),
                        max=float(Z.max()),num_ge_1p4=int(np.count_nonzero(Z>=1.4)))

        whole=measures(s.edges,s.rest_edge)
        skin=measures(s.skin_edges,s.rest_skin_edge)
        dome=measures(s.dome_edges,s.rest_dome_edge)
        # Retain both whole-surface and visible edge gates, not just p95.
        for m in (skin,dome):
            need(m["p95"]<1.4 and m["worst5_mean"]<1.4 and m["max"]<1.4,
                 "strict skin/dome edge stretch",q)
        tr=q[s.boundary]
        e=np.stack((tr[:,1]-tr[:,0],tr[:,2]-tr[:,0]),axis=-1)
        gram=e.transpose(0,2,1)@e
        eig=np.linalg.eigvalsh(self.white@gram@self.white)
        need(np.all(np.isfinite(eig)) and np.all(eig>0),
             "positive boundary triangle Gram",q)
        stretched=np.sqrt(eig[:,1])
        return dict(volume_ratio=vr,min_J=float(J.min()),max_J=float(J.max()),
                    all_edge=whole,skin_edge=skin,dome_edge=dome,
                    boundary_principal_max=float(stretched.max()),
                    boundary_principal_p95=float(np.quantile(stretched,.95)),
                    max_tet_principal=float(np.linalg.svd(F,compute_uv=False)[:,0].max()),
                    cap_slide_max_component_m=mx(ds[s.base,:2]),
                    cap_slide_max_norm_m=float(np.linalg.norm(ds[s.base,:2],axis=1).max()),
                    holder_margin_x_m=.25-mx(q[:,0]+CENTER-a[0]),
                    holder_margin_y_m=.25-mx(q[:,1]),
                    noncap_min_z_m=float(q[s.noncap,2].min()),
                    hanging_extent_m=float(q[:,2].max()),
                    contact_width_m=None,contact_area_m2=None,
                    exact_global_geometry="pending independent dyadic triangle audit")

    def energy_terms(self,q0,v0,q1,v1,a0,a1,h):
        # Recompute with actual source independently of step()'s assembled
        # objective, and separately obtain per-element viscosity work.
        p,s=self.p,self.s
        F0,_=p.kinematics(q0);F1,_=p.kinematics(q1)
        B0=dev(F0.transpose(0,2,1)@F0)
        B1=dev(F1.transpose(0,2,1)@F1)
        prev=p.elastic(q0,"nh",False)
        base=p.elastic(q1,"nh",False)
        with_visc=p.elastic(q1,"nh",False,B0,self.eta/h)
        need(prev is not None and base is not None and with_visc is not None,
             "energy diagnostic material refusal",q1)
        E0,E1=float(prev[0]),float(base[0])
        gNH=np.array(base[1],copy=True);gMat=with_visc[1]-gNH
        dx=q1-q0;da=np.broadcast_to(a1-a0,q1.shape)
        d0=(q0-p.X-a0).ravel();d1=(q1-p.X-a1).ravel()
        delta=d1-d0
        need(mx(delta-(dx-da).ravel())<=AFFINE,
             "represented relative displacement identity",q1)
        gCap=self.Ka@d1
        gIf=TAU/h*(self.Ka@delta)
        gI=(p.md/h**2)*(q1.ravel()-(q0+h*v0).ravel())
        gsum=gI+gNH+gMat+gCap+gIf
        residual=mx(gsum[p.free])
        need(residual<self.tol,"independent stationarity",q1)
        # Fixed cap normal work zero. All other bounds STRICT, so no
        # constraint reaction work is silently dropped.
        need(np.all(dx[p.cap,2]==0),"nonzero cap normal motion",q1)
        Wres=dot(gsum,dx)
        Wbound=residual*total(np.abs(dx.ravel()[p.free]))
        # Diagnostic check only; no change to stationarity tolerance.
        need(abs(Wres)<=Wbound+ABS_WORK+REL*Wbound,"residual work norm",q1)
        wcap=dot(gCap,delta)
        wif=dot(gIf,delta)
        ecap0=.5*dot(d0,self.Ka@d0)
        ecap1=.5*dot(d1,gCap)
        ducap=ecap1-ecap0
        rcap=.5*dot(delta,self.Ka@delta)
        wh=-dot(gCap+gIf,da)
        if np.array_equal(a0,a1):
            need(wh==0.0,"stationary holder actuator work",q1)
        K0=.5*dot(p.md,v0.ravel()**2)
        K1=.5*dot(p.md,v1.ravel()**2)
        dK=K1-K0
        ri=.5*dot(p.md,(v1-v0).ravel()**2)
        wi=dot(gI,dx)
        dUNH=E1-E0
        wNH=dot(gNH,dx)
        rNH=wNH-dUNH

        dF=np.einsum("tai,taA->tiA",dx[p.t],p.G,optimize=True)
        dB=B1-B0
        need(mx(F1-F0-dF)<=AFFINE,"represented material gradient increment",q1)
        Dmat=self.eta/(2*h)*matrix_work(p,dB,dB)
        Rmat=self.eta/(2*h)*matrix_work(p,dB,dev(dF.transpose(0,2,1)@dF))
        wmat=dot(gMat,dx)
        matdirect=self.eta/h*matrix_work(p,F1@dB,dF)
        penalty=self.eta/(4*h)*matrix_work(p,dB,dB)
        checks=dict(
            cap_work=close(wcap,ducap+rcap,ABS_WORK,"cap work"),
            interface_work=close(wif,TAU/h*dot(delta,self.Ka@delta),
                                 ABS_WORK,"interface work"),
            inertia=close(wi,dK+ri,ABS_WORK,"inertia work"),
            material_nodal=close(wmat,matdirect,ABS_WORK,"material nodal/element work"),
            material_split=close(matdirect,Dmat+Rmat,ABS_WORK,"material work split"),
            material_penalty=close(float(with_visc[0])-E1,penalty,ABS_WORK,
                                   "viscosity incremental potential"),
        )
        need(wif>=0 and Dmat>=0 and rcap>=0 and ri>=0,
             "negative nominal dissipation / quadratic endpoint term",q1)
        dE=dUNH+ducap+dK
        closure=dE+wif+Dmat+rcap+rNH+ri+Rmat-wh-Wres
        checks["actuator_closure"]=close(closure,0.0,ABS_WORK,"signed actuator closure")
        return dict(rest_energy_before_J=E0+ecap0+K0,stored_energy_J=E1+ecap1+K1,
            NH_energy_J=E1,cap_energy_J=ecap1,kinetic_energy_J=K1,
            stored_change_J=dE,NH_change_J=dUNH,cap_change_J=ducap,kinetic_change_J=dK,
            NH_endpoint_remainder_J=rNH,cap_endpoint_remainder_J=rcap,
            inertia_endpoint_remainder_J=ri,interface_physical_work_J=wif,
            material_nominal_work_J=Dmat,material_signed_remainder_J=Rmat,
            material_force_work_J=wmat,holder_actuator_work_J=wh,
            residual_work_J=Wres,residual_work_bound_J=Wbound,closure_J=closure,
            independent_residual_N=residual,holder_reaction_N=
            np.sum((gCap+gIf).reshape(-1,3),axis=0).tolist(),identity_errors_J=checks)

    def step(self,x,v,a0,a1,h):
        p=self.p
        md=p.md;M=md/h**2
        pred=(x+h*v).ravel()
        F0,_=p.kinematics(x)
        B0=dev(F0.transpose(0,2,1)@F0)
        d0=(x-p.X-a0).ravel()
        w=TAU/h;bb=self.bounds(a1)
        u=x.ravel().copy()
        bad=self.feasible(u.reshape(-1,3),bb)
        need(bad is None,"initial state not feasible for new holder: "+str(bad),x)
        evals=0

        def evaluate(z,hessian):
            nonlocal evals
            evals+=1
            q=z.reshape(-1,3)
            bad=self.feasible(q,bb)
            if bad is not None:
                return None,bad
            e0=p.elastic(q,"nh",hessian,B0,self.eta/h)
            if e0 is None:
                return None,"material infeasible trial"
            e,g,J,K=e0
            if not np.all(np.isfinite(J)) or np.min(J)<=.05:
                return None,"tet Jacobian trial"
            d=(q-p.X-a1).ravel()
            dc=d-d0;inert=z-pred
            gd=self.Ka@d; gc=self.Ka@dc
            e=float(e)+.5*float(M@(inert*inert))+.5*float(d@gd)+.5*w*float(dc@gc)
            g=np.asarray(g)+M*inert+gd+w*gc
            need(np.isfinite(e) and np.all(np.isfinite(g)),"nonfinite objective",q)
            return (e,g,J,K),None

        backtracks=0
        accepted_trials=0
        for it in range(40):
            assembled,bad=evaluate(u,True)
            need(assembled is not None,"initial/trial infeasible: "+str(bad),u.reshape(-1,3))
            E,g,J,K=assembled
            residual=mx(g[p.free])
            if residual<self.tol:
                q=u.reshape(-1,3).copy()
                vv=(q-x)/h
                need(np.all(vv[p.cap,2]==0),"fixed cap normal velocity",q)
                try:
                    geom=self.geometry(q,a1,bb)
                    work=self.energy_terms(x,v,q,vv,a0,a1,h)
                    close(residual,work["independent_residual_N"],ABS_FORCE,
                          "independent residual reconstruction")
                except Refusal as ex:
                    if ex.candidate is None:
                        ex.candidate=q.copy()
                    raise
                return q,vv,dict(iterations=it,backtracks=backtracks,
                    evaluations=evals,accepted_trials=accepted_trials,
                    stationarity_N=residual,complementarity_J=0.0,
                    interior_no_bound_reaction=True,**geom,**work)
            H=K+sparse.diags(M,format="csc")+(1+w)*self.Ka
            Hf=H[p.free,:][:,p.free];gf=g[p.free]
            d=np.zeros(p.ndof)
            d[p.free]=spsolve(Hf,-gf)
            need(np.all(np.isfinite(d)),"nonfinite Newton direction",u.reshape(-1,3))
            need(mx(Hf@d[p.free]+gf)<=1e-8*max(mx(gf),1e-12),
                 "linear residual",u.reshape(-1,3))
            need(float(g@d)<0,"no ordinary feasible descent",u.reshape(-1,3))
            alpha=1.0;accepted=False;last_bad=None
            for ls in range(35):
                z=u+alpha*d
                trial,last_bad=evaluate(z,False)
                direction=float(g@(z-u))
                # Same ordinary Armijo event inequality as source, no
                # projection, geometry edits, stable retry or extra cap.
                if trial is not None and direction<0 and trial[0]<=E+1e-4*direction:
                    u=z;backtracks+=ls;accepted_trials+=1;accepted=True;break
                alpha*=.5
            need(accepted,"ordinary bounded line search refused: "+str(last_bad),
                 u.reshape(-1,3))
        raise Refusal("ordinary Newton iteration cap exhausted",u.reshape(-1,3))


def settle(rows):
    if not rows or rows[-1]["time_s"]!=END:
        return None
    final=np.array(rows[-1]["COM_relative_holder_m"])
    # Original tail policy, support stops at RELEASE rather than side release 4.2.
    max_speed=0.0;max_com_speed=0.0;max_drift=0.0;first=None
    for row in reversed(rows):
        t=row["time_s"]
        max_speed=max(max_speed,row["max_speed_m_s"])
        max_com_speed=max(max_com_speed,row["COM_speed_m_s"])
        drift=float(np.linalg.norm(np.asarray(row["COM_relative_holder_m"])-final))
        max_drift=max(max_drift,drift)
        if t>=RELEASE and END-t>=.5 and max_speed<.001 and max_com_speed<.001 and max_drift<.001:
            first=t-RELEASE
    return first


def run_case(model,hz,zero=False):
    p=model.p;h=1.0/hz
    controls=model.s.interface_controls(h)
    q=p.X.copy();v=np.zeros_like(q);a=drive(0,hz,zero)
    ref_com=np.sum(p.mass[:,None]*p.X,axis=0)/p.mass.sum()
    positions=[q.copy()];velocities=[v.copy()];holders=[a.copy()]
    rows=[];failure=None;candidate=None
    steps=1 if zero else END*hz
    start=time.monotonic()
    for step in range(1,steps+1):
        a1=drive(step,hz,zero)
        try:
            q1,v1,r=model.step(q,v,a,a1,h)
            com=np.sum(p.mass[:,None]*q1,axis=0)/p.mass.sum()
            old=np.sum(p.mass[:,None]*q,axis=0)/p.mass.sum()
            rel=q1-p.X-a1
            r.update(step=step,time_s=step/hz,holder_translation_m=a1.tolist(),
                COM_relative_holder_m=(com-a1).tolist(),
                COM_relative_rest_m=(com-a1-ref_com).tolist(),
                COM_speed_m_s=float(np.linalg.norm(com-old)/h),
                max_speed_m_s=float(np.linalg.norm(v1,axis=1).max()),
                max_displacement_relative_holder_m=float(np.linalg.norm(rel,axis=1).max()))
            if zero:
                need(r["max_displacement_relative_holder_m"]<.001 and
                    same_bytes(q1,p.X) and same_bytes(v1,np.zeros_like(v1)) and
                    r["holder_actuator_work_J"]==0.0,"all-zero exact static control",q1)
        except (Refusal,RuntimeError,ValueError,np.linalg.LinAlgError) as ex:
            failure=dict(step=step,time_s=step/hz,reason=str(ex),
                         holder_translation_m=a1.tolist(),type=type(ex).__name__)
            candidate=getattr(ex,"candidate",None)
            break
        rows.append(r);positions.append(q1.copy());velocities.append(v1.copy());holders.append(a1.copy())
        q,v,a=q1,v1,a1
    sums={}
    keys=("stored_change_J","interface_physical_work_J","material_nominal_work_J",
          "cap_endpoint_remainder_J","NH_endpoint_remainder_J",
          "inertia_endpoint_remainder_J","material_signed_remainder_J",
          "holder_actuator_work_J","residual_work_J","closure_J")
    if rows:
        sums={k:math.fsum(r[k] for r in rows) for k in keys}
    settled=settle(rows) if not zero and len(rows)==steps else None
    report=dict(rate_hz=hz,zero_control=zero,completed=len(rows),expected=steps,
        numerical_completed=len(rows)==steps and failure is None,status=
        ("REFUSED" if failure else "NUMERICAL_ONLY_PENDING_EXACT_BOUNDARY_AUDIT"),
        failure=failure,settling_after_release_s=settled,
        settling_status=("N/A zero control" if zero else
          ("not completed" if failure else ("censored >12s" if settled is None else "measured"))),
        physical_acceptance_claim=False,real_time_claim=False,native_claim=False,
        elapsed_cpu_s=time.monotonic()-start,interface_controls=controls,
        signed_work_sums_J=sums,rows=rows)
    if rows:
        report.update(max_residual_N=max(r["independent_residual_N"] for r in rows),
            min_J=min(r["min_J"] for r in rows),
            max_volume_error=max(abs(r["volume_ratio"]-1.0) for r in rows),
            max_skin_edge=max(r["skin_edge"]["max"] for r in rows),
            max_dome_edge=max(r["dome_edge"]["max"] for r in rows),
            max_principal_stretch=max(r["boundary_principal_max"] for r in rows),
            max_signed_material_remainder_J=max(abs(r["material_signed_remainder_J"]) for r in rows),
            terminal_displacement_m=rows[-1]["max_displacement_relative_holder_m"],
            terminal_speed_m_s=rows[-1]["max_speed_m_s"],
            max_identity_closure_J=max(abs(r["closure_J"]) for r in rows),
            terminal_COM_relative_rest_m=rows[-1]["COM_relative_rest_m"])
        closure_total=sums["stored_change_J"]+sums["interface_physical_work_J"]+sums["material_nominal_work_J"]+sums["cap_endpoint_remainder_J"]+sums["NH_endpoint_remainder_J"]+sums["inertia_endpoint_remainder_J"]+sums["material_signed_remainder_J"]-sums["holder_actuator_work_J"]-sums["residual_work_J"]
        report["global_closure_recomputed_J"]=closure_total
        report["global_closure_budget_J"]=len(rows)*ABS_WORK
        # Accumulation bound for already checked per-step absolute closure;
        # if this fails don't lose raw prefix. No solver tolerance is changed.
        if abs(closure_total)>len(rows)*ABS_WORK:
            report.update(status="REFUSED_GLOBAL_WORK_CLOSURE",numerical_completed=False)
    return report,np.asarray(positions,dtype="<f8"),np.asarray(velocities,dtype="<f8"),np.asarray(holders,dtype="<f8"),candidate


def compare(cases,model):
    # No rate equivalence tolerance asserted; 120Hz is only a comparator.
    if not all(z[0]["numerical_completed"] and not z[0]["zero_control"] for z in cases):
        return dict(scope="HOLD at least one rate refused; no cross-rate result")
    by={z[0]["rate_hz"]:z for z in cases}
    if set(by)!=set(RATES):
        return dict(scope="HOLD all four rates not run")
    p=model.p;s=model.s
    k=np.arange(END*10+1)
    ref=by[120];qi=ref[1][k*12]-ref[3][k*12,None,:]
    ci=np.einsum("a,tai->ti",p.mass,qi)/p.mass.sum()
    result={}
    for hz in RATES:
        case=by[hz]
        take=k*(hz//10)
        z=case[1][take]-case[3][take,None,:]
        delta=z-qi
        com=np.einsum("a,tai->ti",p.mass,z)/p.mass.sum()
        dc=np.linalg.norm(com-ci,axis=1)
        skin=np.linalg.norm(delta[:,np.unique(s.boundary)],axis=-1)
        cap=np.linalg.norm(delta[:,s.base,:2],axis=-1)
        result[str(hz)]=dict(samples=len(k),
            COM_max_m=float(dc.max()),COM_RMS_m=float(np.sqrt(np.mean(dc**2))),
            skin_max_m=float(skin.max()),skin_RMS_m=float(np.sqrt(np.mean(skin**2))),
            cap_max_m=float(cap.max()),cap_RMS_m=float(np.sqrt(np.mean(cap**2))),
            settling_after_release_s=case[0]["settling_after_release_s"])
    return dict(scope="common exact 10Hz samples, relative holder; 120Hz not convergence proof",
                rate_results=result,acceptance="HOLD physical/native/continuous/visual checks")


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("side",type=Path)
    ap.add_argument("reference",type=Path)
    ap.add_argument("fixture",type=Path)
    ap.add_argument("out",type=Path)
    ap.add_argument("--mode",choices=("zero-control","pilot","full"),required=True)
    args=ap.parse_args()
    pin(args.side,SIDE_SHA);pin(args.reference,REF_SHA);pin(args.fixture,MESH_SHA)
    need(not args.out.exists(),"output exists; use new directory")
    # Preserve raw source identity before importing and again after run.
    spec=importlib.util.spec_from_file_location("prior_side_exact",args.side)
    side=importlib.util.module_from_spec(spec);spec.loader.exec_module(side)
    reference=side.load_reference(args.reference)
    model=Holder(side,args.fixture,reference)
    args.out.mkdir(parents=True,exist_ok=False)
    rates=(60,) if args.mode=="pilot" else RATES
    zero=args.mode=="zero-control"
    reports=[];cases=[];files=[]
    for hz in rates:
        r,q,v,a,candidate=run_case(model,hz,zero)
        prefix=f"{hz}hz"
        report_path=args.out/(prefix+".json")
        trace_path=args.out/(prefix+".npz")
        report_path.write_text(json.dumps(r,indent=2,allow_nan=False)+"\n")
        with trace_path.open("xb") as fh:
            fields=dict(rest_positions=np.asarray(model.p.X,dtype="<f8"),
                positions=q,velocities=v,holder_translation=a,
                steps=np.arange(len(q),dtype="<i8"),
                times=np.arange(len(q),dtype="<f8")/hz)
            if candidate is not None:
                fields["refused_candidate_not_committed"]=candidate
            np.savez_compressed(fh,**fields)
        files.append(dict(report=report_path.name,report_sha256=file_sha(report_path),
                          trace=trace_path.name,trace_sha256=file_sha(trace_path)))
        reports.append({k:v for k,v in r.items() if k!="rows"})
        cases.append((r,q,v,a))
        # Preserve refused report but do not silently retry or change rate/parameters.
        if not r["numerical_completed"]:
            break
    pin(args.side,SIDE_SHA);pin(args.reference,REF_SHA);pin(args.fixture,MESH_SHA)
    summary=dict(scope=__doc__,plan_blob=PLAN_BLOB,mode=args.mode,
        current_source_SHA256=file_sha(Path(__file__)),
        source_pins=dict(side=SIDE_SHA,reference=REF_SHA,fixture=MESH_SHA),
        frozen=dict(radius_m=R,anchor=ANCHOR,interface_tau_s=TAU,mu_Pa=700,
            bulk_Pa=35000,rho_kg_m3=1000,eta_Pa_s=8.4,drive_amplitude_m=AMP,
            drive_release_s=RELEASE,fixed_observation_end_s=END),
        report_files=files,cases=reports,
        cross_rate=compare(cases,model) if not zero else dict(scope="static controls only"),
        expected_full_target=2990,strict_exact_boundary_audit_required=True,
        accepted_work_order=False)
    (args.out/"summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
    print(json.dumps(summary,indent=2,allow_nan=False))
    return 0 if len(cases)==len(rates) and all(r["numerical_completed"] for r in reports) else 1


if __name__=="__main__":
    raise SystemExit(main())
