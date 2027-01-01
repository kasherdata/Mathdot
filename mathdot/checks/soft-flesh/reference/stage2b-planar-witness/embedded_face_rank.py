"""Neutral aligned face: exact rank witness, finite precision and coupled hard plane."""
import json,math
import numpy as np
from numpy.polynomial.legendre import leggauss
RCOND=1e-12
def basis(P):
 x,y=np.asarray(P).T
 return np.array([(1-x)*(1-y),x*(1-y),(1-x)*y,x*y]).T

def disk(r,c):
 gp,gw=leggauss(3);rad=.5*r*(gp+1);rw=.5*r*gw*rad
 P=np.array([np.asarray(c)+rr*np.array([math.cos(t),math.sin(t)]) for rr in rad for t in np.arange(8)*math.pi/4])
 W=np.repeat(rw*math.pi/4,8)
 assert np.all((P>=0)&(P<=1))
 J=basis(P)
 # Four tensor-product points strictly inside disk certify full column
 # rank in exact arithmetic: det B=(2d)^4=r^4, d=r/2.
 d=r/2
 B=basis([(c[0]+i*d,c[1]+j*d) for j in (-1,1) for i in (-1,1)])
 # Normalize weights by exact disk area to expose conditioning independent of area.
 A=np.sqrt(W/(math.pi*r*r))[:,None]*J
 s=np.linalg.svd(A,compute_uv=False)
 S=J@J.T # uniform inverse masses factored out
 ss=np.linalg.svd(S,compute_uv=False)
 rank_A=int((s>s[0]*RCOND).sum())
 rank_S=int((ss>ss[0]*RCOND).sum())
 z=np.array([.001,-.002,.003,.004]); rhs=J@z
 via_S=z-J.T@(np.linalg.pinv(S,rcond=RCOND)@rhs)
 via_J=z-np.linalg.pinv(J,rcond=RCOND)@rhs
 # Exact direct nodal constraint simply z'=0; equivalent if full exact face rank.
 exact=np.zeros_like(z)
 # Arbitrary row targets cannot generally be satisfied; explicit inconsistent vector.
 u,_s,_v=np.linalg.svd(J,full_matrices=True); target=u[:,4]*.001
 target_fit=np.linalg.norm(J@np.linalg.pinv(J,rcond=RCOND)@target-target)
 # Centered orthogonal modes give analytical normalized Gram eigenvalues.
 analytic_cond=1.5/r**4 if c==(.5,.5) else None
 return dict(radius_over_h=r,center=c,exact_rank=4,exact_tensor_det=r**4,measured_tensor_det=float(np.linalg.det(B)),
  normalized_K_condition=float((s[0]/s[-1])**2),analytic_center_K_condition=analytic_cond,
  numerical_rank_weighted_J=rank_A,numerical_rank_normal_S=rank_S,
  direct_nodal_max_residual=float(np.max(abs(J@exact))),
  pseudoinverse_S_nodal_residual=float(np.max(abs(via_S))),pseudoinverse_S_row_residual=float(np.max(abs(J@via_S))),
  pseudoinverse_J_nodal_residual=float(np.max(abs(via_J))),
  incompatible_target_residual_l2=float(target_fit))

cases=[disk(r,c) for r in (.35,.1,.01,.001,.0001,.00001,.000001,.0000001) for c in ((.5,.5),(1.05*r,1.05*r),(1-1.05*r,.5))]
# Rank-deficient control: line y=0.5; nonzero nodal field cancels on line.
J=basis([(x,.5) for x in (.1,.3,.6,.9)])
z=np.array([1.,-1.,-1.,1.])*.001
assert np.linalg.matrix_rank(J)==2 and np.max(abs(J@z))<1e-18
print(json.dumps({'scope':'aligned neutral shared face; no cut-volume claim; normalized Gram conditions, no runtime','rcond':RCOND,
 'cases':cases,'rank_deficient_line':{'rank':int(np.linalg.matrix_rank(J)),'nonzero_nodal_field_m':z.tolist(),'max_line_violation_m':float(np.max(abs(J@z))) }},indent=2))
