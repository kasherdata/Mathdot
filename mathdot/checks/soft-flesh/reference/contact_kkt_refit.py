"""Independent diagnostic optimal multiplier refit at a fixed candidate state.
No change to geometry, energy, primal threshold or integration. Numerical LP,
not exact proof or permission to admit a nonstationary state.
"""
import numpy as np
from scipy.optimize import linprog

def refit(x,g,A,phi,bounds,primal_tol=1e-8,comp_tol=1e-8,bound_tol=1e-9,margin=0.):
    x=np.asarray(x);g=np.asarray(g);A=np.asarray(A);phi=np.asarray(phi)
    if not np.isfinite(np.concatenate([x,g,phi,A.reshape(-1)])).all():return None
    for k,(lo,hi) in enumerate(bounds):
        if lo is not None and x[k]<lo-bound_tol:return None
        if hi is not None and x[k]>hi+bound_tol:return None
    fixed=np.array([lo is not None and hi is not None and lo==hi for lo,hi in bounds])
    free=np.flatnonzero(~fixed)
    if len(phi) and phi.min()+margin < -primal_tol:return None
    # Only active/near-active contacts may contribute, and explicit complementary
    # slackness bounds limit multipliers even if the row is almost active.
    idx=np.flatnonzero(phi<=1e-7)
    cols=[A[j,free] for j in idx]
    caps=[(0,float(comp_tol/abs(phi[j])) if phi[j]!=0 else None) for j in idx]
    slacks=[abs(phi[j]) for j in idx]
    for i,k in enumerate(free):
        lo,hi=bounds[k]
        if lo is not None and x[k]<lo-bound_tol:return None
        if hi is not None and x[k]>hi+bound_tol:return None
        for b,sign in [(lo,1.),(hi,-1.)]:
            if b is not None and abs(x[k]-b)<=bound_tol:
                col=np.zeros(len(free));col[i]=sign;cols.append(col)
                caps.append((0,float(comp_tol/abs(x[k]-b)) if x[k]!=b else None))
                slacks.append(abs(x[k]-b))
    if not len(free):return {'stationarity_inf':0.,'min_constraint':float(phi.min()+margin) if len(phi) else 0.,'min_buffered_constraint':float(phi.min()) if len(phi) else 0.,'min_multiplier':0.,'complementarity':0.,'active_contacts':0,'active_bounds':0,'lp_t':0.}
    C=np.array(cols).reshape(-1,len(free)).T
    m=C.shape[1]
    # -t <= g - C lambda <= t. Exact sign convention as existing SLSQP.
    obj=np.r_[np.zeros(m),1.]
    mat=np.r_[np.c_[C,-np.ones(len(free))],np.c_[-C,-np.ones(len(free))]]
    rhs=np.r_[g[free],-g[free]]
    r=linprog(obj,A_ub=mat,b_ub=rhs,bounds=caps+[(0,None)],method='highs',
              options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
    if not r.success:return None
    lam=r.x[:-1]; residual=g[free]-C@lam
    contact_mu=np.zeros(len(phi));contact_mu[idx]=lam[:len(idx)]
    tol=float(np.max(np.abs(residual),initial=0.))
    comp=float(max(np.max(np.abs(contact_mu*phi),initial=0.),np.max(np.abs(lam*np.array(slacks)),initial=0.)))
    return {'stationarity_inf':tol,'min_constraint':float(phi.min()+margin) if len(phi) else 0., 'min_buffered_constraint':float(phi.min()) if len(phi) else 0.,
            'min_multiplier':float(np.min(lam,initial=0.)), 'complementarity':comp,
            'active_contacts':len(idx),'active_bounds':m-len(idx),'lp_t':float(r.x[-1])}
