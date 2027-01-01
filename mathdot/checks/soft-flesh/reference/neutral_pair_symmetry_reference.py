#!/usr/bin/env python3
"""Frictionless mirror-symmetric static compression of two neutral specimens.

Exactly equal pads in a symmetric loading/geometry case only. Solve the left
specimen bounded by the outer moving platen and the medial symmetry plane,
mirror the state to obtain the identical partner. This is a conventional
symmetry boundary reference, not a general two-body collision solver.
All units, constitutive parameters, and base model match the neutral static
specimen. The initial half-radius slip assumption cannot reach half width;
report its geometric infeasibility, never silently relax it.
"""
from __future__ import annotations
import argparse
import json
import math
import numpy as np
from scipy.optimize import minimize
from neutral_static_reference import Specimen,contact_area,boundary_contact_diagnostic

def bounds_for(s,side,slip):
    # Left pad origin x=-1.08R. Outer left plate x=-side*R;
    # medial mirror plane x=0. Local limits therefore 1.08-side,1.08.
    low=1.08-side;high=1.08
    bounds=[(low,high) if i%3==0 else ((0.,None) if i%3==2 else (None,None)) for i in range(s.p.size)]
    infeasible=[]
    for i in s.base:
        bounds[3*i+2]=(0.,0.)
        bounds[3*i+1]=(s.p[i,1]-slip,s.p[i,1]+slip)
        a=max(low,s.p[i,0]-slip);b=min(high,s.p[i,0]+slip)
        if a>b:infeasible.append((int(i),float(a-b)))
        bounds[3*i]=(a,b)
    return bounds,infeasible


def run(n,radius,anchor,slip,strict=False):
    s=Specimen(n,radius,anchor,50)
    initial=2.08+.002/radius;target=1.04
    bounds,violations=bounds_for(s,target,slip)
    if violations:
        return {'status':'GEOMETRICALLY_INFEASIBLE','scope':'symmetric two neutral specimens, both contact planes',
                'n':n,'R_m':radius,'anchor':anchor,'slip_per_axis_R':slip,'target_half_width_R':target,
                'infeasible_base_nodes':len(violations),
                'min_unavoidable_violation_m':min(v[1] for v in violations)*radius,
                'max_unavoidable_violation_m':max(v[1] for v in violations)*radius,
                'required_outermost_base_slide_m':1.04*radius,
                'interpretation':'For these assumptions only; not a physical impossibility of another holder design.'}
    x=s.p.copy();res=None;records=[]
    gravity=np.zeros(3)
    for fraction in np.linspace(.0625,1.,16):
        side=initial+(target-initial)*fraction
        bounds,violations=bounds_for(s,side,slip);assert not violations
        res=minimize(s.objective,x.ravel(),args=(gravity,),jac=True,method='L-BFGS-B',bounds=bounds,
                     options={'maxiter':4000 if strict else 1800,'ftol':5e-14 if strict else 2e-11,
                              'gtol':1e-8 if strict else 1e-7,'maxls':40})
        x=res.x.reshape(-1,3);_,_,J=s.deformation(x)
        if np.min(J)<=.05:raise RuntimeError('invalid tetra crossed continuation')
        records.append({'fraction':float(fraction),'side_m':float(side*radius),
                        'min_J':float(J.min()),'volume_ratio':float(np.dot(s.vol,J)/s.rest_volume),
                        'optimizer_success':bool(res.success)})
    low=1.08-target;high=1.08
    result=s.result(x,gravity,0.,None,res.success,res.message,res.nit,bounds,True)
    # Ordinary exact symmetry assumption: no left/right overlap, the
    # medial constraint is a frictionless unilateral contact plane.
    # Both geometries are mirrored and carry identical interface data.
    left_global=x.copy();left_global[:,0]-=1.08
    result.update(status='STATIC_SYMMETRY_CANDIDATE',scope='equal neutral pad pair; frictionless mirror symmetry; not general contact',
                  n=n,R_m=radius,anchor=anchor,slip_per_axis_R=slip,
                  target_half_width_R=target,initial_free_extent_half_width_R=2.08,
                  initial_platen_half_width_R=initial,
                  median_clearance_m=max(0.,float(-left_global[:,0].max()))*2*radius,
                  max_penetration_outer_m=max(0.,float(low-x[:,0].min()))*radius,
                  max_penetration_medial_m=max(0.,float(x[:,0].max()-high))*radius,
                  extent_y_m=float(np.ptp(x[:,1])*radius),extent_z_m=float(np.ptp(x[:,2])*radius),
                  outer_plate_footprint_contains_all=bool(np.all(np.abs(x[:,1])<=2) and np.all(x[:,2]<=2) and np.all(x[:,2]>=0)),
                  medial_contact=[contact_area(x[:,[1,2,0]],s.dome,high,radius,h) for h in [.0005,.001,.002]],
                  outer_contact=[contact_area(x[:,[1,2,0]]*np.array([1,1,-1]),s.dome,-low,radius,h) for h in [.0005,.001,.002]],
                  path=records,strict=strict)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--n',type=int,choices=range(2,7),required=True)
    p.add_argument('--radius',type=float,choices=[.065,.10],default=.065)
    p.add_argument('--anchor',type=float,choices=[.2,8.],default=.2)
    p.add_argument('--slip',type=float,choices=[.5,1.25],required=True,
                   help='0.5 original assumption; 1.25 separate declared long-travel holder model')
    p.add_argument('--strict',action='store_true')
    a=p.parse_args()
    print(json.dumps(run(a.n,a.radius,a.anchor,a.slip,a.strict),allow_nan=False))

if __name__=='__main__':main()
