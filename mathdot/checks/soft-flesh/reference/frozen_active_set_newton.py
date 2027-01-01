"""Ordinary local active-set Newton on a frozen neutral reference state."""
import json,sys
import numpy as np
from scipy.linalg import null_space
from neutral_dynamic_reference import DynamicSpecimen
from slanted_support_witness import cylinder,r,hc
from cylinder_contact_feature import cylinder_feature
from strict_frame_gate import strict_trial_gate

def newton_attempt(d,trial,pred,gravity,bounds,ids,weights,catalog_ids,catalog_weights,center,axis,margin,multipliers):
    # Uses actual derivatives and only the active, smooth contact rows. This
    # is an optimizer proposal, never an admission or topology change.
    x=trial.ravel().copy();lo=np.array([np.nan if b[0] is None else b[0] for b in bounds]);hi=np.array([np.nan if b[1] is None else b[1] for b in bounds])
    if len(multipliers)!=len(ids) or not np.isfinite(multipliers).all():return dict(accept=False,reason='multipliers_unavailable'),None
    def geometry(y):
        pts=np.einsum('nk,nkj->nj',weights,y.reshape(-1,3)[ids]);g,n,_=cylinder(pts,center,axis)
        J=np.zeros((len(ids),x.size));i=np.arange(len(ids))
        for k in range(4):
            for j in range(3):np.add.at(J,(i,ids[:,k]*3+j),weights[:,k]*n[:,j])
        return g-margin,J,pts
    phi,J,pts=geometry(x)
    active=np.flatnonzero(phi<=1e-7)
    mu=np.asarray(multipliers)[active]
    if not len(active) or np.any(mu<0) or not np.isfinite(np.r_[phi,J.ravel()]).all():return dict(accept=False,reason='invalid_active_set'),None
    for j in active:
        ft,n=cylinder_feature(pts[j],center,axis,r,hc)
        if n is None or ft!='side':return dict(accept=False,reason='unsupported_contact_feature'),None
    _,grad=d.objective(x.copy(),pred,gravity)
    gL=grad-J[active].T@mu
    fixed=np.isfinite(lo)&np.isfinite(hi)&(lo==hi)
    # A feasible near bound with outward Lagrangian gradient is an
    # optimizer seed candidate, not a widened active admission criterion.
    trylo=(~fixed)&np.isfinite(lo)&(x-lo>=0)&(x-lo<=1e-8)&(gL>0)
    tryhi=(~fixed)&np.isfinite(hi)&(hi-x>=0)&(hi-x<=1e-8)&(gL<0)
    x[trylo]=lo[trylo];x[tryhi]=hi[tryhi]
    lower=(~fixed)&np.isfinite(lo)&(abs(x-lo)<=1e-9)
    upper=(~fixed)&np.isfinite(hi)&(abs(x-hi)<=1e-9)
    x[lower]=lo[lower];x[upper]=hi[upper]
    free=np.flatnonzero(~(fixed|lower|upper))
    phi,J,pts=geometry(x); A=J[active][:,free]
    if not len(free) or np.linalg.matrix_rank(A)!=len(active):return dict(accept=False,reason='rank_deficient'),None
    for j in active:
        ft,n=cylinder_feature(pts[j],center,axis,r,hc)
        if n is None or ft!='side':return dict(accept=False,reason='unsupported_seed_contact'),None
    def laggrad(y):
        _,gr=d.objective(y.copy(),pred,gravity);_,jac,_=geometry(y)
        return (gr-jac[active].T@mu)[free]
    g=laggrad(x);H=np.zeros((len(free),len(free)));h=1e-5
    for i,k in enumerate(free):
        y=x.copy();z=x.copy();y[k]+=h;z[k]-=h
        H[:,i]=(laggrad(y)-laggrad(z))/(2*h)
    asym=float(np.max(abs(H-H.T)));H=(H+H.T)/2
    Z=null_space(A);eig=np.linalg.eigvalsh(Z.T@H@Z)
    if len(eig)==0 or not np.isfinite(eig).all() or eig.min()<=0:return dict(accept=False,reason='nonpositive_reduced_hessian'),None
    K=np.block([[H,-A.T],[A,np.zeros((len(active),len(active)))]])
    rhs=np.r_[-g,-phi[active]]
    try:sol=np.linalg.solve(K,rhs)
    except np.linalg.LinAlgError:return dict(accept=False,reason='linear_solve_failure'),None
    dx=np.zeros(x.size);dx[free]=sol[:len(free)]
    f0=d.objective(x.copy(),pred,gravity)[0]
    audit=dict(active=active.tolist(),active_bounds=int(np.count_nonzero(lower|upper)),fixed=int(np.count_nonzero(fixed)),free=len(free),snapped_lower=np.flatnonzero(trylo).tolist(),snapped_upper=np.flatnonzero(tryhi).tolist(),hessian_asym=asym,eig_min=float(eig.min()),eig_max=float(eig.max()),kkt_cond=float(np.linalg.cond(K)),linear_residual=float(np.max(abs(K@sol-rhs))),attempts=[])
    for alpha in (1.,.5,.25,.125):
        y=x+alpha*dx
        fy=d.objective(y.copy(),pred,gravity)[0]
        if np.any(np.isfinite(lo)&(y<lo)) or np.any(np.isfinite(hi)&(y>hi)):
            audit['attempts'].append(dict(alpha=alpha,reason='outside_actual_bounds'));continue
        if fy>f0+1e-14:
            audit['attempts'].append(dict(alpha=alpha,reason='objective_increase'));continue
        gate=strict_trial_gate(d,y.reshape(-1,3),pred,gravity,bounds,catalog_ids,catalog_weights,center,axis,margin)
        audit['attempts'].append(dict(alpha=alpha,gate=gate,objective=float(fy),objective_delta=float(fy-f0),max_step=float(np.max(abs(y-x)))))
        if gate['accept']:
            audit.update(accept=True,reason='strict_pass');return audit,y.reshape(-1,3).copy()
    audit.update(accept=False,reason='strict_refusal');return audit,None

if __name__=='__main__':
 with np.load(sys.argv[1],allow_pickle=False) as z:
    d=DynamicSpecimen(2,.065,.2,1/60,method='bdf2')
    for k in ('active_inertial','active_rate','active_c','active_slide'):setattr(d,k,z[k].copy())
    d.x=z['old'].copy();d.cprev=z['olddev'].copy()
    bounds=[(None if np.isnan(l) else float(l),None if np.isnan(h) else float(h)) for l,h in zip(z['lo'],z['hi'])]
    a,y=newton_attempt(d,z['trial'],z['pred'],z['gravity'],bounds,z['ids'],z['weights'],z['catalog_ids'],z['catalog_weights'],z['center'],z['axis'],float(z['margin']),z['optimizer_multipliers'])
    assert np.array_equal(d.x,z['old']) and np.array_equal(d.cprev,z['olddev'])
    if y is not None:
        a['candidate']=y.tolist()
        a['objective_delta_original']=float(d.objective(y.ravel(),z['pred'],z['gravity'])[0]-z['objective'])
    print(json.dumps(a,allow_nan=False,indent=2))
