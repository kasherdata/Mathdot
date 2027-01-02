"""Independent release-state trace validator; emits endpoints and true midpoint samples separately."""
import argparse, json, hashlib, math, sys
from pathlib import Path
from fractions import Fraction
import numpy as np
C=Path(__file__).resolve().parent;D=C.parent
MESH_SHA="df1929a5fda06764ca6d08925e980d49ce97b2242d17bb4fb4786031f022a1bf"
QSHA="131dcc061341c2682cef108416b9f86a3382930dcf4cee2a9439dcdcef91b8b5"
VSHA="06d5fdfc2b047748e371138e84867e50c04df9ac94bb068ba66050ba17357e8c"
TRACE_SHA="7627f67d477d23551cd80b366891d48eb26df3ec3328ba8c95a0f35ede992dc1"
BE_SHA="b8230c31a4d4c476adf3abf04156b3cd8c1e2355523c99618b1e0a9fc12a4ff0"
MID_SHA="4aad933553f162d49358b09dbdb9353b20ab8b418b229d924cc77db4867d9270"
CONTROLS_SHA="59839d2347d1282f7a17dde872904921a2b3ab505e7b98eb8983318efb189726"
DRIVER_SHA="aecc7e54cba96ce2f71f79e39212769eb36de7d8fef26f0472faa94ab6079e75"
R=.065;CEN=1.08*R;SLIP=1.10*R
def need(c,x):
    if not bool(c):raise ValueError(x)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def asha(x):return hashlib.sha256(np.asarray(x,dtype="<f8").tobytes()).hexdigest()
def same(a,b):return a.shape==b.shape and a.dtype==b.dtype and a.tobytes()==b.tobytes()
def rational(x):return Fraction.from_float(float(x))
def boundary(X,z,cap,noncap):
    need(z.shape==(405,3) and np.all(np.isfinite(z)),"finite represented sample")
    need(same(X[cap,2],z[cap,2]),"cap normal exact")
    need(np.all(z[:,2]>=0) and np.all(z[noncap,2]>0),"no floor contact")
    for x,y,_ in z:
        need(abs(rational(x)+rational(CEN))<rational(.25) and abs(rational(y))<rational(.25),"finite holder")
    for i in cap:
        for a in (0,1):
            d=rational(z[i,a])-rational(X[i,a])
            need(abs(d)<rational(SLIP) and abs(d)<=rational(.5*R),"strict inner slide")
