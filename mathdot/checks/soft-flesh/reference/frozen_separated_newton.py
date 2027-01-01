"""Ordinary box-limited Newton on a strictly separated frozen neutral reference.

Only zero near contacts and zero active nonfixed bounds admitted as an optimizer
starting point. No trajectory advancement or changes to the original strict gate.
"""
import json,sys,numpy as np
from neutral_dynamic_reference import DynamicSpecimen
from strict_frame_gate import strict_trial_gate
from frozen_bounded_active_set import fraction_to_boundary,exact_step

def separated_attempt(d,trial,pred,gravity,bounds,catalog_ids,catalog_weights,center,axis,margin):
    x=trial.ravel().copy()
    lo=np.array([np.nan if b[0] is None else b[0] for b in bounds]);hi=np.array([np.nan if b[1] is None else b[1] for b in bounds])
    fixed=np.isfinite(lo)&np.isfinite(hi)&(lo==hi);free=np.flatnonzero(~fixed)
    report={'accept':False,'attempts':[]}
    def stop(reason):return dict(report,reason=reason),None
    def gate(y):return strict_trial_gate(d,y.reshape(-1,3),pred,gravity,bounds,catalog_ids,catalog_weights,center,axis,margin)
    original=gate(x);report['seed_gate']=original
    if original['accept']:return dict(report,accept=True,reason='already_strict'),trial.copy()
    if original['reason']!='kkt_unresolved' or original['near_contacts']!=0 or original['active_bounds']!=0:return stop('not_separated_inactive_box')
    if not np.isfinite(x).all() or np.any(np.isfinite(lo)&(x<lo)) or np.any(np.isfinite(hi)&(x>hi)) or not len(free):return stop('invalid_exact_box')
    # Derivative-only probes of the smooth objective may cross actual bounds;
    # they are not admissible states. Require finite deformation with J>0.
    def grad(y):
        F,_,J=d.s.deformation(y.reshape(-1,3))
        if not np.isfinite(np.r_[F.ravel(),J.ravel()]).all() or np.min(J)<=0:raise ValueError('invalid derivative deformation')
        f,g=d.objective(y.copy(),pred,gravity)
        if not np.isfinite(np.r_[f,g]).all():raise ValueError('nonfinite derivative')
        return f,g[free]
    h=1e-5;H=np.zeros((len(free),len(free)))
    try:
        f0,g=grad(x)
        for i,k in enumerate(free):
            y=x.copy();z=x.copy();y[k]+=h;z[k]-=h
            H[:,i]=(grad(y)[1]-grad(z)[1])/(2*h)
    except (ValueError,FloatingPointError,np.linalg.LinAlgError):return stop('invalid_derivative_probe')
    asym=float(np.max(abs(H-H.T)));H=(H+H.T)/2
    if not np.isfinite(H).all():return stop('nonfinite_hessian')
    eig=np.linalg.eigvalsh(H)
    report.update(hessian_asym=asym,eig_min=float(eig.min()),eig_max=float(eig.max()),free=int(len(free)),fixed=int(np.count_nonzero(fixed)))
    if eig.min()<=0:return stop('nonpositive_hessian')
    try:p=np.zeros_like(x);p[free]=np.linalg.solve(H,-g)
    except np.linalg.LinAlgError:return stop('linear_solve_failure')
    if not np.isfinite(p).all():return stop('nonfinite_direction')
    cap,blockers=fraction_to_boundary(x,p,lo,hi)
    step_norm=float(np.max(abs(p)))
    alpha=min(cap,1e-3/step_norm if step_norm>0 else 1.)
    report.update(alpha_max=cap,blockers=blockers,step_inf=step_norm,linear_residual=float(np.max(abs(H@p[free]+g))),condition=float(eig.max()/eig.min()))
    if alpha==0:return stop('zero_step')
    for a in [alpha,alpha*.5,alpha*.25,alpha*.125]:
        y=exact_step(x,p,a,blockers if a==cap else [],lo,hi)
        rec={'alpha':float(a)};report['attempts'].append(rec)
        if y is None:rec['reason']='outside_exact_bounds';continue
        try:fy,_=grad(y)
        except (ValueError,FloatingPointError,np.linalg.LinAlgError):rec['reason']='invalid_objective';continue
        if fy>f0+1e-14:rec['reason']='objective_increase';continue
        gy=gate(y);rec.update(gate=gy,objective_delta=float(fy-f0),max_step=float(np.max(abs(y-x))))
        if gy['accept']:return dict(report,accept=True,reason='strict_pass'),y.reshape(-1,3).copy()
    return stop('strict_refusal')

if __name__=='__main__':
    with np.load(sys.argv[1],allow_pickle=False) as z:
        d=DynamicSpecimen(2,.065,.2,1/60,method='bdf2')
        for k in ('active_inertial','active_rate','active_c','active_slide'):setattr(d,k,z[k].copy())
        d.x=z['old'].copy();d.cprev=z['olddev'].copy()
        bounds=[(None if np.isnan(l) else float(l),None if np.isnan(h) else float(h)) for l,h in zip(z['lo'],z['hi'])]
        report,y=separated_attempt(d,z['trial'],z['pred'],z['gravity'],bounds,z['catalog_ids'],z['catalog_weights'],z['center'],z['axis'],float(z['margin']))
        assert np.array_equal(d.x,z['old']) and np.array_equal(d.cprev,z['olddev'])
        if y is not None:
            report['candidate']=y.tolist()
            report['objective_delta_original']=float(d.objective(y.ravel(),z['pred'],z['gravity'])[0]-z['objective'])
            report['final_gate']=strict_trial_gate(d,y,z['pred'],z['gravity'],bounds,z['catalog_ids'],z['catalog_weights'],z['center'],z['axis'],float(z['margin']))
            assert report['final_gate']['accept']
        print(json.dumps(report,allow_nan=False,indent=2))
