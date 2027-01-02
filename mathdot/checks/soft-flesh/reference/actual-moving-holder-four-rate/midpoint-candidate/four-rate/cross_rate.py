"""Independent common-time comparison for already-recorded same-state traces."""
import json,hashlib,sys
from pathlib import Path
import numpy as np
C=Path(__file__).resolve().parent;D=C.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def arrsha(x):return hashlib.sha256(np.asarray(x,dtype="<f8").tobytes()).hexdigest()
def need(a,b):
    if not bool(a):raise ValueError(b)
RATES=(20,30,60,120); METHODS=("be","midpoint")
QSHA="131dcc061341c2682cef108416b9f86a3382930dcf4cee2a9439dcdcef91b8b5"
VSHA="06d5fdfc2b047748e371138e84867e50c04df9ac94bb068ba66050ba17357e8c"
PINS=dict(wrapper="b8230c31a4d4c476adf3abf04156b3cd8c1e2355523c99618b1e0a9fc12a4ff0",
          midpoint="4aad933553f162d49358b09dbdb9353b20ab8b418b229d924cc77db4867d9270",
          controls="59839d2347d1282f7a17dde872904921a2b3ab505e7b98eb8983318efb189726",
          trace="7627f67d477d23551cd80b366891d48eb26df3ec3328ba8c95a0f35ede992dc1",
          fixture="df1929a5fda06764ca6d08925e980d49ce97b2242d17bb4fb4786031f022a1bf",
          side="98d1c016074088e0b453a4c1388fbba346ed11ce0f2d04f08069a49f82cc09d7",
          reference="ed59bace8d546bf7d01460773da7b39c8a7ddf591ccd931cce320dc27c408580")
DRIVERS={60:"12ee5c3853d37d3371b5d094c38369dc8845017fcf122ad7764f697e7dd12cd9",
         20:"c974244211183aa8597685ff133f906e8eb36232e2e1183e1c8583897f67a994",
         30:"c974244211183aa8597685ff133f906e8eb36232e2e1183e1c8583897f67a994",
         120:"c974244211183aa8597685ff133f906e8eb36232e2e1183e1c8583897f67a994"}
def metrics(d):
    n=np.linalg.norm(d,axis=-1)
    return dict(max=float(n.max()),rms=float(np.sqrt(np.mean(n*n))))
def main():
    need(sha(D/"fixture-4.json")==PINS["fixture"],"fixture SHA")
    m=json.loads((D/"fixture-4.json").read_bytes());X=np.array(m["v"],dtype="<f8");t=np.array(m["tets"],dtype=np.int64);b=np.unique(np.array(m["boundary"],dtype=np.int64));cap=np.array(m["cap"],dtype=np.int64)
    Dm=(X[t[:,1:]]-X[t[:,0,None]]).transpose(0,2,1);mass=np.zeros(len(X))
    np.add.at(mass,t.ravel(),np.repeat(np.linalg.det(Dm)/6*1000/4,4));weights=mass/mass.sum()
    raw={};reports={};sources=[];refusals=[]
    for hz in RATES:
        d=C/("pilot60" if hz==60 else f"rate{hz}"); sp=d/"summary.json";s=json.loads(sp.read_bytes())
        need(s["rate"]==hz and s["expected_each"]==12*hz and s["source_pins"]==PINS and s["driver_sha256"]==DRIVERS[hz] and s["release_q"]==QSHA and s["release_v"]==VSHA and s["accepted_work_order"] is False,"report identity")
        sources.append(dict(rate=hz,summary_sha256=sha(sp)))
        for rec in s["files"]:
            k=(rec["method"],hz);rp=d/rec["report"];tp=d/rec["trace"]
            need(sha(rp)==rec["report_sha256"] and sha(tp)==rec["trace_sha256"],"trace/report pin")
            r=json.loads(rp.read_bytes()); need(r["method"]==k[0] and r["rate_hz"]==hz and not r["native_claim"] and not r["physical_acceptance_claim"],"scope")
            if not r["numerical_completed"]:refusals.append(dict(method=k[0],rate=hz,completed=r["completed"],failure=r["failure"]));continue
            need(r["completed"]==12*hz,"complete trajectory")
            with np.load(tp,allow_pickle=False) as z:
                q=z["positions"];v=z["velocities"];times=z["times"]
                need(q.shape==(12*hz+1,405,3) and v.shape==q.shape and arrsha(q[0])==QSHA and arrsha(v[0])==VSHA and np.array_equal(times,1.+np.arange(len(q))/hz),"exact start and schedule")
                take=np.arange(121)*(hz//10)
                need(np.allclose(times[take],1.+np.arange(121)/10,rtol=0,atol=1e-15),"common physical times")
                raw[k]=(q[take].copy(),v[take].copy())
            w=r["signed_work_sums_J"];wabs=r["absolute_work_sums_J"];loss=-w["stored_change_J"]
            reports[k]=dict(settling=r["settling_after_release_s"],settling_status=r["settling_status"],physical_loss_J=w["interface_physical_work_J"]+w["material_nominal_work_J"],stored_loss_J=loss,physical_share=(w["interface_physical_work_J"]+w["material_nominal_work_J"])/loss if loss>0 else None,
              signed_NH_J=w["NH_endpoint_remainder_J"],absolute_NH_J=wabs["NH_endpoint_remainder_J"],arithmetic_cap_inertia_J=w["cap_endpoint_remainder_J"]+w["inertia_endpoint_remainder_J"],
              max_residual_N=r["max_residual_N"],min_J=r["min_J"],max_skin_edge=r["max_skin_edge"],volume_error=r["max_volume_error"],terminal_speed_m_s=r["terminal_speed_m_s"])
    out=dict(scope="same-state sampled comparison relative120Hz within each method; not converged reference, no native/physical/visual acceptance",sources=sources,refusals=refusals,methods={})
    for method in METHODS:
        d={}; ref=raw.get((method,120))
        for hz in RATES:
            k=(method,hz)
            if k not in raw:continue
            q,v=raw[k];p=dict(reports[k])
            if ref is not None:
                dq=q-ref[0];dv=v-ref[1]
                p["q_all_m"]=metrics(dq);p["q_boundary_m"]=metrics(dq[:,b]);p["q_cap_m"]=metrics(dq[:,cap])
                p["q_com_m"]=metrics(np.einsum("i,tij->tj",weights,dq))
                p["v_all_m_s"]=metrics(dv);p["v_com_m_s"]=metrics(np.einsum("i,tij->tj",weights,dv))
            d[str(hz)]=p
        out["methods"][method]=d
    print(json.dumps(out,indent=2,allow_nan=False))
if __name__=="__main__":main()