def geometry_report(r):
    need(r["min_J"]>.05 and abs(r["volume_ratio"]-1.)<=.03,"reported committed geometry gates")
    need(all(k["p95"]<1.4 and k["worst5_mean"]<1.4 and k["max"]<1.4 for k in (r["skin_edge"],r["dome_edge"])),"reported committed skin gates")
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("run",type=Path);ap.add_argument("out",type=Path)
    ap.add_argument("--summary-sha256",required=True);a=ap.parse_args()
    for path,expected in [(D/"fixture-4.json",MESH_SHA),(D/"four-rates/120hz.npz",TRACE_SHA),
             (C/"release_driver240.py",DRIVER_SHA),(D/"free_holder.py",BE_SHA),(C/"midpoint_holder.py",MID_SHA),(C/"controls.log",CONTROLS_SHA),(C/"controls240.log","77a57f11a313d7cc8f0b72ea083a858dcb6f93194616e251a6fefe9b6420d672")]:
        need(sha(path)==expected,"pin "+str(path))
    m=json.loads((D/"fixture-4.json").read_bytes());X=np.array(m["v"],dtype="<f8");cap=np.array(m["cap"],dtype=np.int64);noncap=np.setdiff1d(np.arange(405),cap)
    need(X.shape==(405,3) and cap.shape==(81,) and len(set(cap))==81 and len(m["tets"])==1536 and len(m["boundary"])==512 and m["summary"]["boundary_topological_certificate"] and m["summary"]["exact_volume_closed"],"fixture")
    with np.load(D/"four-rates/120hz.npz",allow_pickle=False) as z:
        q0=z["positions"][120];v0=z["velocities"][120]
        need(asha(q0)==QSHA and asha(v0)==VSHA and z["times"][120]==1. and np.all(z["holder_translation"][120]==0),"release source pin")
    sp=a.run/"summary.json";need(sha(sp)==a.summary_sha256,"summary pin");s=json.loads(sp.read_bytes())
    pins=s["source_pins"]
    need(s["driver_sha256"]==DRIVER_SHA and s["rate"]==240 and s["expected_each"]==2880 and s["release_q"]==QSHA and s["release_v"]==VSHA and not s["accepted_work_order"] and pins==dict(wrapper=BE_SHA,midpoint=MID_SHA,controls=CONTROLS_SHA,controls240="77a57f11a313d7cc8f0b72ea083a858dcb6f93194616e251a6fefe9b6420d672",trace=TRACE_SHA,fixture=MESH_SHA,side="98d1c016074088e0b453a4c1388fbba346ed11ce0f2d04f08069a49f82cc09d7",reference="ed59bace8d546bf7d01460773da7b39c8a7ddf591ccd931cce320dc27c408580"),"exact scope and source pins")
    need(len(s["files"])==1 and len(s["files"])==len(s["cases"]),"ordered trace receipts")
    a.out.mkdir(parents=True,exist_ok=False);chunks=[];stats=[]
    h=1./240
    for j,rec in enumerate(s["files"]):
        method="midpoint";need(rec["method"]==method and rec["report"]==method+".json" and rec["trace"]==method+".npz","exact receipt name")
        rp=a.run/rec["report"];tp=a.run/rec["trace"]
        need(sha(rp)==rec["report_sha256"] and sha(tp)==rec["trace_sha256"],"trace/report pin")
        r=json.loads(rp.read_bytes());n=r["completed"];need(type(n) is int and 0<=n<=2880 and r["rate_hz"]==240 and r["method"]==method and r["expected"]==2880 and len(r["rows"])==n and not r["physical_acceptance_claim"] and not r["native_claim"],"explicit prefix and scope")
        if not r["numerical_completed"]:need(j==len(s["files"])-1,"stop on refusal")
        with np.load(tp,allow_pickle=False) as z:
            exact={"positions","velocities","release_positions","release_velocities","rest_positions","steps","times"}
            if method=="midpoint":exact.add("midpoints")
            need(set(z.files)==exact or (not r["numerical_completed"] and set(z.files)==exact|{"refused_candidate_not_committed"}),"raw fields")
            P=z["positions"];V=z["velocities"];steps=z["steps"];times=z["times"];Q=z["midpoints"] if method=="midpoint" else None
            need(same(z["rest_positions"],X) and same(z["release_positions"],q0) and same(z["release_velocities"],v0),"release/rest bytes")
        need(P.shape==(n+1,405,3) and V.shape==P.shape and same(P[0],q0) and same(V[0],v0) and np.all(np.isfinite(P)) and np.all(np.isfinite(V)),"trace shape and start")
        need(P.dtype==V.dtype==np.dtype("<f8") and np.array_equal(steps,np.arange(n+1)) and np.array_equal(times,1.+np.arange(n+1)/240),"trace schedule")
        if Q is not None:need(Q.shape==(n,405,3) and Q.dtype==np.dtype("<f8"),"midpoint trace shape")
        for i in range(n+1):
            boundary(X,P[i],cap,noncap);need(np.all(V[i,cap,2]==0),"normal velocity")
            if i:
                dq=P[i]-P[i-1]
                if method=="midpoint":
                    need(same(V[i],2*dq/h-V[i-1]) and same(Q[i-1],P[i-1]+.5*dq),"represented midpoint identity")
                    boundary(X,Q[i-1],cap,noncap)
                else:need(same(V[i],dq/h),"represented BE identity")
                d=r["rows"][i-1];need(d["step"]==i and d["time_s"]==times[i] and d["stationarity_N"]<1e-6*700*R**2 and d["independent_residual_N"]<1e-6*700*R**2 and d["interior_no_bound_reaction"] and d["complementarity_J"]==0.,"reported committed gates")
                geometry_report(d)
                if method=="midpoint":geometry_report(d["midpoint_geometry"])
        for kind,A in [("endpoint",P)]+([("midpoint",Q)] if Q is not None else []):
            for first in range(0,len(A),1000):
                end=min(len(A),first+1000);out=a.out/f"{method}_{kind}_{first:04d}_{end-1:04d}.json"
                frames=[dict(label=f"{method}_{kind}_{i:04d}",positions=A[i].tolist()) for i in range(first,end)]
                out.write_text(json.dumps(frames,separators=(",",":"),allow_nan=False)+"\n")
                chunks.append(dict(method=method,kind=kind,first=first,last=end-1,count=end-first,frames=out.name,sha256=sha(out)))
        stats.append(dict(method=method,committed=n,endpoint_samples=n+1,midpoint_samples=n if Q is not None else 0,numerical_completed=r["numerical_completed"],failure=r["failure"]))
    dst=a.out/"export-manifest.json";dst.write_text(json.dumps(dict(scope="exact raw provenance and represented endpoint/midpoint no-contact checks; sampled geometry auditor still required",fixture_sha256=MESH_SHA,summary_sha256=a.summary_sha256,rates=stats,chunks=chunks,total_samples=sum(c["count"] for c in chunks),no_native_or_swept_claim=True),indent=2)+"\n");print(dst.read_text())
if __name__=="__main__":main()
