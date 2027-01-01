"""Offline neutral slab with embedded massless quadrature over a contained disk.
No clipped-volume elimination, no solver or general geometric claim.
"""
import json, math
import numpy as np
from numpy.polynomial.legendre import leggauss
rho=1000.; ks=35000.; floor=1e-9
def run(h,shift):
 # Solid actual slab [0,h]^2 x [0,h], translated in xy; each of eight
 # trilinear corner nodes has physical lump m=rho*h^3/8. Disk radius .35h
 # centered inside bottom face, only bottom four nodes carry positive values.
 r=.35*h; origin=np.asarray([*shift,0.]); center=origin+np.array([.5*h,.5*h,0.])
 nodes=np.array([[i*h,j*h,k*h] for k in range(2) for j in range(2) for i in range(2)])+origin
 mass=np.full(8,rho*h**3/8); assert min(mass)>floor
 p,w=leggauss(3); radii=.5*(p+1)*r; wr=.5*r*w*radii
 xy=[]; area=[]
 for rr,ww in zip(radii,wr):
  for phi in np.arange(8)*2*np.pi/8:
   xy.append(center+[rr*np.cos(phi),rr*np.sin(phi),0]);area.append(ww*2*np.pi/8)
 P=np.asarray(xy); W=np.asarray(area);UV=(P-origin)/h
 J=np.prod(np.where(np.array([[i,j,k] for k in range(2) for j in range(2) for i in range(2)])[None,:,:],UV[:,None,:],1-UV[:,None,:]),axis=2)
 assert np.min(J)>=0 and np.max(abs(J.sum(axis=1)-1))<2e-15
 assert np.max(abs(J@nodes-P))<2e-15
 assert np.max(abs(J[:,4:]))==0
 area_true=np.pi*r*r
 force_density=np.array([3.,7.,2.])
 f_q=W[:,None]*force_density; force=J.T@f_q
 torque=(np.cross(nodes-center,force)).sum(axis=0)
 # Nonuniform affine displacement, exact quadrature of quadratic on disk.
 a=np.array([.003,-.002,.001]); grad=np.array([[.1,.2,0],[-.2,.3,.1],[.4,-.1,.2]])
 u=a+(nodes-center)@grad.T
 Q=J@u
 analytic_energy=.5*ks*(area_true*(a@a)+np.pi*r**4/4*np.sum(grad[:,:2]**2))
 K=ks*J.T@(W[:,None]*J)
 energy=.5*np.sum(u*(K@u)); lump_energy=.5*np.sum(u*u*(ks*(J.T@W))[:,None])
 # Effective inverse mass normal operator. Exactly 4 independent columns,
 # 24 constraint samples overlap => 20 null directions.
 S=(J/mass)@J.T
 sv=np.linalg.svd(S,compute_uv=False); rank=int((sv>sv[0]*1e-12).sum())
 # One exact compatible normal projection; independent diagonal corrections don't solve
 # coupled overlapping constraints and can overshoot.
 z=np.array([.001,-.002,.003,.004,0,0,0,0])
 c=J@z
 multipliers=np.linalg.pinv(S,rcond=1e-12)@c
 exact=z-(J.T@multipliers)/mass
 independent=z-(J.T@(c/np.diag(S)))/mass
 jacobi_radius=max(abs(np.linalg.eigvals(np.eye(len(P))-S/np.diag(S)[:,None])))
 # If plane lies outside convex hull of retained regular nodes (all z>=h/2),
 # positivity+partition imply weighted z>=h/2; cannot reproduce zero plane.
 assert np.all((nodes[4:,2]-origin[2])>0)
 return {'h':h,'shift':shift,'physical_lump_kg':mass[0],'area_ref':area_true,'area_rel_error':W.sum()/area_true-1,
  'partition_max':float(np.max(abs(J.sum(axis=1)-1))),'affine_position_error_m':float(np.max(abs(J@nodes-P))),
  'force_sum_error_N':float(np.max(abs(force.sum(axis=0)-area_true*force_density))),
  'force_torque_error_Nm':float(np.max(abs(torque))),
  'area_moment_error_m3':float(np.max(abs(W@P-area_true*center))),
  'mass_sum_error_kg':float(mass.sum()-rho*h**3),
  'affine_energy_exact_J':analytic_energy,'consistent_energy_relative_error':energy/analytic_energy-1,
  'diagonal_spring_energy_relative_error':lump_energy/analytic_energy-1,
  'rows':len(P),'rank':rank,'nonnull_condition':float(sv[0]/sv[rank-1]),
  'max_before_normal_violation_m':float(np.max(abs(c))),
  'max_coupled_normal_violation_m':float(np.max(abs(J@exact))),
  'max_independent_normal_violation_m':float(np.max(abs(J@independent))),
  'undamped_jacobi_spectral_radius':float(jacobi_radius),
  'owner_control':'firm and other pad excluded; row has actual soft slab same-owner basis only',
  'outside_convex_hull_control_min_z_m':h}
if __name__=='__main__':
 cases=[run(h,s) for h in (.0252,.0126,.0084,.0063) for s in ((0.,0.),(.37*h,.21*h))]
 print(json.dumps({'scope':'neutral full rectangular slab, disk radius scales with cell; NOT fixed pad refinement or clipped curved geometry','cases':cases},indent=2))
