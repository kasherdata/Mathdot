"""Ordinary constrained re-optimization on a frozen neutral reference state only."""
import json,sys
import numpy as np
from scipy.optimize import minimize
from neutral_dynamic_reference import DynamicSpecimen
from slanted_support_witness import cylinder
from strict_frame_gate import strict_trial_gate

def repair(path):
    with np.load(path,allow_pickle=False) as z:
        d=DynamicSpecimen(2,.065,.2,1/60,method='bdf2')
        for name in ('active_inertial','active_rate','active_c','active_slide'):
            setattr(d,name,z[name].copy())
        d.x=z['old'].copy();d.cprev=z['olddev'].copy()
        x=z['trial'].copy();pred=z['pred'];gravity=z['gravity']
        center=z['center'];axis=z['axis'];margin=float(z['margin']);ids=z['ids'];weights=z['weights']
        bounds=[(None if np.isnan(l) else float(l),None if np.isnan(h) else float(h)) for l,h in zip(z['lo'],z['hi'])]
        def gate(y):
            r=strict_trial_gate(d,y,pred,gravity,bounds,z['catalog_ids'],z['catalog_weights'],center,axis,margin)
            assert np.array_equal(d.x,z['old']) and np.array_equal(d.cprev,z['olddev'])
            return r
        def gap(flat):
            return cylinder(np.einsum('nk,nkj->nj',weights,flat.reshape(-1,3)[ids]),center,axis)[0]-margin
        def jac(flat):
            points=np.einsum('nk,nkj->nj',weights,flat.reshape(-1,3)[ids])
            g=cylinder(points,center,axis)[1];out=np.zeros((len(ids),flat.size));ri=np.arange(len(ids))
            for k in range(4):
                for j in range(3):out[ri,ids[:,k]*3+j]+=weights[:,k]*g[:,j]
            return out
        original=gate(x);y=x.copy();y.ravel()[1]=bounds[1][1];seed=gate(y)
        res=minimize(d.objective,y.ravel().copy(),args=(pred,gravity),method='SLSQP',jac=True,bounds=bounds,constraints=[{'type':'ineq','fun':gap,'jac':jac}],options={'maxiter':500,'ftol':1e-12})
        candidate=res.x.reshape(-1,3).copy();final=gate(candidate)
        f0=d.objective(x.ravel(),pred,gravity)[0];fs=d.objective(y.ravel(),pred,gravity)[0];f1=d.objective(candidate.ravel(),pred,gravity)[0]
        return dict(scope='frozen only, no state or time history advanced',original=original,seed=seed,final=final,optimizer_success=bool(res.success),nit=int(res.nit),message=str(res.message),objective=[float(f0),float(fs),float(f1)],max_displacement_R=float(np.max(abs(candidate-x))),candidate=candidate.tolist())
if __name__=='__main__':
    print(json.dumps(repair(sys.argv[1]),allow_nan=False,indent=2))
