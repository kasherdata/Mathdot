"""A frozen, read-only assessment of the failed neutral reference candidate."""
import math,json,sys
import numpy as np
from scipy.optimize import linprog
from neutral_dynamic_reference import DynamicSpecimen
from slanted_support_witness import cylinder
from strict_frame_gate import strict_trial_gate

def material_key(ids,w):
    return tuple((int(j),math.fsum(float(q) for k,q in zip(ids,w) if k==j))
                 for j in sorted(set(map(int,ids))) if any(k==j and q!=0 for k,q in zip(ids,w)))

def audit(path):
    with np.load(path,allow_pickle=False) as z:
        d=DynamicSpecimen(2,.065,.2,1/60,method='bdf2')
        for k in ('active_inertial','active_rate','active_c','active_slide'):
            setattr(d,k,z[k].copy())
        d.x=z['old'].copy();d.cprev=z['olddev'].copy()
        x=z['trial']; flat=x.ravel(); pred=z['pred'];gravity=z['gravity']
        center=z['center'];axis=z['axis'];margin=float(z['margin'])
        f,g=d.objective(flat.copy(),pred,gravity)
        bounds=[(None if np.isnan(l) else float(l),None if np.isnan(h) else float(h)) for l,h in zip(z['lo'],z['hi'])]
        free=np.array([i for i,(l,h) in enumerate(bounds) if l is None or h is None or l!=h])
        W={material_key(i,w) for i,w in zip(z['ids'],z['weights'])}
        A={((i,1.),) for i in range(len(x))}|{material_key(i,w) for i,w in zip(z['catalog_ids'],z['catalog_weights'])}
        def matrix(keys,all_rows=False):
            keys=sorted(keys)
            pts=np.array([sum((q*x[j] for j,q in key),np.zeros(3)) for key in keys])
            gap,n,_=cylinder(pts,center,axis);phi=gap-margin
            cols=[];slack=[];contacts=[]
            for i,k in enumerate(keys):
                if phi[i]>1e-7 and not all_rows:continue
                col=np.zeros(flat.size)
                for j,q in k:col[3*j:3*j+3]+=q*n[i]
                cols.append(col[free]);slack.append(abs(float(phi[i])))
                contacts.append((k,float(phi[i])))
            active=[]
            for j,k in enumerate(free):
                l,h=bounds[k]
                for b,sign in ((l,1.),(h,-1.)):
                    if b is not None and abs(flat[k]-b)<=1e-9:
                        col=np.zeros(free.size);col[j]=sign;cols.append(col);slack.append(abs(flat[k]-b));active.append((int(k),float(sign)))
            return np.array(cols).reshape(-1,len(free)).T,np.asarray(slack),contacts,active
        def fit(C,s,mode):
            m=C.shape[1]
            if mode=='capped':cap=[(0,1e-8/q if q>np.finfo(float).tiny else None) for q in s]
            elif mode=='positive':cap=[(0,None)]*m
            else:cap=[(None,None)]*m
            r=linprog(np.r_[np.zeros(m),1.],A_ub=np.r_[np.c_[C,-np.ones(len(free))],np.c_[-C,-np.ones(len(free))]],b_ub=np.r_[g[free],-g[free]],bounds=cap+[(0,None)],method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
            if not r.success or not np.isfinite(r.x).all():return {'unresolved':True}
            return {'stationarity':float(np.max(abs(g[free]-C@r.x[:-1]))),'comp':float(np.max(abs(r.x[:-1]*s),initial=0.))}
        C,s,ct,active=matrix(A);CW,sw,ctw,aw=matrix(W);CA,sa,_,_=matrix(A,True)
        sv=np.linalg.svd(C,compute_uv=False)
        residual=g[free]-C@np.linalg.lstsq(C,g[free],rcond=None)[0]
        j=int(np.argmax(abs(residual)));k=int(free[j]);lo,hi=bounds[k]
        fd={}
        idx=np.unique(np.r_[91,free[np.linspace(0,free.size-1,12,dtype=int)]])
        for h in [1e-4,1e-5,1e-6,1e-7]:
            errs=[]
            for i in idx:
                u=flat.copy();v=flat.copy();u[i]+=h;v[i]-=h
                df=(d.objective(u,pred,gravity)[0]-d.objective(v,pred,gravity)[0])/(2*h)
                errs.append(abs(df-g[i]))
            fd[str(h)]=float(max(errs))
        y=x.copy();y.ravel()[59]-=3e-8
        fy,_=d.objective(y.ravel(),pred,gravity)
        witness=strict_trial_gate(d,y,pred,gravity,bounds,z['catalog_ids'],z['catalog_weights'],center,axis,margin)
        assert np.array_equal(d.x,z['old']) and np.array_equal(d.cprev,z['olddev'])
        return dict(source=path,objective_difference=float(f-z['objective']),gradient_difference=float(np.max(abs(g-z['gradient']))),contacts=ct,active_bounds=active,working_matches=(ct==ctw and active==aw and np.array_equal(C,CW)),singular_values=sv.tolist(),rank=int(np.linalg.matrix_rank(C)),span_residual_inf=float(np.max(abs(residual))),span_residual_l2=float(np.linalg.norm(residual)),worst_dof=k,worst_gradient=float(g[k]),worst_lower_slack=None if lo is None else float(flat[k]-lo),worst_upper_slack=None if hi is None else float(hi-flat[k]),other_residuals=[(int(free[i]),float(residual[i])) for i in np.argsort(-abs(residual))[:8]],capped=fit(C,s,'capped'),positive=fit(C,s,'positive'),signed=fit(C,s,'signed'),working=fit(CW,sw,'capped'),all_rows=fit(CA,sa,'capped'),all_rows_positive=fit(CA,sa,'positive'),fd_max=fd,interior_descent_objective_change=float(fy-f),interior_descent_gate=witness)
if __name__=='__main__':
    print(json.dumps([audit(p) for p in sys.argv[1:]],allow_nan=False,indent=2))
