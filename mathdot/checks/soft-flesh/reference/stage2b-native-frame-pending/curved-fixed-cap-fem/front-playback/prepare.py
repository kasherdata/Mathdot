#!/usr/bin/env python3
"""Convert pinned, genuine CPU FEM trace into little-endian f64 playback, no motion synthesis."""
import argparse, hashlib, json
from pathlib import Path
import numpy as np

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def assert_need(ok,msg):
    if not ok: raise ValueError(msg)
PINS={
"npz":"345198fc6a761d5513aa8630ab92f9c6bf36f39abaf92f641fbeb58e50efd78a",
"result":"ed1e065284fd1f3f0ee82e3ba0f29a6dd8c8024105d31f19b1ef074d42bf9e7c",
"fixture":"df1929a5fda06764ca6d08925e980d49ce97b2242d17bb4fb4786031f022a1bf"}
def main():
    p=argparse.ArgumentParser()
    for t in ("npz","result","fixture","prior","output"): p.add_argument(t,type=Path)
    a=p.parse_args()
    for t,h in PINS.items(): assert_need(sha(getattr(a,t))==h,t+" unexpected digest")
    d=np.load(a.npz,allow_pickle=False); old=np.load(a.prior,allow_pickle=False)
    r=json.loads(a.result.read_text()); f=json.loads(a.fixture.read_text())
    x=d["positions"]; rest=d["rest_positions"]; b=np.array(f["boundary"],dtype=np.int64)
    times=d["times"]; steps=d["steps"]; plate=d["plate_bottom_z_m"]
    assert_need(r["mode"]=="cpu_fixed_cap_finite_front_plate_not_native" and r["accepted"] and r["completed"]==252 and x.shape==(252,405,3),"trace shape/result")
    assert_need(np.array_equal(rest,np.array(f["v"])) and np.array_equal(steps,np.arange(1,253)) and np.allclose(times,steps/60,atol=1e-15,rtol=0),"fixture/time identity")
    assert_need(len(old["positions"])==205 and all(np.array_equal(d[k][:205],old[k]) for k in ("positions","steps","times","plate_bottom_z_m")),"prior prefix differs")
    assert_need(b.shape==(512,3) and b.min()>=0 and b.max()<405,"boundary")
    assert_need(np.isfinite(x).all() and np.isfinite(plate).all() and np.array_equal(x[:,f["cap"],:],np.broadcast_to(rest[f["cap"],:],(252,81,3))),"finite, fixed cap")
    assert_need(np.max(x[:,:,2]-plate[:,None])<=1e-12,"wrong-side plate contact")
    assert_need(r["plate_xy_bounds_m"]==[[-.125,-.125],[.125,.125]] and r["plate_thickness_m"]==.02,"rigid plate dims")
    assert_need(all(v["step"]==i+1 and abs(v["time_s"]-times[i])<1e-14 and abs(v["plate_bottom_z_m"]-plate[i])<1e-14 for i,v in enumerate(r["records"])),"result timestamps")
    a.output.mkdir(parents=True,exist_ok=True)
    # Each record: original step int64 encoded as exact f64, exact time, plate, original positions.
    data=np.column_stack([steps,times,plate,x.reshape(252,-1)]).astype("<f8")
    path=a.output/"trace_f64.bin"; path.write_bytes(data.tobytes())
    decoded=np.fromfile(path,dtype="<f8").reshape(data.shape)
    assert_need(np.array_equal(decoded,data),"bit-exact f64 roundtrip")
    # Distinguish rendering roundoff from physical trace with explicit CPU estimate.
    f32_err=float(np.abs(x-x.astype(np.float32).astype(np.float64)).max())
    out=dict(scope="CPU FEM playback; no native solver or measured real-time FPS",sources=PINS,prior_sha256=sha(a.prior),prefix_count=205,frame_count=252,vertex_count=405,face_count=512,fps=60,record_width=1218,packed_sha256=sha(path),packed_bytes=path.stat().st_size,plate_xy_bounds_m=r["plate_xy_bounds_m"],plate_thickness_m=r["plate_thickness_m"],radius_m=r["radius_m"],rest_positions=rest.tolist(),boundary=b.tolist(),cap=f["cap"],max_expected_float32_coordinate_error_m=f32_err)
    (a.output/"trace.json").write_text(json.dumps(out,indent=2)+"\n")
    print("PLAYBACK_CONVERSION_PASS",out["frame_count"],out["packed_sha256"],"f32 max abs error",f32_err)
if __name__=="__main__":main()
