"""Bounded frozen-state Newton candidate; original strict gate is sole admission.

Pinned predecessor: frozen_active_set_newton.py blob 4d645d494cb61c96b9298e3f49fb893bd2fca568.
Physical gate: strict_frame_gate.py blob 58bffd74138da88f610f5b0939ede3874ec31eaf.
No changes to original state, physical/contact geometry, thresholds or driver.
"""
import json, sys
import numpy as np
from scipy.linalg import null_space
from neutral_dynamic_reference import DynamicSpecimen
from slanted_support_witness import cylinder,r,hc
from cylinder_contact_feature import cylinder_feature
from strict_frame_gate import strict_trial_gate

def fraction_to_boundary(x,p,lo,hi):
    if not np.isfinite(np.r_[x,p]).all():raise ValueError('nonfinite')
    if (np.any(np.isfinite(lo)&(x<lo)) or np.any(np.isfinite(hi)&(x>hi))):raise ValueError('infeasible base')
    ratios=[]
    for k in range(len(x)):
        if p[k]>0 and np.isfinite(hi[k]):ratios.append((float((hi[k]-x[k])/p[k]),k,+1))
        if p[k]<0 and np.isfinite(lo[k]):ratios.append((float((lo[k]-x[k])/p[k]),k,-1))
    cap=min([1.]+[a for a,_,_ in ratios])
    if not np.isfinite(cap) or cap<0:raise ValueError('invalid cap')
    # Exact tie only. Other blockers must not be independently clipped.
    return cap,[(k,s) for a,k,s in ratios if a==cap]

def exact_step(x,p,alpha,blockers,lo,hi):
    y=x+alpha*p
    for k,s in blockers:y[k]=hi[k] if s>0 else lo[k]
    if not np.isfinite(y).all() or np.any(np.isfinite(lo)&(y<lo)) or np.any(np.isfinite(hi)&(y>hi)):return None
    return y

