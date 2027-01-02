"""Pack audited neutral soft-pad reference into exact f64 LE arrays.
Raw bytes for engine test-only seed and first-step comparison; not a native result.
"""
import numpy as np,hashlib,json,sys
from pathlib import Path
D=Path(__file__).resolve().parent.parent;O=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def f64(x):return np.asarray(x,dtype="<f8").tobytes(order="C")
def h(x):return hashlib.sha256(x).hexdigest()
F=D/"fixture-4.json";T=D/"midpoint-candidate/pilot60/midpoint.npz";R=D/"midpoint-candidate/pilot60/midpoint.json"
assert sha(F)=="df1929a5fda06764ca6d08925e980d49ce97b2242d17bb4fb4786031f022a1bf"
assert sha(T)=="084bff9da09f482b333ba82dcddbfb9b50b269043add0d749aa5bb5afd74b2ed"
assert sha(R)=="1bd2d3970f6d79b94d7a58120c2158d96d4c90be6a2d961b651489a4afd33b8f"
with np.load(T,allow_pickle=False) as z:
    X=z["rest_positions"];q=z["positions"];v=z["velocities"];m=z["midpoints"]
    assert X.shape==(405,3) and q.shape==v.shape==(721,405,3) and m.shape==(720,405,3)
    assert all(a.dtype==np.dtype("<f8") and np.all(np.isfinite(a)) for a in (X,q,v,m))
    assert h(f64(q[0]))=="131dcc061341c2682cef108416b9f86a3382930dcf4cee2a9439dcdcef91b8b5"
    assert h(f64(v[0]))=="06d5fdfc2b047748e371138e84867e50c04df9ac94bb068ba66050ba17357e8c"
    assert np.array_equal(m[0],q[0]+.5*(q[1]-q[0]))
    inputs=[X,q[0],v[0]]; expected=[q[1],v[1],m[0]]
    names=["rest","q0","v0"]; enames=["q1","v1","qmid"]
    payload=b"".join(f64(a) for a in inputs); target=b"".join(f64(a) for a in expected)
    assert len(payload)==len(target)==29160
    # No header; packet layouts must be pinned out-of-band.
    for name,b in [("neutral-input-f64le.bin",payload),("neutral-firststep60-reference-f64le.bin",target)]:
        p=O/name;assert not p.exists();p.write_bytes(b)
    meta=dict(scope="test-only audited Python reference seed; no native or visual claim",fixture_sha256=sha(F),source_trace_sha256=sha(T),source_report_sha256=sha(R),rate_hz=60,source_t0=1.0,vertices=405,tets=1536,cap_nodes=81,boundary_faces=512,skin_nodes=258,
        input=dict(file="neutral-input-f64le.bin",bytes=len(payload),sha256=h(payload),format="concatenated row-major IEEE binary64 little-endian, no header",arrays=[dict(name=n,offset_bytes=i*9720,count=1215,sha256=h(f64(a))) for i,(n,a) in enumerate(zip(names,inputs))]),
        reference_first_step=dict(file="neutral-firststep60-reference-f64le.bin",bytes=len(target),sha256=h(target),format="concatenated row-major IEEE binary64 little-endian, no header",arrays=[dict(name=n,offset_bytes=i*9720,count=1215,sha256=h(f64(a))) for i,(n,a) in enumerate(zip(enames,expected))]),
        position_tolerance_not_predeclared_yet=True,human_asset=False)
    (O/"packet-manifest.json").write_text(json.dumps(meta,indent=2)+"\n");print(json.dumps(meta,indent=2))
