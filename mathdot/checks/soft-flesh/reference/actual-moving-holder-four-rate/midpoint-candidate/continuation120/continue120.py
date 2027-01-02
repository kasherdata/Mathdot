"""Same-material continuation of audited 120Hz release, separate 24-second observation.
Verify one archived predecessor step before extending. No production/visual/native claim.
"""
from pathlib import Path
import sys,json,hashlib,importlib.util,time,math,argparse
import numpy as np
C=Path(__file__).resolve().parent;D=C.parent
sys.path.insert(0,str(D))
from free_holder import *
from midpoint_holder import MidpointHolder
RAW_SHA="cff00ee69ccfd2a440e0eb60d5e6732053b98a171081a3ab2d82766d420eda18"
REP_SHA="d632b8622d0c9e5d4813fde06ae1b01c03ddd31b2e7619bc4dea1fee4e14a1f1"
QEND="3b31f5e70381eaa3a7f0bdec27dd114eb6c1654043e5fbf068d8df4851f7fe95"
VEND="dd0799b3b5a843381794937bdb4df8004477e4d89c513fe14db7380983303760"
MID_SHA="4aad933553f162d49358b09dbdb9353b20ab8b418b229d924cc77db4867d9270"
BE_SHA="b8230c31a4d4c476adf3abf04156b3cd8c1e2355523c99618b1e0a9fc12a4ff0"
WORK=("stored_change_J","interface_physical_work_J","material_nominal_work_J","cap_endpoint_remainder_J","NH_endpoint_remainder_J","inertia_endpoint_remainder_J","material_signed_remainder_J","holder_actuator_work_J","residual_work_J","closure_J")
def arrsha(x):return hashlib.sha256(np.asarray(x,dtype="<f8").tobytes()).hexdigest()
def sums(rows,absval=False):
    return {k:math.fsum(abs(r[k]) if absval else r[k] for r in rows) for k in WORK}