def bounded_attempt(d,trial,pred,gravity,bounds,ids,weights,catalog_ids,catalog_weights,center,axis,margin,multipliers):
    x=trial.ravel().copy();lo=np.array([np.nan if b[0] is None else b[0] for b in bounds]);hi=np.array([np.nan if b[1] is None else b[1] for b in bounds])
    audit={'accept':False,'iterations':[]}
    def stop(reason):return dict(audit,reason=reason),None
    if len(multipliers)!=len(ids) or not np.isfinite(multipliers).all():return stop('multipliers_unavailable')
    mu_all=np.asarray(multipliers).copy()
    def geometry(y):
        pts=np.einsum('nk,nkj->nj',weights,y.reshape(-1,3)[ids]);g,n,_=cylinder(pts,center,axis)
        J=np.zeros((len(ids),x.size));ii=np.arange(len(ids))
        for k in range(4):
            for j in range(3):np.add.at(J,(ii,ids[:,k]*3+j),weights[:,k]*n[:,j])
        return g-margin,J,pts
    def gate(y):return strict_trial_gate(d,y.reshape(-1,3),pred,gravity,bounds,catalog_ids,catalog_weights,center,axis,margin)
    def valid_provisional(g):return g['accept'] or g['reason']=='kkt_unresolved'
    phi,J,pts=geometry(x)
    act=np.flatnonzero(phi<=1e-7)
    if not len(act) or np.any(mu_all[act]<0):return stop('invalid_contact_set')
    _,grad=d.objective(x.copy(),pred,gravity)
    gL=grad-J[act].T@mu_all[act]
    fixed=np.isfinite(lo)&np.isfinite(hi)&(lo==hi)
    trylo=(~fixed)&np.isfinite(lo)&(x-lo>=0)&(x-lo<=1e-8)&(gL>0)
    tryhi=(~fixed)&np.isfinite(hi)&(hi-x>=0)&(hi-x<=1e-8)&(gL<0)
    x[trylo]=lo[trylo];x[tryhi]=hi[tryhi]
    lower=(~fixed)&np.isfinite(lo)&(abs(x-lo)<=1e-9)
    upper=(~fixed)&np.isfinite(hi)&(abs(x-hi)<=1e-9)
    x[lower]=lo[lower];x[upper]=hi[upper]
    if np.any(lower&upper):return stop('ambiguous_box')
    held={int(k):-1 for k in np.flatnonzero(lower)}
    held.update({int(k):1 for k in np.flatnonzero(upper)})
    if np.any(np.isfinite(lo)&(x<lo)) or np.any(np.isfinite(hi)&(x>hi)):return stop('seed_outside_exact_bounds')
    first_gate=gate(x);audit['seed_gate']=first_gate
    if not valid_provisional(first_gate):return stop('seed_physical_or_other_refusal')
    if first_gate['accept']:return dict(audit,accept=True,reason='strict_seed_pass'),x.reshape(-1,3).copy()
    # Local work only; a finite budget and trust radius are optimizer choices, not admission tolerances.
    trust=1e-3
    visited=set()
    for it in range(8):
        phi,J,pts=geometry(x)
        active=np.flatnonzero(phi<=1e-7);mu=mu_all[active]
        if not len(active) or np.any(mu<0) or not np.isfinite(np.r_[phi,J.ravel()]).all():return stop('invalid_active_set')
        for j in active:
            ft,n=cylinder_feature(pts[j],center,axis,r,hc)
            if n is None or ft!='side':return stop('unsupported_contact_feature')
        f0,gr=d.objective(x.copy(),pred,gravity)
        if not np.isfinite(np.r_[f0,gr]).all():return stop('nonfinite_objective')
        gl=gr-J[active].T@mu
        # Wrong dual sign on an exactly held bound: release the most violated, using
        # existing stationarity tolerance and deterministic index tie-breaking.
        release=sorted((s*gl[k],k) for k,s in held.items() if s*gl[k]>1e-6)
        row={'held':sorted(held.items()),'active':active.tolist(),'f0':float(f0),'attempts':[]}
        audit['iterations'].append(row)
        if release:
            _,k=release[-1];del held[k];row['released']=k
        fmask=~fixed.copy()
        for k in held:fmask[k]=False
        free=np.flatnonzero(fmask);A=J[active][:,free]
        if not len(free) or np.linalg.matrix_rank(A)!=len(active):return stop('rank_deficient')
        def laggrad(y):
            # Central differences probe the smooth mathematical extension; probes
            # are NOT admissible trial states and may cross a box bound. Verify
            # finite deformation and same smooth contact feature on either side.
            F,_,det=d.s.deformation(y.reshape(-1,3))
            if not np.isfinite(np.r_[F.ravel(),det.ravel()]).all() or np.min(det)<=0:
                raise ValueError('invalid derivative deformation')
            ff,gg=d.objective(y.copy(),pred,gravity);pp,jj,xyz=geometry(y)
            if not np.isfinite(np.r_[ff,gg,pp,jj.ravel()]).all():
                raise ValueError('nonfinite derivative probe')
            for j in active:
                feature,norm=cylinder_feature(xyz[j],center,axis,r,hc)
                if feature!='side' or norm is None or not np.isfinite(norm).all():
                    raise ValueError('nonsmooth derivative contact probe')
            return (gg-jj[active].T@mu)[free]
        g=gl[free];H=np.zeros((len(free),len(free)));h=1e-5
        for i,k in enumerate(free):
            y=x.copy();z=x.copy();y[k]+=h;z[k]-=h
            try:H[:,i]=(laggrad(y)-laggrad(z))/(2*h)
            except (ValueError,FloatingPointError,np.linalg.LinAlgError):return stop('invalid_derivative_probe')
        H=(H+H.T)/2;Z=null_space(A);eig=np.linalg.eigvalsh(Z.T@H@Z)
        if not len(eig) or not np.isfinite(eig).all() or eig.min()<=0:return stop('nonpositive_reduced_hessian')
        K=np.block([[H,-A.T],[A,np.zeros((len(active),len(active)))]])
        rhs=np.r_[-g,-phi[active]]
        try:sol=np.linalg.solve(K,rhs)
        except np.linalg.LinAlgError:return stop('linear_solve_failure')
        if not np.isfinite(sol).all():return stop('nonfinite_step')
        p=np.zeros_like(x);p[free]=sol[:len(free)];dm=sol[len(free):]
        cap,blockers=fraction_to_boundary(x,p,lo,hi)
        norm=float(np.max(abs(p)))
        alpha=min(cap,trust/norm if norm>0 else 1.)
        row.update(alpha_max=cap,blockers=blockers,step_inf=norm,kkt_cond=float(np.linalg.cond(K)),linear_residual=float(np.max(abs(K@sol-rhs))),eig_min=float(eig.min()))
        signature=(tuple(sorted(held.items())),tuple(active),x.tobytes())
        if signature in visited:return stop('active_set_cycle')
        visited.add(signature)
        if alpha==0 and blockers:
            for k,s in blockers:held[k]=s
            row['promoted_zero_step']=blockers;continue
        moved=False
        for a in [alpha,alpha*.5,alpha*.25,alpha*.125]:
            hit=blockers if a==cap else []
            y=exact_step(x,p,a,hit,lo,hi)
            rec={'alpha':float(a),'hits':hit};row['attempts'].append(rec)
            if y is None:rec['reason']='outside_exact_bounds';continue
            fy=d.objective(y.copy(),pred,gravity)[0]
            if not np.isfinite(fy) or fy>f0+1e-14:rec['reason']='objective_increase_or_nonfinite';continue
            gy=gate(y);rec.update(gate=gy,objective=float(fy),max_step=float(np.max(abs(y-x))))
            if gy['accept']:return dict(audit,accept=True,reason='strict_pass'),y.reshape(-1,3).copy()
            if not valid_provisional(gy):continue
            next_mu=mu+a*dm
            if not np.isfinite(next_mu).all() or np.any(next_mu<0):rec['reason']='invalid_provisional_contact_dual';continue
            if np.array_equal(y,x) and not hit:continue
            mu_all[:]=0;mu_all[active]=next_mu
            x=y;held.update({k:s for k,s in hit})
            moved=True;break
        if not moved:return stop('no_feasible_descent')
    return stop('iteration_limit')

