from strict_frame_gate import strict_frame_gate
import json

def control(p=(.42+1e-7,0.,0.),g=(1.,0.,0.),margin=1e-7,**kw):
    args=dict(flat=p,objective=0.,g=g,J=[1.],volume_ratio=1.,bounds=[(None,None)]*3,
              ids=[],weights=[],center=[0.,0.,0.],axis=[0.,0.,1.],margin=margin,
              violating_tets=0,uncertain_tets=0,witness_gap_R=0.,possible_self_contacts=0)
    args.update(kw)
    return strict_frame_gate(**args)

cases=[
('smooth_side',control(),True),
('smooth_cap',control((0.,0.,1.+1e-7),(0.,0.,1.)),True),
('rim_singular',control((.42,0.,1.),(1.,0.,0.),0.),False),
('near_rim_smooth_but_refused',control((.42+8e-8,0.,1.+6e-8),(.8,0.,.6)),False),
('far_rim_inactive',control((.42+3e-5,0.,1.+4e-5),(0.,0.,0.)),True),
('physical_ok_buffered_fail',control((.42+5e-8,0.,0.)),False),
('bad_tet',control(violating_tets=1),False),
('uncertain_tet',control(uncertain_tets=1),False),
('self_contact_uncertain',control(possible_self_contacts=1),False),
('nominal_success_nonstationary',control(g=(-1.,0.,0.)),False),
('near_active_cap',control((.42+1.99e-7,0.,0.)),False),
('nonfinite_J',control(J=[float('nan')]),False),
('nonfinite_gradient',control(g=(float('inf'),0.,0.)),False),
('nonfinite_volume',control(volume_ratio=float('nan')),False),
('volume_fail',control(volume_ratio=1.04),False),
('box_fail',control(bounds=[(.43,None),(None,None),(None,None)]),False),
('active_lower',control((2.,0.,0.),(1.,0.,0.),bounds=[(2.,None),(None,None),(None,None)]),True),
('active_upper',control((2.,0.,0.),(-1.,0.,0.),bounds=[(None,2.),(None,None),(None,None)]),True),
('all_fixed',control((2.,0.,0.),(-1.,2.,3.),bounds=[(2.,2.),(0.,0.),(0.,0.)]),True),
('duplicate_cannot_split_cap',control((.42+1.99e-7,0.,0.),ids=[[0,0,0,0]]*10,weights=[[1.,0.,0.,0.]]*10),False)
]
for name,out,expect in cases:
    assert out['accept']==expect,(name,out)
assert cases[-1][1]['sample_count']==1
print(json.dumps({name:out for name,out,_ in cases},allow_nan=False))

# Five additional controls, including fabricated solver-success records.
import strict_frame_gate as m
import types
import numpy as np
assert control(flat=(.42+1e-7,0.,0.,.42-1e-4,0.,0.),g=(1.,0.,0.,0.,0.,0.),bounds=[(None,None)]*6,ids=[[0,0,0,0]],weights=[[1.,0.,0.,0.]])['reason']=='sample_primal'
assert control(ids=[[0,0,0,0]],weights=[[1.1,-.1,0.,0.]])['reason']=='invalid_material_samples'
assert control(J=[.04])['reason']=='element_or_volume'
original=m.linprog
try:
    m.linprog=lambda *a,**k: types.SimpleNamespace(success=True,x=np.array([float('nan'),0.]))
    assert control()['reason']=='lp_unresolved'
    m.linprog=lambda *a,**k: types.SimpleNamespace(success=True,x=np.array([0.,0.]))
    assert control()['reason']=='kkt_unresolved'
finally:
    m.linprog=original
print('five extra controls passed')
