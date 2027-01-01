#!/usr/bin/env python3
"""Provisional static FEM reference for one neutral specimen on a moving capsule.

The displayed finite cylinder is distinct from the engine capsule proxy. This
uses the analytically specified capsule, adaptive material-point constraints
and a numerical continuous segment-to-tetrahedron clearance diagnostic.
It does not claim general CCD, dynamic support, or a full reference judge.
"""
from __future__ import annotations
import argparse
import itertools
import json
import numpy as np
from scipy.optimize import minimize
from neutral_static_reference import Specimen
from slanted_support_witness import capsule, cylinder, a, r, hs, hc
from finite_cylinder_witness import clip_witness


def segment_tet_distance(X,A,B):
    """Numerical closest axis-segment/closed-tet points on all tetrahedra.

    Cases: actual segment/tet intersection via barycentric interval; each
    segment endpoint projected to each face; segment vs each tet edge.
    The returned material barycentric weight provides a contact sample.
    """
    n=len(X);U=B-A;uu=float(U@U)
    if uu<=0:raise ValueError('degenerate axis segment')
    best=np.full(n,np.inf);weights=np.zeros((n,4));axis_t=np.zeros(n)
    def candidate(w,s,valid):
        nonlocal best,weights,axis_t
        p=np.einsum('ni,nij->nj',w,X);q=A+s[:,None]*U
        d2=np.sum((p-q)**2,axis=1)
        take=valid&(d2<best)
        best[take]=d2[take];weights[take]=w[take];axis_t[take]=s[take]
    for face in itertools.combinations(range(4),3):
        i,j,k=face;u=X[:,j]-X[:,i];v=X[:,k]-X[:,i]
        uu2=np.sum(u*u,axis=1);vv=np.sum(v*v,axis=1);uv=np.sum(u*v,axis=1)
        den=uu2*vv-uv*uv
        for t,P in ((0.,A),(1.,B)):
            q=P-X[:,i];qu=np.sum(q*u,axis=1);qv=np.sum(q*v,axis=1)
            l1=np.divide(qu*vv-qv*uv,den,out=np.zeros(n),where=den>1e-20)
            l2=np.divide(qv*uu2-qu*uv,den,out=np.zeros(n),where=den>1e-20)
            l0=1-l1-l2
            w=np.zeros((n,4));w[:,i]=l0;w[:,j]=l1;w[:,k]=l2
            candidate(w,np.full(n,t),(den>1e-20)&(l0>=0)&(l1>=0)&(l2>=0))
    for i,j in itertools.combinations(range(4),2):
        V=X[:,j]-X[:,i];W=A-X[:,i]
        b=V@U;cc=np.sum(V*V,axis=1);d=W@U;e=np.sum(V*W,axis=1)
        den=uu*cc-b*b
        s=np.divide(b*e-cc*d,den,out=np.zeros(n),where=den>1e-20)
        t=np.divide(uu*e-b*d,den,out=np.zeros(n),where=den>1e-20)
        def edge(s,t,valid):
            w=np.zeros((n,4));w[:,i]=1-t;w[:,j]=t;candidate(w,s,valid)
        edge(s,t,(den>1e-20)&(s>=0)&(s<=1)&(t>=0)&(t<=1))
        for endpoint,P in ((0.,A),(1.,B)):
            t=np.clip(np.divide(np.sum((P-X[:,i])*V,axis=1),cc,out=np.zeros(n),where=cc>1e-20),0,1)
            edge(np.full(n,endpoint),t,np.ones(n,bool))
        for endpoint,k in ((0.,i),(1.,j)):
            s=np.clip((X[:,k]-A)@U/uu,0,1)
            edge(s,np.full(n,endpoint),np.ones(n,bool))
    dm=np.transpose(X[:,1:]-X[:,0,None],(0,2,1))
    det=np.linalg.det(dm)
    if np.any(np.abs(det)<=1e-14) or not np.isfinite(det).all():raise ValueError('degenerate or nonfinite tet')
    if np.max(np.linalg.cond(dm))>=1e7:raise ValueError('ill-conditioned tet; numerical clearance unresolved')
    inv=np.linalg.inv(dm)
    baryA=(inv@(A-X[:,0])[:,:,None])[:,:,0]
    baryB=(inv@(B-X[:,0])[:,:,None])[:,:,0]
    baryA=np.column_stack((1-baryA.sum(axis=1),baryA))
    baryB=np.column_stack((1-baryB.sum(axis=1),baryB))
    delta=baryB-baryA
    lo=np.zeros(n);hi=np.ones(n);ok=np.ones(n,bool)
    for j in range(4):
        v=delta[:,j];w=baryA[:,j];pos=v>1e-14;neg=v< -1e-14
        lo[pos]=np.maximum(lo[pos],-w[pos]/v[pos]);hi[neg]=np.minimum(hi[neg],-w[neg]/v[neg])
        ok&=(pos|neg|(w>=0))
    hit=ok&(lo<=hi)
    if np.any(hit):
        t=(lo[hit]+hi[hit])/2
        weights[hit]=baryA[hit]+delta[hit]*t[:,None]
        axis_t[hit]=t;best[hit]=0.
    if not np.isfinite(best).all() or not np.isfinite(weights).all():raise ValueError('nonfinite closest feature')
    if np.max(np.abs(weights.sum(1)-1))>1e-9 or weights.min()<-1e-9 or weights.max()>1+1e-9:
        raise ValueError('ambiguous closest feature barycentric witness')
    reconstructed=np.linalg.norm(np.einsum('ni,nij->nj',weights,X)-(A+axis_t[:,None]*U),axis=1)
    if np.max(np.abs(reconstructed-np.sqrt(np.maximum(best,0))))>1e-8:
        raise ValueError('closest feature reconstruction failed')
    return np.sqrt(np.maximum(best,0)),weights,axis_t


