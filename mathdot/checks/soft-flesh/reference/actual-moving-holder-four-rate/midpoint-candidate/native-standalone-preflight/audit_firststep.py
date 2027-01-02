"""Independent native C++ first-step packet acceptance; sampled geometry separately."""
import numpy as np,json,hashlib,sys
from pathlib import Path
O=Path(__file__).resolve().parent;D=O.parent/"soft-holder-pilot-1030"
sys.path.insert(0,str(D/"midpoint-candidate"))
from release_export import boundary, same, need, sha, MESH_SHA
F=D/"fixture-4.json";I=D/"native-midpoint-seed/neutral-input-f64le.bin";R=D/"native-midpoint-seed/neutral-firststep60-reference-f64le.bin";A=O/"actual-firststep.bin"
assert sha(F)==MESH_SHA and sha(I)=="40b7224e236afc47de4464afef59d996d6114b9604c4466bc8eb99bc57446c80" and sha(R)=="e0d6de26574dee6c6cf4b4e7a9bfd85ea8f5389e56135dbcab342212dcb3e373"
assert sha(A)=="2903124d80b42fff79e31dcf983139ff4b466c0ed77b76d05fbd5d8daad61873"
def decode(p):
    b=p.read_bytes();assert len(b)==29160;return np.frombuffer(b,dtype="<f8").reshape(3,405,3)
X,q0,v0=decode(I);qr,vr,mr=decode(R);q,v,m=decode(A)
j=json.loads(F.read_bytes());assert same(X,np.array(j["v"],dtype="<f8"))
cap=np.array(j["cap"],dtype=np.int64);noncap=np.setdiff1d(np.arange(405),cap)
for state in (q0,q,m):boundary(X,state,cap,noncap)
assert np.all(v[cap,2]==0)
assert same(m,q0+.5*(q-q0))
res=dict(q_max_component_m=float(np.abs(q-qr).max()),v_max_component_m_s=float(np.abs(v-vr).max()),midpoint_max_component_m=float(np.abs(m-mr).max()),represented_velocity_max_difference_m_s=float(np.abs(v-(2*(q-q0)/(1./60)-v0)).max()))
assert res["q_max_component_m"]<=1e-6 and res["v_max_component_m_s"]<=.00012 and res["midpoint_max_component_m"]<=.5e-6
assert res["represented_velocity_max_difference_m_s"]<=1e-12
frames=[dict(label=n,positions=a.tolist()) for n,a in [("initial",q0),("native_endpoint1",q),("native_midpoint1",m)]]
p=O/"actual-firststep-frames.json";p.write_text(json.dumps(frames,separators=(",",":"),allow_nan=False)+"\n")
out=dict(scope="predeclared one-step native standalone empirical comparison, exact holder/cap and midpoint, not linked/render or continuous swept",input_sha256=sha(I),reference_sha256=sha(R),actual_sha256=sha(A),frames_sha256=sha(p),result="PASS",errors=res)
print(json.dumps(out,indent=2))
