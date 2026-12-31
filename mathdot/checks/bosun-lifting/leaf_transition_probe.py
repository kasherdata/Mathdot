#!/usr/bin/env python3
"""Synthetic decorative-leaf translation transitions, not physical trajectories."""
import argparse
import json
import math
import os
import time
from collections import defaultdict

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np

SEED = 27431
DURATIONS = (.15, .30, .60)
PHASES = np.linspace(-.45, .45, 181)
METHODS = ("direct", "cubic", "quintic", "correction")
# Illustrative engineering refusal envelope, not perceptual or physical limits.
LIMITS = {"initial_velocity_mismatch": 1.5, "segment_overshoot": .04,
          "nearest_path_distance": .20, "speed_ratio": 1.35,
          "jerk_absolute_floor": 80., "jerk_reference_multiple": 4.}


def path(spec, t, order=0):
    t = np.asarray(t)[..., None]
    o, v, amp, freq, phase = spec
    p = amp * freq**order * np.sin(freq*t + phase + order*np.pi/2)
    if order == 0:
        p = p + o + v*t
    elif order == 1:
        p = p + v
    return p


def norm(p):
    return np.linalg.norm(p, axis=-1)


def choose_phase(a, b):
    # Fixed descriptor search, same selected phase for every method/duration.
    p = path(b, PHASES, 0)-path(a, 0, 0)
    v = path(b, PHASES, 1)-path(a, 0, 1)
    q = path(b, PHASES, 2)-path(a, 0, 2)
    cost = norm(p)**2 + .25**2*norm(v)**2 + .03**2*norm(q)**2
    return float(PHASES[int(np.argmin(cost))])


def correction_coefficients(a, b, phase, T):
    c0 = path(a, 0, 0)-path(b, phase, 0)
    c1 = T*(path(a, 0, 1)-path(b, phase, 1))
    c2 = .5*T*T*(path(a, 0, 2)-path(b, phase, 2))
    return np.array([c0, c1, c2, -10*c0-6*c1-3*c2,
                     15*c0+8*c1+3*c2, -6*c0-3*c1-c2])


def poly(coeff, u, order, T):
    # Explicit polynomial derivative, normalized time u=t/T.
    c = np.polynomial.polynomial.polyder(coeff, m=order, axis=0)
    if coeff.ndim == 1:
        return np.polynomial.polynomial.polyval(u, c)/T**order
    return np.stack([np.polynomial.polynomial.polyval(u, c[:,i])
                     for i in range(c.shape[1])], axis=-1)/T**order


def transition(method, a, b, phase, T, t, order=0, corr=None):
    t = np.asarray(t)
    u = t/T
    if method == "direct":
        return path(b, t+phase, order)
    if method == "correction":
        return path(b, t+phase, order) + poly(corr, u, order, T)
    coeff = (np.array([0., 0., 3., -2.]) if method == "cubic"
             else np.array([0., 0., 0., 10., -15., 6.]))
    out = path(a, t, order)
    for k in range(order+1):
        w = poly(coeff, u, k, T)[..., None]
        out = out + math.comb(order,k)*w*(path(b,t+phase,order-k)
                                          -path(a,t,order-k))
    return out


def finite_boundary(fn, t, sign, h):
    # Independent one-sided position-only finite differences; derivative sign
    # corrected for the backward side. Never use analytic derivatives here.
    a, b, c, d = [fn(t+sign*h*i) for i in range(4)]
    v = sign*(-11*a+18*b-9*c+2*d)/(6*h)
    acc = (2*a-5*b+4*c-d)/(h*h)
    return (a, v, acc)


def specimen(a, b, phase, T, method):
    t = np.linspace(0,T,513)
    corr = correction_coefficients(a,b,phase,T) if method=="correction" else None
    f = lambda t,order=0: transition(method,a,b,phase,T,t,order,corr)
    xyz,v,acc,j = [f(t,k) for k in range(4)]
    aa,bb = path(a,t),path(b,t+phase)
    ab=bb-aa
    u=np.sum((xyz-aa)*ab,axis=1)/np.maximum(np.sum(ab*ab,axis=1),1e-30)
    closest=aa+np.clip(u,0,1)[:,None]*ab
    vmax=max(float(np.max(norm(path(a,t,1)))),float(np.max(norm(path(b,t+phase,1)))),1e-12)
    jmax=max(float(np.max(norm(path(a,t,3)))),float(np.max(norm(path(b,t+phase,3)))),1e-12)
    # Boundary jumps (branch-side derivatives) and independent finite-diff witness.
    exact=np.array([[norm(f(0,k)-path(a,0,k)),norm(f(T,k)-path(b,T+phase,k))]
                    for k in range(3)])
    h=1e-5
    l=finite_boundary(lambda x:path(a,x),0,-1,h)
    r=finite_boundary(lambda x:f(x),0,+1,h)
    l2=finite_boundary(lambda x:f(x),T,-1,h)
    r2=finite_boundary(lambda x:path(b,x+phase),T,+1,h)
    finite=np.array([[norm(r[k]-l[k]),norm(r2[k]-l2[k])] for k in range(3)])
    rows={"p_jump":float(max(exact[0])),"v_jump":float(max(exact[1])),
          "a_jump":float(max(exact[2])),"finite_v_jump":float(max(finite[1])),
          "finite_a_jump":float(max(finite[2])),
          "finite_analytic_discrepancy":float(np.max(abs(finite-exact))),
          "segment_overshoot":float(max(norm(xyz-closest))),
          "nearest_path_distance":float(max(np.minimum(norm(xyz-aa),norm(xyz-bb)))),
          "target_distance":float(max(norm(xyz-bb))),
          "speed_ratio":float(max(norm(v))/vmax),
          "interior_peak_jerk":float(max(norm(j))),
          "jerk_reference_ratio":float(max(norm(j))/jmax)}
    rows["accepted"]=(method in ("quintic","correction")
        and norm(path(a,0,1)-path(b,phase,1))<=LIMITS["initial_velocity_mismatch"]
        and rows["p_jump"]<1e-8 and rows["v_jump"]<1e-8 and rows["a_jump"]<1e-7
        and rows["segment_overshoot"]<=LIMITS["segment_overshoot"]
        and rows["nearest_path_distance"]<=LIMITS["nearest_path_distance"]
        and rows["speed_ratio"]<=LIMITS["speed_ratio"]
        and rows["interior_peak_jerk"]<=max(LIMITS["jerk_absolute_floor"],
                                           LIMITS["jerk_reference_multiple"]*jmax))
    return rows


