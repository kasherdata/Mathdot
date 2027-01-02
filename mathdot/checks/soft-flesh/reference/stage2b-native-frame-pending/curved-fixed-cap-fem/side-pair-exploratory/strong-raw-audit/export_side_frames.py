"""Validate exact side trace; output each right-pad position for exact geometry audit."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from fractions import Fraction
p=argparse.ArgumentParser()
p.add_argument('fixture',type=Path);p.add_argument('trace',type=Path);p.add_argument('output',type=Path)
a=p.parse_args()
b=json.loads(a.fixture.read_text());rest=np.asarray(b['v'],dtype=np.float64);cap=np.asarray(b['cap']);tets=np.asarray(b['tets']);faces=np.asarray(b['boundary']);z=np.load(a.trace,allow_pickle=False);m=json.loads(z['metadata_json_utf8'].tobytes());X=z['right_local_positions'];steps=z['steps'];times=z['times'];plates=z['plate_side_m'];center=m['right_local_center_world_x_m'];limits=m['cap_slip_per_axis_m']
assert hashlib.sha256(a.fixture.read_bytes()).hexdigest()==m['mesh_sha256'];assert np.array_equal(rest,z['rest_positions'])
assert X.shape==(len(steps),405,3) and np.array_equal(steps,np.arange(1,len(steps)+1)) and np.array_equal(times,steps*m['dt'])
assert np.all(np.isfinite(X)) and np.all(X[:,cap,2]==rest[None,cap,2])
assert np.max(np.abs(X[:,cap,:2]-rest[None,cap,:2]))<=limits
assert all(Fraction.from_float(float(p-center))==Fraction.from_float(float(p))-Fraction.from_float(center) for p in plates)
assert np.all(X[:,:,0]>=-center) and np.all(X[:,:,0]<=plates[:,None]-center) and np.all(X[:,:,2]>=0)
assert np.all(np.abs(X[:,:,1])<.125) and np.all(X[:,:,2]<.125) and np.all(np.abs(X[:,:,0]+center)<.25)
# Independent represented determinants and relative volume.
D=np.linalg.det(rest[tets[:,1:]]-rest[tets[:,0,None]])
J=np.linalg.det(X[:,tets[:,1:]]-X[:,tets[:,0,None]])/D
V=(J@D)/D.sum();assert J.min()>.05 and np.max(np.abs(V-1))<=.03
skin_edges=np.asarray(sorted({tuple(sorted((int(f[i]),int(f[(i+1)%3])))) for f in faces for i in range(3)}))
edge=np.linalg.norm(X[:,skin_edges[:,0]]-X[:,skin_edges[:,1]],axis=-1)/np.linalg.norm(rest[skin_edges[:,0]]-rest[skin_edges[:,1]],axis=-1)
tail=np.sort(edge,axis=1)[:,-int(np.ceil(edge.shape[1]*.05)):]
print(json.dumps(dict(frames=len(steps),minJ=float(J.min()),max_volume_error=float(np.max(np.abs(V-1))),skin_max=float(edge.max()),worst5_mean_max=float(np.mean(tail,axis=1).max()),worst5_count=tail.shape[1],skin_edge_count=edge.shape[1],skin_p95_max=float(np.percentile(edge,95,axis=1).max())),indent=2))
with a.output.open('x') as o:json.dump([dict(label=f"side:{i}",positions=x.tolist()) for i,x in zip(steps,X)],o,separators=(',',':'),allow_nan=False)
