"""Neutral optimizer-only exact-bound controls; no mesh or engine."""
import numpy as np
from frozen_bounded_active_set import fraction_to_boundary,exact_step
x=np.array([.2,.2,.6]);t=np.array([.8,.5,-.3]);lo=np.zeros(3);hi=np.array([.23,1.,1.]);p=t-x
f=lambda u:.5*float((u-t)@(u-t))
assert all(exact_step(x,p,a,[],lo,hi) is None for a in (1,.5,.25,.125))
a,b=fraction_to_boundary(x,p,lo,hi);assert abs(a-.05)<1e-15 and b==[(0,1)]
x1=exact_step(x,p,a,b,lo,hi);assert abs(x1.sum()-1)<1e-15 and f(x1)<f(x)
p2=np.array([0.,.785-x1[1],-.015-x1[2]])
a,b=fraction_to_boundary(x1,p2,lo,hi);assert b==[(2,-1)]
x2=exact_step(x1,p2,a,b,lo,hi);assert abs(x2.sum()-1)<1e-15 and f(x2)<f(x1)
assert np.max(abs(x2-t-.27+np.array([.84,0,-.03])))<1e-15
assert abs(np.clip(x+.125*p,lo,hi).sum()-1)>.04
a,b=fraction_to_boundary(x2,np.array([1.,0.,0.]),lo,hi);assert a==0 and b==[(0,1)]
a,b=fraction_to_boundary(np.array([.5,.5]),np.array([1.,-1.]),np.zeros(2),np.ones(2));assert a==.5 and b==[(0,1),(1,-1)]
assert np.array_equal(exact_step(np.array([.5,.5]),np.array([1.,-1.]),a,b,np.zeros(2),np.ones(2)),[1.,0.])
try:fraction_to_boundary(np.array([-1e-12]),np.ones(1),np.zeros(1),np.ones(1))
except ValueError:pass
else:raise AssertionError('infeasible seed accepted')
print('neutral controls PASS: caps, simultaneous blockers, zero blocker, exact KKT, clipped equality counterexample, infeasible refusal')
