import math
import numpy as np
from scipy.optimize import linprog
from slanted_support_witness import cylinder,r,hc
from cylinder_contact_feature import cylinder_feature

def reject(reason,**kw):
    return dict(accept=False,reason=reason,**kw)

def strict_frame_gate(flat,objective,g,J,volume_ratio,bounds,ids,weights,center,axis,
                      margin,violating_tets,uncertain_tets,witness_gap_R,possible_self_contacts):
    x=np.asarray(flat,float); g=np.asarray(g,float); J=np.asarray(J,float)
    center=np.asarray(center,float); axis=np.asarray(axis,float)
    if (x.ndim!=1 or x.size==0 or x.size%3 or g.shape!=x.shape or len(bounds)!=x.size
        or J.size==0 or center.shape!=(3,) or axis.shape!=(3,)
        or not np.isfinite(np.r_[x,g,J.ravel(),center,axis,objective,volume_ratio,margin,witness_gap_R]).all()):
        return reject('nonfinite_or_invalid_shape')
    if margin not in (0.,1e-7) or abs(np.linalg.norm(axis)-1)>1e-10:
        return reject('unsupported_margin_or_axis')
    if np.min(J)<=.05 or abs(volume_ratio-1)>.03:
        return reject('element_or_volume')
    if violating_tets!=0 or uncertain_tets!=0 or witness_gap_R < -1e-5 or possible_self_contacts!=0:
        return reject('tet_or_self_contact')
    bt=1e-9; pt=1e-8; ct=1e-8; st=1e-6
    fixed=[]; free=[]
    for j,(lo,hi) in enumerate(bounds):
        if ((lo is not None and not math.isfinite(lo)) or (hi is not None and not math.isfinite(hi))
           or (lo is not None and hi is not None and lo>hi)):
            return reject('invalid_bound')
        if (lo is not None and x[j]<lo-bt) or (hi is not None and x[j]>hi+bt):
            return reject('box_primal')
        (fixed if lo is not None and hi is not None and lo==hi else free).append(j)
    free=np.asarray(free,np.int64)
    ids=np.asarray(ids); weights=np.asarray(weights,float)
    if ids.size==0 and weights.size==0:
        ids=np.zeros((0,4),np.int64); weights=np.zeros((0,4))
    if (ids.ndim!=2 or ids.shape[1]!=4 or weights.shape!=ids.shape
        or not np.issubdtype(ids.dtype,np.integer) or not np.isfinite(weights).all()
        or np.any(ids<0) or np.any(ids>=x.size//3) or np.any(weights<0)
        or np.any(np.abs(weights.sum(1)-1)>1e-9)):
        return reject('invalid_material_samples')
    # All nodes and working-set material witnesses; exact coefficient dedup avoids splitting a comp cap over duplicates.
    nodes=x.reshape(-1,3)
    keys={((j,1.),) for j in range(len(nodes))}
    for row,w in zip(ids,weights):
        key=tuple((int(j),math.fsum(float(q) for k,q in zip(row,w) if k==j))
                  for j in sorted(set(int(k) for k in row)) if any(k==j and q!=0 for k,q in zip(row,w)))
        keys.add(key)
    keys=sorted(keys)
    points=np.array([sum((q*nodes[j] for j,q in key),np.zeros(3)) for key in keys])
    physical,raw_normals,_=cylinder(points,center,axis)
    phi=physical-margin
    if not np.isfinite(np.r_[points.ravel(),physical,phi]).all():
        return reject('nonfinite_contact_gap')
    summary=dict(min_physical_sample_gap_R=float(physical.min()),min_buffered_sample_gap_R=float(phi.min()),
                 numerical_witness_gap_R=float(witness_gap_R),sample_count=len(points))
    if min(physical)<-pt or min(phi)<-pt:
        return reject('sample_primal',**summary)
    cols=[]; slacks=[]; contacts=0
    for i in np.flatnonzero(phi<=1e-7):
        feat,n=cylinder_feature(points[i],center,axis,r,hc)
        if n is None or not np.isfinite(n).all() or abs(np.linalg.norm(n)-1)>1e-10:
            return reject('contact_feature_unresolved',point=points[i].tolist(),feature=feat,**summary)
        if not np.isfinite(raw_normals[i]).all() or np.max(abs(n-raw_normals[i]))>1e-12:
            return reject('contact_normal_mismatch',**summary)
        full=np.zeros_like(x)
        for j,q in keys[i]: full[3*j:3*j+3]+=q*n
        cols.append(full[free]); slacks.append(abs(float(phi[i]))); contacts+=1
    for i,k in enumerate(free):
        lo,hi=bounds[k]
        for b,sign in ((lo,1.),(hi,-1.)):
            if b is not None and abs(x[k]-b)<=bt:
                c=np.zeros(len(free));c[i]=sign;cols.append(c);slacks.append(abs(float(x[k]-b)))
    if not len(free):
        return dict(accept=True,reason='numerical_fixed_coordinates',stationarity_inf=0.,min_multiplier=0.,
                    complementarity=0.,lp_t=0.,near_contacts=contacts,active_bounds=0,**summary)
    C=np.array(cols).reshape(-1,len(free)).T
    if not np.isfinite(C).all():
        return reject('nonfinite_jacobian',**summary)
    m=C.shape[1]
    caps=[(0.,ct/q if q>np.finfo(float).tiny else None) for q in slacks]
    A=np.r_[np.c_[C,-np.ones(len(free))],np.c_[-C,-np.ones(len(free))]]
    rhs=np.r_[g[free],-g[free]]
    res=linprog(np.r_[np.zeros(m),1.],A_ub=A,b_ub=rhs,bounds=caps+[(0.,None)],method='highs',
                options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
    if not res.success or res.x is None or len(res.x)!=m+1 or not np.isfinite(res.x).all():
        return reject('lp_unresolved',**summary)
    lam=res.x[:-1];t=float(res.x[-1]);residual=g[free]-C@lam;comp=lam*np.asarray(slacks)
    if not np.isfinite(np.r_[residual,comp]).all():
        return reject('nonfinite_kkt',**summary)
    station=float(np.max(abs(residual),initial=0.));min_lam=float(lam.min()) if lam.size else 0.;compmax=float(np.max(abs(comp),initial=0.))
    audit=dict(stationarity_inf=station,min_multiplier=min_lam,complementarity=compmax,lp_t=t,
               near_contacts=contacts,active_bounds=m-contacts,**summary)
    if station>st or min_lam < -bt or compmax>ct or t < -bt or station>t+2e-9:
        return reject('kkt_unresolved',**audit)
    return dict(accept=True,reason='numerical_kkt',**audit)

from neutral_support_reference import cylinder_tet_violations
from neutral_static_reference import boundary_contact_diagnostic
def strict_trial_gate(d,trial,pred,gravity,bounds,ids,weights,center,axis,margin):
    trial=np.asarray(trial,float);pred=np.asarray(pred,float);gravity=np.asarray(gravity,float)
    try:
        center=np.asarray(center,float);axis=np.asarray(axis,float)
        if center.shape!=(3,) or axis.shape!=(3,) or not np.isfinite(np.r_[center,axis,margin]).all() or abs(np.linalg.norm(axis)-1)>1e-10 or margin not in (0.,1e-7):
            return reject('unsupported_margin_or_axis')
        if trial.shape!=d.x.shape or pred.shape!=trial.shape or gravity.shape!=(3,) or not np.isfinite(np.r_[trial.ravel(),pred.ravel(),gravity]).all():
            return reject('nonfinite_trial_or_input')
        F,_,J=d.s.deformation(trial)
        if not np.isfinite(np.r_[F.ravel(),J.ravel(),d.s.vol,d.s.rest_volume]).all() or np.min(J)<=.05 or d.s.rest_volume<=0:
            return reject('element_or_volume')
        volume=float(np.dot(d.s.vol,J)/d.s.rest_volume)
        obj,g=d.objective(trial.ravel(),pred,gravity)
        bad,_,uncertain,gap,n_candidates=cylinder_tet_violations(trial[d.s.t],center,axis)
        bd=boundary_contact_diagnostic(trial,d.s.surface)
        out=strict_frame_gate(trial.ravel(),obj,g,J,volume,bounds,ids,weights,center,axis,margin,
          len(bad),uncertain,gap,bd['possible_contacts'])
        out.update(violating_tets=len(bad),uncertain_tets=int(uncertain),witness_candidates=int(n_candidates),
                   possible_self_contacts=int(bd['possible_contacts']),volume_ratio=volume,min_J=float(min(J)))
        return out
    except (ValueError,RuntimeError,FloatingPointError,np.linalg.LinAlgError) as e:
        return reject('reference_exception',message=str(e))
