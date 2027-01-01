#!/usr/bin/env python3
"""Independent convex-QP oracle and contact Jacobian checks, neutral geometry."""
import hashlib
import json
import numpy as np
from scipy.optimize import minimize
from neutral_support_reference import segment_tet_distance
from slanted_support_witness import capsule,a

rng=np.random.default_rng(20270101)

def qp(X,A,B):
    M=np.column_stack((X.T,-(B-A)))
    def fn(y):
        d=M@y-A;return .5*np.dot(d,d),M.T@d
    eq={'type':'eq','fun':lambda y:y[:4].sum()-1,'jac':lambda y:np.array([1.,1.,1.,1.,0.])}
    z=minimize(fn,np.array([.25,.25,.25,.25,.5]),jac=True,method='SLSQP',
               bounds=[(0,1)]*5,constraints=[eq],options={'ftol':1e-13,'maxiter':300})
    return np.sqrt(2*max(z.fun,0)),z.success

def batch(n,thin):
    accepted=refused=qp_fail=over=under=0;errors=[];witness=[]
    for k in range(n):
        X=rng.normal(size=(4,3));A=rng.uniform(-2,2,3);B=rng.uniform(-2,2,3)
        if thin:
            X[:,2]*=10**rng.uniform(-8,-3)
            if k%2==0:A[2]*=1e-5;B[2]*=1e-5
        if abs(np.linalg.det((X[1:]-X[0]).T))<=1e-14:refused+=1;continue
        try:d,w,t=segment_tet_distance(X[None],A,B)
        except ValueError:refused+=1;continue
        accepted+=1
        q,ok=qp(X,A,B);qp_fail+=not ok
        if not ok:continue
        err=float(d[0]-q);errors.append(err);over+=err>1e-6;under+=err< -1e-6
        reconstructed=np.linalg.norm(w[0]@X-(A+t[0]*(B-A)))
        witness.append(abs(float(d[0])-reconstructed))
    return {'input_cases':n,'accepted':accepted,'guard_refused':refused,'qp_fail':qp_fail,
            'candidate_over_qp_gt1e-6':over,'candidate_under_qp_gt1e-6':under,
            'max_abs_difference':max(abs(x) for x in errors),'max_reconstruction_error':max(witness)}

def constraint_check():
    x=rng.normal(size=(50,3));ids=rng.integers(0,50,size=(80,4));w=rng.dirichlet(np.ones(4),size=80)
    for i in range(10):ids[i,:]=ids[i,0];w[i]=[1,0,0,0]
    c=np.array([0,-.55,.45])
    def f(y):return capsule(np.einsum('nk,nkj->nj',w,y.reshape(-1,3)[ids]),c,a)[0]
    g=capsule(np.einsum('nk,nkj->nj',w,x[ids]),c,a)[1]
    jac=np.zeros((len(ids),x.size));rows=np.arange(len(ids))
    for k in range(4):
        for q in range(3):jac[rows,ids[:,k]*3+q]+=w[:,k]*g[:,q]
    errors=[]
    for _ in range(50):
        v=rng.normal(size=x.size);v/=np.linalg.norm(v);h=2e-6
        fd=(f(x.ravel()+h*v)-f(x.ravel()-h*v))/(2*h)
        errors.append(float(np.max(np.abs(fd-jac@v))))
    return {'directions':50,'max_abs_error':max(errors)}

if __name__=='__main__':
    a1=batch(800,False);a2=batch(400,True);j=constraint_check()
    assert a1['accepted']==800 and a1['qp_fail']==0 and a1['candidate_over_qp_gt1e-6']==0 and a1['candidate_under_qp_gt1e-6']==0
    assert j['max_abs_error']<1e-7
    print(json.dumps({'ordinary':a1,'thin_stress':a2,'contact_jacobian':j,
                      'scope':'numerical QP oracle; thin stress can be ill-conditioned, refusal not exact proof'},indent=2))
