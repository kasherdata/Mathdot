"""One frozen n3 frame42 ordinary minimum-norm restoration and SLSQP stationarity diagnostic.

No change to original strict gate, original physical model, or time history.
One constrained restoration run, then at most one constrained stationarity solve;
never advance a frame or alter tolerances. All original nodes/working/catalog
samples are retained with exact coefficient deduplication.
"""
import sys,json,math,numpy as np
from scipy.optimize import minimize
from neutral_dynamic_reference import DynamicSpecimen
from slanted_support_witness import cylinder
from strict_frame_gate import strict_trial_gate

def restore_attempt(d,trial,pred,gravity,bounds,ids,weights,catalog_ids,catalog_weights,center,axis,margin):
    x=trial.ravel().copy()
    lo=np.array([np.nan if b[0] is None else b[0] for b in bounds]);hi=np.array([np.nan if b[1] is None else b[1] for b in bounds])
    fixed=np.isfinite(lo)&np.isfinite(hi)&(lo==hi);free=np.flatnonzero(~fixed)
    report={'accept':False,'free':int(len(free)),'fixed':int(fixed.sum())}
    def stop(reason):return dict(report,reason=reason),None
    def gate(y):return strict_trial_gate(d,y.reshape(-1,3),pred,gravity,bounds,catalog_ids,catalog_weights,center,axis,margin)
    report['seed_gate']=gate(x)
    if report['seed_gate']['reason']!='sample_primal':return stop('not_original_sample_refusal')
    if not np.isfinite(x).all() or np.any(np.isfinite(lo)&(x<lo)) or np.any(np.isfinite(hi)&(x>hi)) or not len(free):return stop('invalid_original_box')
    # Same exact material-key construction as strict_frame_gate; union the original
    # working rows too. All retained geometry, not only three failed witnesses.
    keys={((j,1.),) for j in range(len(trial))}
    for ii,ww in ((ids,weights),(catalog_ids,catalog_weights)):
        for row,w in zip(ii,ww):
            key=tuple((int(j),math.fsum(float(q) for k,q in zip(row,w) if k==j))
                  for j in sorted(set(int(k) for k in row)) if any(k==j and q!=0 for k,q in zip(row,w)))
            keys.add(key)
    keys=sorted(keys)
    report['sample_count']=len(keys)
    def geometry(y):
        nodes=y.reshape(-1,3)
        pts=np.array([sum((q*nodes[j] for j,q in key),np.zeros(3)) for key in keys])
        g,n,_=cylinder(pts,center,axis)
        J=np.zeros((len(keys),x.size))
        for i,key in enumerate(keys):
            for j,q in key:J[i,3*j:3*j+3]+=q*n[i]
        if not np.isfinite(np.r_[g,J.ravel()]).all():raise ValueError('nonfinite contact geometry')
        return g-margin,J[:,free]
    def box(y):
        return bool(np.isfinite(y).all() and not np.any(np.isfinite(lo)&(y<lo)) and not np.any(np.isfinite(hi)&(y>hi)))
    # Solve true nonlinear minimum-norm correction to the exact original margin.
    # Scaling is an optimizer numerical conditioning choice only, not an altered
    # distance/margin or bypass. Original margin is 1e-7 and is the scale.
    scale=1e-7
    def expand(q,seed,scale):
        y=seed.copy();y[free]+=scale*q;return y
    def f(q):return .5*float(q@q),q.copy()
    def gap(q):return geometry(expand(q,x,scale))[0]/scale
    def jac(q):return geometry(expand(q,x,scale))[1]
    qbounds=[(None if np.isnan(lo[k]) else float((lo[k]-x[k])/scale),None if np.isnan(hi[k]) else float((hi[k]-x[k])/scale)) for k in free]
    initial_gap=geometry(x)[0]
    report['initial_buffered_min']=float(initial_gap.min());report['initial_violators']=int(np.count_nonzero(initial_gap< -1e-8))
    try:
        r=minimize(f,np.zeros(len(free)),jac=True,method='SLSQP',bounds=qbounds,
                   constraints=[{'type':'ineq','fun':gap,'jac':jac}],options={'maxiter':100,'ftol':1e-12})
    except (ValueError,RuntimeError,FloatingPointError,np.linalg.LinAlgError) as e:
        report['exception']=str(e);return stop('restoration_exception')
    y=expand(r.x,x,scale)
    if not box(y):return stop('restoration_outside_actual_box')
    restored=gate(y);gap_y=geometry(y)[0]
    report['restoration']={'success':bool(r.success),'message':str(r.message),'iterations':int(r.nit),
      'correction_inf':float(np.max(abs(y-x))),'correction_l2':float(np.linalg.norm(y-x)), 'norm_objective_scaled':float(r.fun),
      'min_buffered_gap_R':float(gap_y.min()),'gate':restored,'objective_delta':float(d.objective(y.copy(),pred,gravity)[0]-d.objective(x.copy(),pred,gravity)[0])}
    if restored['accept']:return dict(report,accept=True,reason='restoration_strict_pass'),y.reshape(-1,3).copy()
    if restored['reason']!='kkt_unresolved':
        return stop('restoration_not_physically_admissible')
    # Physically admissible provisional point, but not a frame. One ordinary
    # constrained SLSQP using the original objective, original coordinates and
    # exact original bounds, same established tighter retry settings.
    def expand_abs(v):
        u=y.copy();u[free]=v;return u
    def f2(v):
        ff,gg=d.objective(expand_abs(v),pred,gravity)
        if not np.isfinite(np.r_[ff,gg]).all():raise ValueError('nonfinite objective')
        return ff,gg[free]
    def gap2(v):return geometry(expand_abs(v))[0]
    def jac2(v):return geometry(expand_abs(v))[1]
    try:
        q=minimize(f2,y[free].copy(),jac=True,method='SLSQP',bounds=[bounds[k] for k in free],
                   constraints=[{'type':'ineq','fun':gap2,'jac':jac2}],options={'maxiter':500,'ftol':1e-12})
    except (ValueError,RuntimeError,FloatingPointError,np.linalg.LinAlgError) as e:
        report['exception']=str(e);return stop('stationarity_exception')
    u=expand_abs(q.x)
    if not box(u):return stop('stationarity_outside_actual_box')
    final=gate(u)
    report['stationarity']={'success':bool(q.success),'message':str(q.message),'iterations':int(q.nit),'gate':final,
        'max_step_from_restored':float(np.max(abs(u-y))),'objective_delta_original':float(d.objective(u.copy(),pred,gravity)[0]-d.objective(x.copy(),pred,gravity)[0])}
    if final['accept']:return dict(report,accept=True,reason='stationarity_strict_pass'),u.reshape(-1,3).copy()
    return stop('stationarity_strict_refusal')

if __name__=='__main__':
    with np.load(sys.argv[1],allow_pickle=False) as z:
        d=DynamicSpecimen(3,.065,.2,1/60,method='bdf2')
        for k in ('active_inertial','active_rate','active_c','active_slide'):setattr(d,k,z[k].copy())
        d.x=z['old'].copy();d.cprev=z['olddev'].copy()
        bounds=[(None if np.isnan(l) else float(l),None if np.isnan(h) else float(h)) for l,h in zip(z['lo'],z['hi'])]
        audit,y=restore_attempt(d,z['trial'],z['pred'],z['gravity'],bounds,z['ids'],z['weights'],z['catalog_ids'],z['catalog_weights'],z['center'],z['axis'],float(z['margin']))
        assert np.array_equal(d.x,z['old']) and np.array_equal(d.cprev,z['olddev'])
        assert audit['seed_gate']==json.loads(str(z['gate_json']))
        if y is not None:
            audit['candidate']=y.tolist()
            audit['final_gate']=strict_trial_gate(d,y,z['pred'],z['gravity'],bounds,z['catalog_ids'],z['catalog_weights'],z['center'],z['axis'],float(z['margin']))
            assert audit['final_gate']['accept']
        print(json.dumps(audit,allow_nan=False,indent=2))
