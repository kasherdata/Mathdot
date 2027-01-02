"""Convert an exact diagnostic NPZ to the auditor's JSON; no simulation."""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser()
p.add_argument("base",type=Path)
p.add_argument("trace",type=Path)
p.add_argument("output",type=Path)
a=p.parse_args()
b=json.loads(a.base.read_text())
rest=np.array(b["v"],dtype=np.float64)
z=np.load(a.trace,allow_pickle=False)
m=json.loads(z["metadata_json_utf8"].tobytes())
assert hashlib.sha256(a.base.read_bytes()).hexdigest()==m["mesh_sha256"]
assert np.array_equal(rest,z["rest_positions"])
t=np.array(b["tets"]); cap=np.array(b["cap"])
D=np.linalg.det(rest[t[:,1:]]-rest[t[:,0,None]])
assert np.min(D)>0
f=[]
for k in ["nh_lean","nh_inverted","linear_lean","linear_inverted"]:
    x=z[k+"_positions"]; steps=z[k+"_steps"]; times=z[k+"_times"]
    assert x.shape==(120,405,3) and np.array_equal(steps,np.arange(1,121))
    assert np.array_equal(times,steps*m["dt"])
    assert np.all(x[:,cap,:]==rest[cap,:]) and np.all(x[:,:,2]>=0)
    J=np.linalg.det(x[:,t[:,1:]]-x[:,t[:,0,None]])/D
    V=(J@D)/D.sum()
    assert J.min()>.05 and np.max(abs(V-1))<=.03
    for i in range(len(x)):f.append({"label":f"{k}:{int(steps[i])}","positions":x[i].tolist()})
with a.output.open("x") as o:json.dump(f,o,separators=(",",":"),allow_nan=False)