def make_cases():
    rng=np.random.default_rng(SEED)
    result=[]
    def spec(offset, drift, amp, freq, phase):
        return tuple(np.asarray(x,float) for x in (offset,drift,amp,freq,phase))
    # Moderate synthetic decorative oscillation and descent; no physical model.
    for i in range(40):
        a=spec(rng.uniform(-.12,.12,2),[rng.uniform(-.15,.15),rng.uniform(-.9,-.5)],
               rng.uniform([.12,.02],[.34,.08]),rng.uniform([1.8,1.0],[4.0,3.0]),
               rng.uniform(-np.pi,np.pi,2))
        b=spec(rng.uniform(-.12,.12,2),[rng.uniform(-.15,.15),rng.uniform(-.9,-.5)],
               rng.uniform([.12,.02],[.34,.08]),rng.uniform([1.8,1.0],[4.0,3.0]),
               rng.uniform(-np.pi,np.pi,2))
        result.append(("ordinary",i,a,b))
    # Deliberately incompatible decorative clip: large downward rate mismatch.
    for i in range(12):
        a=spec([0,0],[0,-.65],[.23,.05],[2.2,1.5],[.1,.2])
        b=spec([0,0],[0,-3.4-.2*i],[.20,.04],[3.1,1.2],[.2,.6])
        result.append(("high_mismatch",i,a,b))
    return result


def summarize(rows):
    out={}
    keys=("p_jump","v_jump","a_jump","finite_v_jump","finite_a_jump",
          "finite_analytic_discrepancy","segment_overshoot","nearest_path_distance",
          "target_distance","speed_ratio","interior_peak_jerk","jerk_reference_ratio")
    for group in ("ordinary","high_mismatch"):
        for method in METHODS:
            for T in DURATIONS:
                x=[r for r in rows if r["group"]==group and r["method"]==method and r["T"]==T]
                out[f"{group}/{method}/{T}"]={"n":len(x),"accepted":sum(r["accepted"] for r in x),
                    **{k:{"median":float(np.median([r[k] for r in x])),
                           "max":float(max(r[k] for r in x))} for k in keys}}
    return out


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--verbose",action="store_true",help="include all per-case rows")
    args=ap.parse_args()
    start=time.perf_counter()
    rows=[];phase_rows=[];selected=[];phase_ms=0.;eval_ms=defaultdict(float)
    for group,i,a,b in make_cases():
        begin=time.perf_counter();phase=choose_phase(a,b);phase_ms+=(time.perf_counter()-begin)*1000
        phase_rows.append({"group":group,"i":i,"phase":phase,
            "raw_position":float(norm(path(a,0)-path(b,0))),
            "matched_position":float(norm(path(a,0)-path(b,phase))),
            "raw_velocity":float(norm(path(a,0,1)-path(b,0,1))),
            "matched_velocity":float(norm(path(a,0,1)-path(b,phase,1)))})
        candidates=[]
        for T in DURATIONS:
            for method in METHODS:
                begin=time.perf_counter()
                r=specimen(a,b,phase,T,method)
                eval_ms[method]+=(time.perf_counter()-begin)*1000
                r.update(group=group,i=i,phase=phase,T=T,method=method)
                rows.append(r)
                if r["accepted"]:candidates.append(r)
        # Shortest passing transition, then prefer lower interior peak jerk.
        if candidates:
            chosen=min(candidates,key=lambda r:(r["T"],r["interior_peak_jerk"],r["method"]))
            selected.append(chosen)
        else:selected.append({"group":group,"i":i,"refuse":True})
    # Assert mathematically expected C1/C2 boundary properties with independent finite witness.
    for r in rows:
        if r["method"] in ("cubic","quintic","correction"):
            assert r["p_jump"]<1e-8 and r["v_jump"]<1e-8
            assert r["finite_v_jump"]<1e-4
        if r["method"] in ("quintic","correction"):
            assert r["a_jump"]<1e-7 and r["finite_a_jump"]<.01
    assert not any(x.get("accepted") for x in selected if x["group"]=="high_mismatch")
    out={"seed":SEED,"durations":DURATIONS,"limits":LIMITS,"phase_count":len(PHASES),
         "cases":len(phase_rows),"phase_setup_ms":phase_ms,"analysis_ms_by_method":dict(eval_ms),
         "wall_ms":(time.perf_counter()-start)*1000,"groups":summarize(rows),
         "phase":phase_rows,"selected":selected,
         "scope":"analytic sampled decorative 2D clips; no physical model or renderer"}
    if args.verbose:out["rows"]=rows
    print(json.dumps(out,separators=(",",":"),allow_nan=False, default=lambda x:x.item()))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
