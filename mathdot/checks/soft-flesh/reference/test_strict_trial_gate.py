# Independent exact FEM control: gate does not advance state.
import numpy as np
from neutral_dynamic_reference import DynamicSpecimen
from strict_frame_gate import strict_trial_gate
d=DynamicSpecimen(2,.065,.2,1/60,method='bdf2')
s=d.s
bounds=[(0,None) if j%3==2 else (None,None) for j in range(d.x.size)]
for i in s.base:
    bounds[3*i+2]=(0,0)
    for j in range(2): bounds[3*i+j]=(s.p[i,j]-.5,s.p[i,j]+.5)
old=d.x.copy(); olddev=d.cprev.copy()
base=dict(d=d,pred=old,gravity=np.zeros(3),bounds=bounds,ids=[],weights=[],center=np.array([0.,-10.,.45]),axis=np.array([0.,0.,1.]),margin=1e-7)
rest=strict_trial_gate(trial=old.copy(),**base)
assert np.array_equal(d.x,old) and np.array_equal(d.cprev,olddev)
trial=old.copy(); i=int(np.argmax(trial[:,2])); trial[i,0]+=.01
bad=strict_trial_gate(trial=trial,**base)
assert np.array_equal(d.x,old) and np.array_equal(d.cprev,olddev)
assert rest['accept'] and not bad['accept']
print(rest,bad)
