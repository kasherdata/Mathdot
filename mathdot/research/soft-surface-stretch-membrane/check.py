"""Ordinary slack/taut membrane and edge-sampling controls; synthetic, not FEM.
No physical parameter calibration or design promotion. All lengths normalized.
"""
import math,json
def rot(a):
 c,s=math.cos(a),math.sin(a);return ((c,-s),(s,c))
def transpose(a):return tuple(zip(*a))
def mul(a,b):return tuple(tuple(sum(a[i][k]*b[k][j] for k in range(2)) for j in range(2)) for i in range(2))
def apply(a,v):return tuple(sum(a[i][k]*v[k] for k in range(2)) for i in range(2))
def norm(v):return math.hypot(*v)
def principal(F):
 C=mul(transpose(F),F);a,b=C[0];d=C[1][1]
 t=(a+d)/2;r=math.hypot((a-d)/2,b)
 return (math.sqrt(max(0,t+r)),math.sqrt(max(0,t-r)))
def energy(F,s):
 # E_s=1 N/m normalized, per reference area; no physical calibration.
 # s = prescribed natural length/reference length, identical directions.
 return .5*sum(max(x/s-1.,0.)**2 for x in principal(F))
def grad_diagonal(a,b,s):
 # dW/d principal stretch; unit E_s.
 return max(a/s-1,0)/s,max(b/s-1,0)/s
def edge_ratios(F,angles):
 return [norm(apply(F,(math.cos(a),math.sin(a)))) for a in angles]
A=((1.6,0.),(0.,.85));out=[]
# Equilateral triangle edge families rotated relative to fixed strain, not
# physical reorientation of constitutive anisotropy.
for angle in [0.,15.,30.,45.,60.,75.,90.]:
 rays=[math.radians(angle+i*60) for i in range(3)]
 e=edge_ratios(A,rays)
 out.append(dict(angle_deg=angle,edge_ratios=e,max_edge=max(e),edge_gate=max(e)<=1.4,
    true_principal_max=principal(A)[0],actual_all_direction_gate=principal(A)[0]<=1.4,
    mean_edge_energy_unit=.5*sum(max(x-1,0.)**2 for x in e)/3,
    membrane_energy_unit=energy(A,1.)))
# Construct explicit directional false pass: principal 1.45, direction midway
# between tested edge axes; this passes every sampled edge, but not all surface directions.
B=((1.45,0.),(0.,.75));b=edge_ratios(B,[math.pi/6+i*math.pi/3 for i in range(3)])
assert max(b)<1.4<principal(B)[0]
# Rigid observer rotation and material coordinate rotation leave the isotropic
# spectral energy unchanged. Finite-difference derivative of diagonal stretch.
fd=[]
for s in [1.,1.1]:
 for a,b0 in [(.8,.9),(1.05,.8),(1.2,1.15),(1.4,.85),(1.6,.85)]:
  F=((a,0.),(0.,b0));g=grad_diagonal(a,b0,s);h=1e-6
  deriv=((energy(((a+h,0.),(0.,b0)),s)-energy(((a-h,0.),(0.,b0)),s))/(2*h),
         (energy(((a,0.),(0.,b0+h)),s)-energy(((a,0.),(0.,b0-h)),s))/(2*h))
  err=max(abs(deriv[i]-g[i]) for i in range(2))
  inv=max(abs(energy(mul(rot(j*.123),mul(F,rot(j*.071))),s)-energy(F,s)) for j in range(21))
  assert err<2e-9 and inv<1e-12
  fd.append(dict(s=s,lambda1=a,lambda2=b0,W_unit=energy(F,s),gradient_unit=g,fd_error=err,rot_error=inv))
# Two equal natural-length segments, imposed total extension e. Normalized
# cap stiffness=1, skin stiffness ratios fixed before evaluation; illustrates
# redistribution, not an actual pad or a proposal for calibrated stiffness.
series=[]
for e in [.6,.9]:
 for ratio in [.25,1.,4.]:
  dcap=e*ratio/(1.+ratio);dskin=e/(1.+ratio)
  series.append(dict(total_extension=e,k_skin_over_k_cap=ratio,cap_stretch=1.+dcap,visible_stretch=1.+dskin,
    visible_gate=1.+dskin<1.4,all_gate=max(1.+dcap,1.+dskin)<1.4,
    minimum_possible_max_segment_stretch=1.+e/2.,
    objective_unit=.5*(dcap*dcap+ratio*dskin*dskin)))
print(json.dumps(dict(scope=__doc__,edge_orientation_cases=out,edge_false_pass=dict(edge_ratios=b,principal_max=principal(B)[0]),
 membrane_controls=fd,series=series),indent=2,allow_nan=False))