def cylinder_tet_violations(X,c,a,tol=1e-5):
    # Inside original cylinder, SDF = -min(side depth, cap depth).
    # Intersection with the cylinder shrunk by tol along both axes detects
    # points with penetration > tol, rather than treating cap tangency as
    # volume intersection. Conservative broad phase plus full static witness.
    p=X-c;zz=p@a;ef=np.eye(3)[np.argmin(np.abs(a))];u=np.cross(a,ef);u/=np.linalg.norm(u);v=np.cross(a,u)
    proj=np.stack([p@u,p@v],axis=-1);lo=proj.min(axis=1);hi=proj.max(axis=1)
    rect_gap=np.linalg.norm(np.maximum(np.maximum(lo,-hi),0.),axis=1)
    hp=hc-tol;rp=r-tol
    candidate=np.flatnonzero((zz.min(axis=1)<=hp+1e-10)&(zz.max(axis=1)>=-hp-1e-10)&(rect_gap<=rp+1e-10))
    bad=[];weights=[];uncertain=0;min_sample_gap=0.
    for k in candidate:
        d=clip_witness(X[k],c,a,hp,rp)
        if d['status']=='degenerate':raise RuntimeError('degenerate cylinder/tet witness')
        if d['status'].startswith('uncertain'):
            # Near the shrunk boundary there is no exact numerical sign.
            # Record explicitly; do not claim a certified all-clear.
            uncertain+=1
        if d['w'] is not None:
            q=d['w']@X[k];g=float(cylinder(q[None,:],c,a)[0][0]);min_sample_gap=min(min_sample_gap,g)
            if d['status']=='interior' or g < -tol:
                bad.append(k);weights.append(d['w'])
    return np.asarray(bad,dtype=np.int64),np.asarray(weights,dtype=float).reshape(-1,4),uncertain,min_sample_gap,len(candidate)


