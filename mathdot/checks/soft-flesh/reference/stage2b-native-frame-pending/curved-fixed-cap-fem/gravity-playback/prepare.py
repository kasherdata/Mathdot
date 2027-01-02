#!/usr/bin/env python3
"""Repackage the four exact N4 accepted CPU FEM gravity traces. No simulation."""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
PINS={"npz":"9eccfaf24b7373db3e032468b3c85d86c06ac8e25f97a33c03136f5e7ad9083e","fixture":"df1929a5fda06764ca6d08925e980d49ce97b2242d17bb4fb4786031f022a1bf","report":"5353d48cc98edcc77992e1df9dc7e6bd65b857a5316846b2eefdf8ad5fb808ae"}
CASES=("nh_lean","linear_lean","nh_inverted","linear_inverted")
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def need(ok,msg):
    if not ok: raise ValueError(msg)
def main():
    p=argparse.ArgumentParser()
    for k in ("npz","fixture","report","out"): p.add_argument(k,type=Path)
    a=p.parse_args()
    for k,h in PINS.items(): need(sha(getattr(a,k))==h,k+" SHA")
    d=np.load(a.npz,allow_pickle=False)
    m=json.loads(d["metadata_json_utf8"].tobytes())
    f=json.loads(a.fixture.read_text());r=json.loads(a.report.read_text())
    need(m["format"]=="cpu_fixed_cap_FEM_positions_v1" and m["dt"]==r["dt"]==1/60 and m["seconds"]==r["seconds"]==2 and m["mesh_sha256"]==r["mesh_sha256"]==PINS["fixture"],"source metadata")
    need(m["nodes"]==405 and m["tets"]==1536 and m["cap_nodes"]==81 and set(m["cases"])==set(CASES),"case metadata")
    rest=d["rest_positions"]
    need(np.array_equal(rest,np.array(f["v"])),"rest fixture")
    b=np.array(f["boundary"]);cap=np.array(f["cap"])
    need(b.shape==(512,3) and cap.shape==(81,) and b.min()>=0 and b.max()<405,"topology")
    a.out.mkdir(parents=True,exist_ok=True)
    out={"scope":"accepted CPU FEM positions, stock Godot playback only; not native Mathdot physics or real-time speed","source_sha256":PINS,"fps":60,"frames_per_case":120,"vertex_count":405,"face_count":512,"record_width":1217,"rest_positions":rest.tolist(),"boundary":b.tolist(),"cap":cap.tolist(),"cases":{}}
    for key in CASES:
        case=m["cases"][key];data=r["results"][key]
        x=d[key+"_positions"];steps=d[key+"_steps"];t=d[key+"_times"]
        expected_g=[9.81,0.,0.] if key.endswith("_lean") else [0.,0.,9.81]
        need(case["gravity_m_s2"]==expected_g and case["model"]==key.split("_")[0] and case["load"]==key.split("_")[1] and case["accepted"] and case["completed"]==120 and data["accepted"] and data["completed"]==120,"case acceptance/load")
        need(x.shape==(120,405,3) and np.isfinite(x).all() and np.array_equal(steps,np.arange(1,121)) and np.allclose(t,steps/60,rtol=0,atol=1e-15),"case samples")
        need(np.array_equal(x[:,cap,:],np.broadcast_to(rest[cap,:],(120,81,3))) and np.min(x[:,:,2])>=0,"fixed cap/support")
        # CPU local axes -> Godot world axes, proper rotation (not arbitrary deformation).
        # For tangential g=+x, source x=>world -Y, y=>world -Z, z=>world +X.
        # For inverted g=+z, source x=>world +X, y=>world +Z, z=>world -Y.
        R=np.array([[0,0,1],[-1,0,0],[0,-1,0]]) if key.endswith("_lean") else np.array([[1,0,0],[0,0,-1],[0,1,0]])
        need(np.linalg.det(R)==1 and np.array_equal(R.T@R,np.eye(3)) and np.array_equal(R@expected_g,[0,-9.81,0]),"rigid display orientation/gravity")
        # Stored untouched source coordinates. Rendering transform verified separately.
        rows=np.column_stack([steps,t,x.reshape(120,-1)]).astype("<f8")
        path=a.out/(key+".bin");path.write_bytes(rows.tobytes())
        need(np.array_equal(np.fromfile(path,dtype="<f8").reshape(rows.shape),rows),"f64 roundtrip")
        out["cases"][key]={"model":case["model"],"load":case["load"],"gravity_local_m_s2":expected_g,"source_to_world_rows":R.tolist(),"mount_normal_world":R[:,2].tolist(),"packed_sha256":sha(path),"max_f32_coordinate_error_m":float(np.abs(x-x.astype(np.float32).astype(np.float64)).max()),"source_max_displacement_m":data["max_displacement_m"],"source_max_volume_error":data["max_volume_error"]}
        print(key,"PASS",out["cases"][key]["packed_sha256"],out["cases"][key]["max_f32_coordinate_error_m"])
    (a.out/"trace.json").write_text(json.dumps(out,indent=2)+"\n")
if __name__=="__main__":main()