if __name__=='__main__':
    with np.load(sys.argv[1],allow_pickle=False) as z:
        d=DynamicSpecimen(2,.065,.2,1/60,method='bdf2')
        for k in ('active_inertial','active_rate','active_c','active_slide'):setattr(d,k,z[k].copy())
        d.x=z['old'].copy();d.cprev=z['olddev'].copy()
        bounds=[(None if np.isnan(l) else float(l),None if np.isnan(h) else float(h)) for l,h in zip(z['lo'],z['hi'])]
        audit,y=bounded_attempt(d,z['trial'],z['pred'],z['gravity'],bounds,z['ids'],z['weights'],z['catalog_ids'],z['catalog_weights'],z['center'],z['axis'],float(z['margin']),z['optimizer_multipliers'])
        assert np.array_equal(d.x,z['old']) and np.array_equal(d.cprev,z['olddev'])
        if y is not None:
            audit['candidate']=y.tolist()
            audit['objective_delta_original']=float(d.objective(y.ravel(),z['pred'],z['gravity'])[0]-z['objective'])
            audit['final_gate']=strict_trial_gate(d,y,z['pred'],z['gravity'],bounds,z['catalog_ids'],z['catalog_weights'],z['center'],z['axis'],float(z['margin']))
            assert audit['final_gate']['accept']
        print(json.dumps(audit,allow_nan=False,indent=2))