def settle_extended(rows):
    horizon=25.
    if not rows or rows[-1]["time_s"]!=horizon:return None
    final=np.array(rows[-1]["COM_relative_holder_m"])
    speed=comspeed=driftmax=0.;first=None
    for row in reversed(rows):
        t=row["time_s"];speed=max(speed,row["max_speed_m_s"]);comspeed=max(comspeed,row["COM_speed_m_s"])
        driftmax=max(driftmax,float(np.linalg.norm(np.asarray(row["COM_relative_holder_m"])-final)))
        if t>=1. and horizon-t>=.5 and speed<.001 and comspeed<.001 and driftmax<.001:first=t-1.
    return first
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("out",type=Path);a=ap.parse_args()
    for path,expected in [(D/"free_holder.py",BE_SHA),(D/"side.py",SIDE_SHA),(D/"reference.py",REF_SHA),(D/"fixture-4.json",MESH_SHA),(C/"midpoint_holder.py",MID_SHA),(C/"rate120/midpoint.npz",RAW_SHA),(C/"rate120/midpoint.json",REP_SHA)]:
        pin(path,expected)
    pre=json.loads((C/"rate120/midpoint.json").read_bytes());need(pre["numerical_completed"] and pre["completed"]==1440 and pre["rate_hz"]==120 and pre["method"]=="midpoint" and pre["settling_status"]=="censored >12s","prior actual scope")
    with np.load(C/"rate120/midpoint.npz",allow_pickle=False) as z:
        q0=z["positions"][-1].copy();v0=z["velocities"][-1].copy()
        qprev=z["positions"][-2].copy();vprev=z["velocities"][-2].copy()
        need(z["times"][-1]==13. and arrsha(q0)==QEND and arrsha(v0)==VEND,"prior terminal bytes")
    spec=importlib.util.spec_from_file_location("prior_side_exact",D/"side.py");side=importlib.util.module_from_spec(spec);spec.loader.exec_module(side)
    ref=side.load_reference(D/"reference.py");model=MidpointHolder(side,D/"fixture-4.json",ref);p=model.p
    hz=120;h=1./hz;z0=np.zeros(3,dtype="<f8");bb=model.bounds(z0)
    model.geometry(q0,z0,bb);need(np.all(v0[p.cap,2]==0),"prior fixed normal")
    # Bounded replay of last original transition checks restart/predictor determinism.
    qr,vr,witness=model.step(qprev,vprev,z0,z0,h)
    need(same_bytes(qr,q0) and same_bytes(vr,v0),"predecessor single-step restart parity")
    q=q0.copy();v=v0.copy();P=[q.copy()];V=[v.copy()];M=[];rows=[];failure=None;candidate=None
    a.out.mkdir(parents=True,exist_ok=False); start=time.monotonic()
    ref_com=np.sum(p.mass[:,None]*p.X,axis=0)/p.mass.sum()
    for j in range(1,1441):
        i=1440+j;t=1.+i/hz
        try:
            q1,v1,r=model.step(q,v,z0,z0,h)
            dq=q1-q;qm=q+.5*dq
            need(same_bytes(v1,2*dq/h-v),"represented velocity",q1)
            model.geometry(qm,z0,bb)
            com=np.sum(p.mass[:,None]*q1,axis=0)/p.mass.sum()
            old=np.sum(p.mass[:,None]*q,axis=0)/p.mass.sum()
            r.update(step=i,time_s=t,COM_relative_holder_m=com.tolist(),COM_relative_rest_m=(com-ref_com).tolist(),
                COM_speed_m_s=float(np.linalg.norm(com-old)/h),max_speed_m_s=float(np.linalg.norm(v1,axis=1).max()),max_displacement_relative_holder_m=float(np.linalg.norm(q1-p.X,axis=1).max()))
        except (Refusal,RuntimeError,ValueError,np.linalg.LinAlgError) as e:
            failure=dict(step=i,time_s=t,reason=str(e),type=type(e).__name__);candidate=getattr(e,"candidate",None);break
        rows.append(r);P.append(q1.copy());V.append(v1.copy());M.append(qm.copy());q,v=q1,v1
    n=len(rows);combined=pre["rows"]+rows
    need(len(combined)==1440+n and all(r["step"]==i+1 for i,r in enumerate(combined)),"joined step counts")
    full=sums(combined);tail=sums(rows);absfull=sums(combined,True)
    def closure(w):return w["stored_change_J"]+w["interface_physical_work_J"]+w["material_nominal_work_J"]+w["cap_endpoint_remainder_J"]+w["NH_endpoint_remainder_J"]+w["inertia_endpoint_remainder_J"]+w["material_signed_remainder_J"]-w["holder_actuator_work_J"]-w["residual_work_J"]
    complete=(n==1440 and failure is None and abs(closure(tail))<=n*ABS_WORK and abs(closure(full))<=len(combined)*ABS_WORK)
    settled=settle_extended(combined) if complete else None
    report=dict(scope="separate fixed-horizon continuation of 12-second censored release; no physical/native/visual claim",
        method="midpoint",rate_hz=120,expected_tail=1440,completed_tail=n,numerical_completed=complete,failure=failure,
        previous_summary_sha256=file_sha(C/"rate120/summary.json"),previous_report_sha256=REP_SHA,previous_trace_sha256=RAW_SHA,
        join_q_sha256=QEND,join_v_sha256=VEND,predecessor_step_byte_exact=True,
        previous_settling_status=pre["settling_status"],settling_after_release_s=settled,settling_status="measured" if settled is not None else ("censored >24s" if complete else "not completed"),
        signed_work_sums_tail_J=tail,signed_work_sums_combined_J=full,absolute_work_sums_combined_J=absfull,global_closure_tail_J=closure(tail),global_closure_combined_J=closure(full),
        elapsed_cpu_s=time.monotonic()-start,rows=rows,physical_acceptance_claim=False,native_claim=False,real_time_claim=False)
    if rows:
        report.update(max_residual_N=max(r["independent_residual_N"] for r in rows),min_J=min(r["min_J"] for r in rows),
                      max_volume_error=max(abs(r["volume_ratio"]-1.) for r in rows),max_skin_edge=max(r["skin_edge"]["max"] for r in rows),
                      terminal_speed_m_s=rows[-1]["max_speed_m_s"],terminal_displacement_m=rows[-1]["max_displacement_relative_holder_m"])
    rp=a.out/"tail.json";tp=a.out/"tail.npz"
    rp.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    fields=dict(positions=np.asarray(P,dtype="<f8"),velocities=np.asarray(V,dtype="<f8"),midpoints=np.asarray(M,dtype="<f8").reshape((-1,405,3)),
      join_positions=q0,join_velocities=v0,rest_positions=p.X.copy(),steps=1440+np.arange(n+1,dtype="<i8"),times=1.+(1440+np.arange(n+1,dtype="<f8"))/hz)
    if candidate is not None:fields["refused_candidate_not_committed"]=candidate
    with tp.open("xb") as f:np.savez_compressed(f,**fields)
    s=dict(driver_sha256=file_sha(Path(__file__)),source_pins=dict(wrapper=BE_SHA,midpoint=MID_SHA,fixture=MESH_SHA,prior_report=REP_SHA,prior_trace=RAW_SHA),
          report_sha256=file_sha(rp),trace_sha256=file_sha(tp),case={k:v for k,v in report.items() if k!="rows"})
    (a.out/"summary.json").write_text(json.dumps(s,indent=2,allow_nan=False)+"\n");print(json.dumps(s,indent=2,allow_nan=False))
    return 0 if complete else 1
if __name__=="__main__":raise SystemExit(main())
