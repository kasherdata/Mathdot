#!/usr/bin/env python3
"""Exact source repack for the mirrored sliding-cap CPU FEM side pair."""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
PINS={"strong":"1c40767b5aaf6480426c6cc6c06dba570e74a4e09a26bd0de6453446fc9751b9","weak":"a8260c14a9ae426a555c82c033dc3e665a898b11fa34fd83533a85d3e6152d66","fixture":"df1929a5fda06764ca6d08925e980d49ce97b2242d17bb4fb4786031f022a1bf"}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def main():
    p=argparse.ArgumentParser()
    for k in ("strong","weak","fixture","out"):p.add_argument(k,type=Path)
    a=p.parse_args()
    for k,h in PINS.items():need(sha(getattr(a,k))==h,k+" SHA")
    f=json.loads(a.fixture.read_text());rest=np.array(f["v"]);cap=np.array(f["cap"]);b=np.array(f["boundary"])
    need(rest.shape==(405,3) and cap.shape==(81,) and b.shape==(512,3),"fixture")
    s=np.load(a.strong,allow_pickle=False);w=np.load(a.weak,allow_pickle=False)
    need(all(np.array_equal(s[k],w[k][:252]) for k in ("steps","times","plate_side_m")),"matched press/release schedule")
    a.out.mkdir(parents=True,exist_ok=True)
    out=dict(scope="CPU FEM mirrored side-pair playback, symmetry-only; not native engine physics or real-time speed",source_sha256=PINS,fps=60,vertex_count=405,face_count=512,record_width=1218,rest_positions=rest.tolist(),cap=cap.tolist(),boundary=b.tolist(),cases={})
    for key,d,count,anchor in (("strong",s,252,8.),("weak",w,960,.2)):
        m=json.loads(d["metadata_json_utf8"].tobytes());x=d["right_local_positions"];steps=d["steps"];times=d["times"];side=d["plate_side_m"]
        need(m["format"]=="cpu_mirrored_pair_sliding_cap_positions_v1" and m["mode"]=="cpu_mirrored_pair_sliding_cap_side_press_exploratory_not_native" and m["accepted"] and m["completed"]==count and m["anchor"]==anchor and m["mesh_sha256"]==PINS["fixture"] and m["dt"]==1/60,"source metadata")
        need(np.array_equal(rest,d["rest_positions"]) and x.shape==(count,405,3) and np.isfinite(x).all() and np.array_equal(steps,np.arange(1,count+1)) and np.allclose(times,steps/60,atol=2e-15,rtol=0),"source samples")
        C=m["right_local_center_world_x_m"];R=m["radius_m"]
        need(C==1.08*R and m["cap_slip_per_axis_m"]==1.1*R and m["plate_y_bounds_m"]==[-.125,.125] and m["plate_z_bounds_m"]==[0.,.125] and m["plate_thickness_m"]==.02 and m["holder_xy_bounds_m"]==[-.25,.25],"source constraints")
        world=x.copy();world[:,:,0]+=C
        need(np.min(world[:,:,0])>=-1e-14 and np.max(world[:,:,0]-side[:,None])<=1e-14 and np.max(abs(world[:,:,1]))<=.125 and np.min(world[:,:,2])>=0 and np.max(world[:,:,2])<=.125 and np.all(x[:,cap,2]==0),"finite plate/holder/medial constraints")
        need(np.max(abs(x[:,cap,:2]-rest[cap,:2]))<=1.1*R+1e-14,"per-axis slide")
        # Keep exact source coordinates. Convert/transposition only at display.
        rows=np.column_stack([steps,times,side,x.reshape(count,-1)]).astype("<f8")
        path=a.out/(key+".bin");path.write_bytes(rows.tobytes())
        need(np.array_equal(np.fromfile(path,dtype="<f8").reshape(rows.shape),rows),"packed exact")
        # Reduce only metadata, do not alter raw positions.
        diag=m["per_frame_diagnostics"]
        need(len(diag)==count and all(v["step"]==i+1 for i,v in enumerate(diag)),"diagnostics sequence")
        out["cases"][key]=dict(anchor=anchor,source_frame_count=count,packed_sha256=sha(path),center_m=C,radius_m=R,cap_slip_per_axis_m=m["cap_slip_per_axis_m"],plate_thickness_m=.02,plate_y_bounds_m=m["plate_y_bounds_m"],plate_z_bounds_m=m["plate_z_bounds_m"],holder_xy_bounds_m=m["holder_xy_bounds_m"],strict_skin_edge_max_gate=m["strict_skin_edge_max_gate"],max_skin_edge=m["max_skin_edge"],final_speed_m_s=m["final_speed_m_s"],settled_after_release_s=m["rest_after_release_s"],frame_skin_edge_max=[v["skin_edge_max"] for v in diag],frame_speed_m_s=[v["max_speed_m_s"] for v in diag])
        print(key,"PASS",count,sha(path),"skin incl cap gate",m["strict_skin_edge_max_gate"])
    (a.out/"trace.json").write_text(json.dumps(out,indent=2)+"\n")
if __name__=="__main__":main()