def run(n,radius,anchor,slip=.5,active_contact=False,shape='capsule'):
    fn=capsule if shape=='capsule' else cylinder
    s=Specimen(n,radius,anchor,50);x=s.p.copy();gravity=np.zeros(3)
    nodes=np.arange(len(x))
    ids=np.repeat(nodes[:,None],4,axis=1);weights=np.zeros((len(x),4));weights[:,0]=1.
    bounds=[(0,None) if i%3==2 else (None,None) for i in range(x.size)]
    for node in s.base:
        bounds[3*node+2]=(0,0)
        for q in range(2):bounds[3*node+q]=(s.p[node,q]-slip,s.p[node,q]+slip)
    keys=set();records=[];res=None;status='STATIC_SUPPORT_CANDIDATE'
    for load in np.linspace(0.,1.,21):
        c=np.array([0.,-1.55+load,.45])
        # An optional working-set reduction is strictly an offline reference
        # optimization. Re-evaluate full closed-tet constraints after every
        # solve. An omitted sample may not certify a penetrated result.
        if active_contact:
            points=np.einsum('nk,nkj->nj',weights,x[ids]);keep=fn(points,c,a)[0] < .25
            ids=ids[keep];weights=weights[keep]
            if len(ids)==0:
                raise RuntimeError('empty capsule working set')
            keys=set()
        for refine in range(9):
            def constraint(flat):
                pts=np.einsum('nk,nkj->nj',weights,flat.reshape(-1,3)[ids])
                return fn(pts,c,a)[0]
            def jac(flat):
                pts=np.einsum('nk,nkj->nj',weights,flat.reshape(-1,3)[ids])
                g=fn(pts,c,a)[1]
                out=np.zeros((len(ids),flat.size));rows=np.arange(len(ids))
                for k in range(4):
                    for q in range(3):out[rows,ids[:,k]*3+q]+=weights[:,k]*g[:,q]
                return out
            res=minimize(s.objective,x.ravel(),args=(gravity,),jac=True,method='SLSQP',bounds=bounds,
                         constraints=[{'type':'ineq','fun':constraint,'jac':jac}],
                         options={'maxiter':300,'ftol':1e-9})
            x=res.x.reshape(-1,3);_,_,J=s.deformation(x)
            if np.min(J)<=.05 or not np.isfinite(J).all():raise RuntimeError('invalid tetra in support reference')
            if shape=='capsule':
                dist,w,_=segment_tet_distance(x[s.t],c-hs*a,c+hs*a);gap=dist-r
                bad=np.flatnonzero(gap< -1e-5);badw=w[bad];min_gap=float(gap.min());uncertain=0;candidate_count=len(gap)
            else:
                bad,badw,uncertain,min_gap,candidate_count=cylinder_tet_violations(x[s.t],c,a)
                dist=None
            if not len(bad) and res.success:break
            # A material point on the capsule axis has undefined outward
            # gradient; never invent a direction or pass an infeasible state.
            if shape=='capsule' and np.min(dist)<=1e-9:
                status='UNRESOLVED_AXIS_INTERSECTION';break
            add=[]
            for index,k in enumerate(bad):
                key=(int(k),tuple(np.round(badw[index],8)))
                if key not in keys:
                    keys.add(key);add.append(index)
            if not add:
                status='UNRESOLVED_CONTACT_OR_OPTIMIZER';break
            ids=np.concatenate([ids,s.t[bad[add]]])
            weights=np.concatenate([weights,badw[add]])
        else:status='UNRESOLVED_CONTACT_REFINEMENT'
        records.append({'load':float(load),'samples':len(ids),'optimizer_success':bool(res.success),
                        'optimizer_message':str(res.message),'min_gap_R':min_gap,'uncertain_shrunk_boundary':uncertain,'candidate_tets':candidate_count,
                        'violating_tets':len(bad),
                        'volume_ratio':float(np.dot(s.vol,J)/s.rest_volume),
                        'min_J':float(J.min()),'refinements':refine})
        if status!='STATIC_SUPPORT_CANDIDATE':break
    result=s.result(x,gravity,0.,None,res.success,res.message,res.nit,bounds,True)
    # The ordinary Specimen projected residual accounts only for box bounds.
    # SLSQP contact constraints contribute reactions. Report the actual
    # contact-adjusted stationarity/complementarity separately where the
    # optimizer exposes its inequality multiplier vector.
    multipliers=getattr(res,'multipliers',None)
    kkt=None
    if multipliers is not None and len(multipliers)==len(ids):
        mu=np.asarray(multipliers,dtype=float)
        _,gradient=s.objective(x.ravel(),gravity)
        stationarity=gradient-jac(x.ravel()).T@mu
        values=x.ravel()
        for i,(lower,upper) in enumerate(bounds):
            if lower is not None and values[i]<=lower+1e-9 and stationarity[i]>0:stationarity[i]=0
            if upper is not None and values[i]>=upper-1e-9 and stationarity[i]<0:stationarity[i]=0
        g=constraint(x.ravel())
        per_mass=np.linalg.norm(stationarity.reshape(-1,3),axis=1)/s.mass
        kkt={'scope':'numerical SLSQP multipliers for sample contact inequalities; projected box constraints',
             'multiplier_count':len(mu),'min_multiplier':float(mu.min()),'max_complementarity_abs':float(np.max(np.abs(mu*g))),
             'min_sample_gap_R':float(g.min()),'projected_stationarity_inf':float(np.abs(stationarity).max()),
             'stationarity_per_mass_rms':float(np.sqrt(np.average(per_mass**2,weights=s.mass)))}
    result.update(status=status,n=n,R_m=radius,anchor=anchor,base_slip_per_axis_R=slip,
                  achieved_load=records[-1]['load'],continuous_path_records=records,
                  min_tet_axis_gap_m=float(min_gap*radius),shape=shape,
                  contact_adjusted_kkt=kkt,
                  active_contact=active_contact, scope=('one neutral mechanical specimen; numerical closed-tet capsule clearance' if shape=='capsule' else 'one neutral mechanical specimen; numerical shrunk-cylinder intersection diagnostic; min gap is sampled witness not exact minimum')+'; discrete static continuation; not paired, dynamic or native result')
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--n',type=int,choices=[2,3,4],required=True)
    p.add_argument('--radius',type=float,choices=[.065,.10],default=.065)
    p.add_argument('--anchor',type=float,choices=[.2,8.],default=.2)
    p.add_argument('--shape',choices=['capsule','cylinder'],default='capsule')
    p.add_argument('--active-contact',action='store_true',help='refine a local working set with full tet clearance witness')
    a=p.parse_args()
    print(json.dumps(run(a.n,a.radius,a.anchor,active_contact=a.active_contact,shape=a.shape),allow_nan=False))
if __name__=='__main__':main()
