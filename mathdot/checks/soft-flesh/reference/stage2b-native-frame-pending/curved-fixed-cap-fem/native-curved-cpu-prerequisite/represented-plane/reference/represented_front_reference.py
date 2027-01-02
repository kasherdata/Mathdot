"""Run the unchanged stable finite front reference on measured Godot f32 box planes.
Only plate-height/time table and physically represented thickness are replaced; no solver change.
"""
import argparse,hashlib,importlib.util,json
from pathlib import Path
import numpy as np
from fractions import Fraction
BASE_SHA='2636034cc0da229b100be3114ed0833aa476b24c96f9ed5b9b8f0115bb3a5812'
SCHED_SHA='b3d8545a8adc0e452b30bf1820e6462074f1f2e48749ed5b7a166224796d86b5'
MESH_SHA='df1929a5fda06764ca6d08925e980d49ce97b2242d17bb4fb4786031f022a1bf'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
p=argparse.ArgumentParser();p.add_argument('stable_front',type=Path);p.add_argument('prior',type=Path);p.add_argument('fixture',type=Path);p.add_argument('schedule',type=Path);p.add_argument('--trace-out',type=Path,required=True);p.add_argument('--steps',type=int,default=252);a=p.parse_args()
assert sha(a.stable_front)==BASE_SHA and sha(a.schedule)==SCHED_SHA and sha(a.fixture)==MESH_SHA and not a.trace_out.exists() and 1<=a.steps<=252
d=json.loads(a.schedule.read_text());rows=d['rows'];assert len(rows)==252 and d['fixture_sha256']==MESH_SHA
planes=[];halves=[];dt=1/60
for i,r in enumerate(rows):
 assert r['step']==i+1 and abs(r['time_s']-(i+1)*dt)<1e-14
 c,h=r['actual_body_center_z_m'],r['actual_server_half_extent_z_m'];pl=r['exact_difference_of_represented_components_m']
 assert float(np.float32(c))==c and float(np.float32(h))==h
 assert Fraction.from_float(c)-Fraction.from_float(h)==Fraction.from_float(pl)
 assert abs(pl-r['nominal_bottom_m'])<4e-9
 planes.append(pl);halves.append(h)
assert all(x==halves[0] for x in halves)
spec=importlib.util.spec_from_file_location('stable_front_exact',a.stable_front);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def measured_plate(t):
 i=round(t/dt)-1
 assert 0<=i<len(planes) and t==(i+1)*dt
 return planes[i]
m.plate_height=measured_plate;m.THICKNESS=2*halves[0]
trace={};r=m.run(a.prior,a.fixture,dt,a.steps*dt,trace,True)
r['mode']='cpu_fixed_cap_measured_Godot_f32_box_plane_reference_not_native'
r['represented_plane_schedule_sha256']=SCHED_SHA;r['stable_front_source_sha256']=BASE_SHA;r['represented_plane_scope']='exact binary64 center minus represented server half extent, not f32 transformed corner'
assert trace['plate_bottom_z_m']==planes[:r['completed']]
with a.trace_out.open('xb') as out:m.write_trace(out,r,trace)
print(json.dumps(r,indent=2))
