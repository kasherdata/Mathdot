"""One-rate same-state release comparison only. No changes to parameters/gates.
The separately pinned controller must pass before invocation. No native/visual claim.
"""
from pathlib import Path
import json, sys, hashlib, importlib.util, time, math, argparse
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from free_holder import *
from midpoint_holder import MidpointHolder
D=Path(__file__).resolve().parent.parent
C=Path(__file__).resolve().parent
TRACE_SHA="7627f67d477d23551cd80b366891d48eb26df3ec3328ba8c95a0f35ede992dc1"
QSHA="131dcc061341c2682cef108416b9f86a3382930dcf4cee2a9439dcdcef91b8b5"
VSHA="06d5fdfc2b047748e371138e84867e50c04df9ac94bb068ba66050ba17357e8c"
MID_SHA="4aad933553f162d49358b09dbdb9353b20ab8b418b229d924cc77db4867d9270"
CONTROLS_SHA="59839d2347d1282f7a17dde872904921a2b3ab505e7b98eb8983318efb189726"
BE_SHA="b8230c31a4d4c476adf3abf04156b3cd8c1e2355523c99618b1e0a9fc12a4ff0"
def arrsha(a): return hashlib.sha256(np.asarray(a,dtype="<f8").tobytes()).hexdigest()
WORK=("stored_change_J","interface_physical_work_J","material_nominal_work_J","cap_endpoint_remainder_J","NH_endpoint_remainder_J","inertia_endpoint_remainder_J","material_signed_remainder_J","holder_actuator_work_J","residual_work_J","closure_J")
def fresh(model, hz, initial_q, initial_v, method):
    h=1./hz; p=model.p; a=np.zeros(3,dtype="<f8"); bb=model.bounds(a)
    q=initial_q.copy();v=initial_v.copy()
    need(arrsha(q)==QSHA and arrsha(v)==VSHA,"release state pin")
    model.geometry(q,a,bb)
    need(np.all(v[p.cap,2]==0),"release fixed normal velocity")
    P=[q.copy()]; V=[v.copy()]; M=[]; rows=[];failure=None;candidate=None
    ref_com=np.sum(p.mass[:,None]*p.X,axis=0)/p.mass.sum()
    controls=model.s.interface_controls(h); start=time.monotonic()
    for i in range(1,12*hz+1):
        t=1.+i/hz
        try:
            q1,v1,r=model.step(q,v,a,a,h)
            if method=="midpoint":
                qm=q+.5*(q1-q)
                need(same_bytes(v1,2*(q1-q)/h-v),"midpoint represented velocity",q1)
                model.geometry(qm,a,bb)
            else:
                qm=None
                need(same_bytes(v1,(q1-q)/h),"BE represented velocity",q1)
            com=np.sum(p.mass[:,None]*q1,axis=0)/p.mass.sum()
            old=np.sum(p.mass[:,None]*q,axis=0)/p.mass.sum()
            r.update(step=i,time_s=t,COM_relative_holder_m=com.tolist(),
                COM_relative_rest_m=(com-ref_com).tolist(),
                COM_speed_m_s=float(np.linalg.norm(com-old)/h),
                max_speed_m_s=float(np.linalg.norm(v1,axis=1).max()),
                max_displacement_relative_holder_m=float(np.linalg.norm(q1-p.X,axis=1).max()))
        except (Refusal,RuntimeError,ValueError,np.linalg.LinAlgError) as e:
            failure=dict(step=i,time_s=t,reason=str(e),type=type(e).__name__)
            candidate=getattr(e,"candidate",None); break
        rows.append(r);P.append(q1.copy());V.append(v1.copy())
        if qm is not None: M.append(qm.copy())
        q,v=q1,v1
    n=len(rows)
    sums={k:math.fsum(r[k] for r in rows) for k in WORK}
    absolute={k:math.fsum(abs(r[k]) for r in rows) for k in WORK}
    closed=(sums["stored_change_J"]+sums["interface_physical_work_J"]+sums["material_nominal_work_J"]+sums["cap_endpoint_remainder_J"]+sums["NH_endpoint_remainder_J"]+sums["inertia_endpoint_remainder_J"]+sums["material_signed_remainder_J"]-sums["holder_actuator_work_J"]-sums["residual_work_J"])
    complete=(n==12*hz and failure is None and abs(closed)<=n*ABS_WORK)
    settled=settle(rows) if complete else None
    report=dict(method=method,rate_hz=hz,completed=n,expected=12*hz,numerical_completed=complete,
        status="NUMERICAL_ONLY_PENDING_EXACT_BOUNDARY_AUDIT" if complete else "REFUSED",
        failure=failure,settling_after_release_s=settled,settling_status="measured" if settled is not None else ("censored >12s" if complete else "not completed"),
        physical_acceptance_claim=False,native_claim=False,real_time_claim=False,
        elapsed_cpu_s=time.monotonic()-start,interface_controls=controls,rows=rows,signed_work_sums_J=sums,absolute_work_sums_J=absolute,global_closure_recomputed_J=closed,global_closure_budget_J=n*ABS_WORK)
    if rows:
        report.update(max_residual_N=max(r["independent_residual_N"] for r in rows),
            min_J=min(r["min_J"] for r in rows),max_volume_error=max(abs(r["volume_ratio"]-1.) for r in rows),
            max_skin_edge=max(r["skin_edge"]["max"] for r in rows),max_dome_edge=max(r["dome_edge"]["max"] for r in rows),
            max_principal_stretch=max(r["boundary_principal_max"] for r in rows),max_identity_closure_J=max(abs(r["closure_J"]) for r in rows),
            terminal_displacement_m=rows[-1]["max_displacement_relative_holder_m"],terminal_speed_m_s=rows[-1]["max_speed_m_s"])
    data=dict(positions=np.asarray(P,dtype="<f8"),velocities=np.asarray(V,dtype="<f8"),
        release_positions=initial_q,release_velocities=initial_v,rest_positions=p.X.copy(),
        steps=np.arange(n+1,dtype="<i8"),times=1.+np.arange(n+1,dtype="<f8")/hz)
    if method=="midpoint":data["midpoints"]=np.asarray(M,dtype="<f8").reshape((-1,405,3))
    if candidate is not None:data["refused_candidate_not_committed"]=candidate
    return report,data

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("out",type=Path)
    ap.add_argument("--rate",type=int,required=True,choices=[240]);a=ap.parse_args()
    for path,sha in [(D/"free_holder.py",BE_SHA),(D/"side.py",SIDE_SHA),(D/"reference.py",REF_SHA),(D/"fixture-4.json",MESH_SHA),(D/"four-rates/120hz.npz",TRACE_SHA),(C/"midpoint_holder.py",MID_SHA),(C/"controls.log",CONTROLS_SHA)]:
        pin(path,sha)
    receipt=json.loads((C/"controls.log").read_bytes())
    need(receipt["source"]==MID_SHA and len(receipt["results"])==4 and
        all(x["zero_control"]["all_work_zero"] and all(max(t["relative_tangent_errors"])<1e-6 for t in x["tests"]) for x in receipt["results"]),"static controls receipt")
    spec=importlib.util.spec_from_file_location("prior_side_exact",D/"side.py")
    side=importlib.util.module_from_spec(spec);spec.loader.exec_module(side)
    ref=side.load_reference(D/"reference.py")
    with np.load(D/"four-rates/120hz.npz",allow_pickle=False) as z:
        iq=z["positions"][120].copy();iv=z["velocities"][120].copy()
        need(arrsha(iq)==QSHA and arrsha(iv)==VSHA and z["times"][120]==1. and np.all(z["holder_translation"][120]==0),"source frame")
    pin(C/"controls240.log","77a57f11a313d7cc8f0b72ea083a858dcb6f93194616e251a6fefe9b6420d672")
    receipt240=json.loads((C/"controls240.log").read_bytes())
    need(receipt240["source"]==MID_SHA and len(receipt240["results"])==1 and receipt240["results"][0]["rate_hz"]==240 and receipt240["results"][0]["zero_control"]["all_work_zero"] and all(max(t["relative_tangent_errors"])<1e-6 for t in receipt240["results"][0]["tests"]),"240Hz controls receipt")
    a.out.mkdir(parents=True,exist_ok=False)
    reports=[];files=[]
    # One finer midpoint trajectory only. Stop at first refusal.
    for name,cls in [("midpoint",MidpointHolder)]:
        m=cls(side,D/"fixture-4.json",ref)
        report,data=fresh(m,a.rate,iq,iv,name)
        rp=a.out/(name+".json");tp=a.out/(name+".npz")
        rp.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        with tp.open("xb") as f:np.savez_compressed(f,**data)
        files.append(dict(method=name,report=rp.name,report_sha256=file_sha(rp),trace=tp.name,trace_sha256=file_sha(tp)))
        reports.append({k:v for k,v in report.items() if k!="rows"})
        if not report["numerical_completed"]:break
    s=dict(scope="single 240Hz midpoint-only same-state contact-free diagnostic only; no cross-rate convergence or physical/native/visual claim",
        source_pins=dict(wrapper=BE_SHA,midpoint=MID_SHA,controls=CONTROLS_SHA,controls240="77a57f11a313d7cc8f0b72ea083a858dcb6f93194616e251a6fefe9b6420d672",trace=TRACE_SHA,fixture=MESH_SHA,side=SIDE_SHA,reference=REF_SHA),
        driver_sha256=file_sha(Path(__file__)),rate=a.rate,expected_each=12*a.rate,release_q=QSHA,release_v=VSHA,files=files,cases=reports,accepted_work_order=False)
    (a.out/"summary.json").write_text(json.dumps(s,indent=2,allow_nan=False)+"\n")
    print(json.dumps(s,indent=2,allow_nan=False))
    return 0 if len(reports)==1 and all(x["numerical_completed"] for x in reports) else 1
if __name__=="__main__":raise SystemExit(main())
