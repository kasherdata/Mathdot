"""Independent tail trace pin, join, represented midpoint and exact holder checks."""
import argparse,json,hashlib,sys
from pathlib import Path
import numpy as np
C=Path(__file__).resolve().parent;D=C.parent
from release_export import boundary,geometry_report,same,need,sha,asha,MESH_SHA,BE_SHA,MID_SHA,R
DRIVER_SHA="6b0f50d1381da9558d6f54954ab0c26080924127861190b88180726df9a195ca"
RAW="cff00ee69ccfd2a440e0eb60d5e6732053b98a171081a3ab2d82766d420eda18";REPORT="d632b8622d0c9e5d4813fde06ae1b01c03ddd31b2e7619bc4dea1fee4e14a1f1"
QEND="3b31f5e70381eaa3a7f0bdec27dd114eb6c1654043e5fbf068d8df4851f7fe95";VEND="dd0799b3b5a843381794937bdb4df8004477e4d89c513fe14db7380983303760"
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("run",type=Path);ap.add_argument("out",type=Path);ap.add_argument("--summary-sha256",required=True);a=ap.parse_args()
    for p,h in [(D/"fixture-4.json",MESH_SHA),(C/"continue120.py",DRIVER_SHA),(C/"rate120/midpoint.npz",RAW),(C/"rate120/midpoint.json",REPORT),(D/"free_holder.py",BE_SHA),(C/"midpoint_holder.py",MID_SHA)]:need(sha(p)==h,"pin "+str(p))
    m=json.loads((D/"fixture-4.json").read_bytes());X=np.array(m["v"],dtype="<f8");cap=np.array(m["cap"],dtype=np.int64);noncap=np.setdiff1d(np.arange(405),cap)
    need(X.shape==(405,3) and cap.shape==(81,) and len(m["tets"])==1536 and len(m["boundary"])==512 and m["summary"]["boundary_topological_certificate"] and m["summary"]["exact_volume_closed"],"fixture")
    with np.load(C/"rate120/midpoint.npz",allow_pickle=False) as z:
        q0=z["positions"][-1];v0=z["velocities"][-1];need(z["times"][-1]==13. and asha(q0)==QEND and asha(v0)==VEND,"archived join")
    sp=a.run/"summary.json";need(sha(sp)==a.summary_sha256,"summary pin");s=json.loads(sp.read_bytes())
    need(s["driver_sha256"]==DRIVER_SHA and s["source_pins"]==dict(wrapper=BE_SHA,midpoint=MID_SHA,fixture=MESH_SHA,prior_report=REPORT,prior_trace=RAW),"source pins")
    rp=a.run/"tail.json";tp=a.run/"tail.npz";need(sha(rp)==s["report_sha256"] and sha(tp)==s["trace_sha256"],"trace/report hashes")
    r=json.loads(rp.read_bytes());n=r["completed_tail"];need(type(n) is int and 0<=n<=1440 and r["expected_tail"]==1440 and len(r["rows"])==n and r["method"]=="midpoint" and r["rate_hz"]==120 and r["predecessor_step_byte_exact"] is True and r["join_q_sha256"]==QEND and r["join_v_sha256"]==VEND and r["previous_report_sha256"]==REPORT and r["previous_trace_sha256"]==RAW and not r["physical_acceptance_claim"] and not r["native_claim"],"receipt scope")
    with np.load(tp,allow_pickle=False) as z:
        keys={"positions","velocities","midpoints","join_positions","join_velocities","rest_positions","steps","times"}
        need(set(z.files)==keys or (not r["numerical_completed"] and set(z.files)==keys|{"refused_candidate_not_committed"}),"fields")
        P=z["positions"];V=z["velocities"];Q=z["midpoints"];need(same(z["rest_positions"],X) and same(z["join_positions"],q0) and same(z["join_velocities"],v0),"join/rest bytes")
        need(np.array_equal(z["steps"],1440+np.arange(n+1)) and np.array_equal(z["times"],1.+(1440+np.arange(n+1))/120),"global schedule")
    need(P.shape==(n+1,405,3) and V.shape==P.shape and Q.shape==(n,405,3) and P.dtype==V.dtype==Q.dtype==np.dtype("<f8") and same(P[0],q0) and same(V[0],v0) and np.all(np.isfinite(P)) and np.all(np.isfinite(V)) and np.all(np.isfinite(Q)),"raw finite join/prefix")
    h=1./120
    for i in range(n+1):
        boundary(X,P[i],cap,noncap);need(np.all(V[i,cap,2]==0),"fixed normal velocity")
        if i:
            dq=P[i]-P[i-1];need(same(V[i],2*dq/h-V[i-1]) and same(Q[i-1],P[i-1]+.5*dq),"represented true midpoint")
            boundary(X,Q[i-1],cap,noncap)
            d=r["rows"][i-1];need(d["step"]==1440+i and d["time_s"]==1.+(1440+i)/120 and d["stationarity_N"]<1e-6*700*R**2 and d["independent_residual_N"]<1e-6*700*R**2 and d["interior_no_bound_reaction"] and d["complementarity_J"]==0.,"reported gates")
            geometry_report(d);geometry_report(d["midpoint_geometry"])
    a.out.mkdir(parents=True,exist_ok=False);chunks=[]
    for kind,A in (("endpoint",P),("midpoint",Q)):
        for first in range(0,len(A),1000):
            end=min(len(A),first+1000);path=a.out/f"tail_{kind}_{first:04d}_{end-1:04d}.json"
            path.write_text(json.dumps([dict(label=f"tail_{kind}_{i:04d}",positions=A[i].tolist()) for i in range(first,end)],separators=(",",":"),allow_nan=False)+"\n")
            chunks.append(dict(kind=kind,count=end-first,first=first,last=end-1,frames=path.name,sha256=sha(path)))
    out=dict(scope="exact archived join and represented tail sample provenance; no swept/native claim",fixture_sha256=MESH_SHA,summary_sha256=a.summary_sha256,prior_trace_sha256=RAW,join_q_sha256=QEND,join_v_sha256=VEND,completed_tail=n,chunks=chunks,total_samples=sum(c["count"] for c in chunks))
    dst=a.out/"export-manifest.json";dst.write_text(json.dumps(out,indent=2)+"\n");print(dst.read_text())
if __name__=="__main__":main()
