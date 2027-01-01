#!/usr/bin/env python3
'''Fixed-holder neutral mechanical FEM transient support test. Uses ordinary
BDF2 incremental energy with SLSQP contact inequalities and numerical all-tet
witness refinement. Reference candidate only, not engine or exact CCD.
'''
from __future__ import annotations
import argparse,json,math,numpy as np
from scipy.optimize import minimize
from contact_kkt_refit import refit
from neutral_dynamic_reference import DynamicSpecimen,dev_gram,smooth
from neutral_static_reference import boundary_contact_diagnostic
from neutral_support_reference import segment_tet_distance,cylinder_tet_violations
from slanted_support_witness import capsule,cylinder,a,r,hs

def sample_key(ids,w):
    return tuple(sorted((int(j),round(float(i),9)) for j,i in zip(ids,w) if i>1e-9))

def run(n,rate,duration,shape,margin=0.):
    dt=1/rate;d=DynamicSpecimen(n,.065,.2,dt,method='bdf2');s=d.s;fn=cylinder if shape=='cylinder' else capsule
    bounds=[(0,None) if j%3==2 else (None,None) for j in range(d.x.size)]
    for i in s.base:
        bounds[3*i+2]=(0,0)
        for j in range(2):bounds[3*i+j]=(s.p[i,j]-.5,s.p[i,j]+.5)
    nodes=np.arange(len(d.x));node_ids=np.repeat(nodes[:,None],4,axis=1);node_w=np.zeros((len(nodes),4));node_w[:,0]=1
    ids=node_ids.copy();weights=node_w.copy();rows=[];gravity=np.zeros(3);status='TRANSIENT_CANDIDATE';prev=d.x.copy();vel=np.zeros_like(d.x);prev_vel=vel.copy();prev_dev=d.cprev.copy()
    for i in range(1,round(duration*rate)+1):
        t=i/rate;close=smooth(.3,2.,t)-smooth(3.,4.2,t);center=np.array([0.,-1.55+close,.45])
        old=d.x.copy();olddev=d.cprev.copy()
        if i==1:
            pred=old+dt*vel;d.active_inertial=d.inertial;d.active_c=d.cprev;d.active_rate=1/dt;d.active_slide=old
        else:
            pred=(4*old-prev)/3+dt*(8*vel-2*prev_vel)/9;d.active_inertial=2.25*d.inertial;d.active_c=(4*d.cprev-prev_dev)/3;d.active_rate=1.5/dt;d.active_slide=(4*old-prev)/3
        all_points=np.einsum('nk,nkj->nj',weights,old[ids]);keep=fn(all_points,center,a)[0]<.20;ids=ids[keep];weights=weights[keep]
        # Include newly near nodes, even if previously inactive (duplicates harmless,
        # avoided by explicit identity test for all node rows).
        near=np.flatnonzero(fn(old,center,a)[0]<.20);old_node=set(int(k[0]) for k,w in zip(ids,weights) if w[0]==1 and np.count_nonzero(w)==1)
        add=np.array([j for j in near if j not in old_node],dtype=np.int64)
        ids=np.concatenate([ids,node_ids[add]]);weights=np.concatenate([weights,node_w[add]])
        keys={sample_key(a,b) for a,b in zip(ids,weights)};uncertain=0;retry=False;kkt_accepted=False;kkt_candidate=None;refit_accepted=False
        for refine in range(8):
            def gap(flat):return fn(np.einsum('nk,nkj->nj',weights,flat.reshape(-1,3)[ids]),center,a)[0]-margin
            def jac(flat):
                points=np.einsum('nk,nkj->nj',weights,flat.reshape(-1,3)[ids]);g=fn(points,center,a)[1];out=np.zeros((len(ids),flat.size));ri=np.arange(len(ids))
                for k in range(4):
                    for j in range(3):out[ri,ids[:,k]*3+j]+=weights[:,k]*g[:,j]
                return out
            if len(ids):res=minimize(d.objective,d.x.ravel(),args=(pred,gravity),jac=True,method='SLSQP',bounds=bounds,constraints=[{'type':'ineq','fun':gap,'jac':jac}],options={'maxiter':500 if retry else 150,'ftol':1e-9})
            else:res=minimize(d.objective,d.x.ravel(),args=(pred,gravity),jac=True,method='L-BFGS-B',bounds=bounds,options={'maxiter':150,'ftol':2e-11,'gtol':1e-6})
            d.x=res.x.reshape(-1,3);F,_,J=s.deformation(d.x)
            if J.min()<=.05:status='INVALID_ELEMENT';break
            if shape=='capsule':
                dist,w,_=segment_tet_distance(d.x[s.t],center-hs*a,center+hs*a);gaps=dist-r;bad=np.flatnonzero(gaps< -1e-5);badw=w[bad];min_gap=float(gaps.min());uncertain=0
                if np.min(dist)<=1e-9:status='UNRESOLVED_AXIS';break
            else:bad,badw,uncertain,min_gap,_=cylinder_tet_violations(d.x[s.t],center,a)
            if not len(bad) and res.success:break
            if not len(bad) and not res.success and len(ids) and uncertain==0:
                # Independently declared numerical equilibrium gate, not a
                # relaxation of the physical volume/contact gate. SLSQP may
                # stop at iteration limit despite small KKT residuals.
                mul=getattr(res,'multipliers',None)
                if mul is not None and len(mul)==len(ids):
                    _,g=d.objective(res.x,pred,gravity);g=g-jac(res.x).T@mul
                    for m,(lo,hi) in enumerate(bounds):
                        if lo is not None and res.x[m]<=lo+1e-9 and g[m]>0:g[m]=0
                        if hi is not None and res.x[m]>=hi-1e-9 and g[m]<0:g[m]=0
                    phi=gap(res.x);kkt_candidate={'stationarity_inf':float(np.max(np.abs(g))),'min_constraint':float(np.min(phi)+margin),'min_buffered_constraint':float(np.min(phi)),'min_multiplier':float(np.min(mul)),'complementarity':float(np.max(np.abs(mul*phi)))}
                    if kkt_candidate['stationarity_inf']>1e-6:
                        _,raw_g=d.objective(res.x,pred,gravity)
                        kkt_candidate['independent_fixed_state_LP']=refit(res.x,raw_g,jac(res.x),phi,bounds,margin=margin)

                    if kkt_candidate['stationarity_inf']<=1e-6 and kkt_candidate['min_constraint']>=-1e-8 and kkt_candidate['min_multiplier']>=-1e-9 and kkt_candidate['complementarity']<=1e-8:
                        kkt_accepted=True;break
                    alt=kkt_candidate.get('independent_fixed_state_LP')
                    if alt is not None and alt['stationarity_inf']<=1e-6 and alt['min_constraint']>=-1e-8 and alt['min_multiplier']>=-1e-9 and alt['complementarity']<=1e-8:
                        # Same previously declared numerical gates; this only
                        # refits contact/active-bound duals at the exact candidate.
                        kkt_accepted=True;refit_accepted=True;break

            if not len(bad) and not res.success and not retry:
                retry=True;continue
            add=[]
            for k,bid in enumerate(bad):
                key=sample_key(s.t[bid],badw[k])
                if key not in keys:keys.add(key);add.append(k)
            if not add:status='UNRESOLVED_STEP';break
            ids=np.concatenate([ids,s.t[bad[add]]]);weights=np.concatenate([weights,badw[add]])
        else:status='UNRESOLVED_REFINEMENT'
        if status!='TRANSIENT_CANDIDATE':
            rows.append({'t':t,'failure':status,'optimizer_message':str(res.message),'optimizer_success':bool(res.success),'min_J':float(J.min()),'violating_tets':len(bad) if 'bad' in locals() else None,'minimum_sample_gap_m':float((np.min(gap(d.x.ravel()))+margin)*d.radius) if len(ids) else None,'iterations':int(res.nit),'constraints':len(ids),'retry':retry,'kkt_candidate':kkt_candidate});break
        new_vel=(d.x-old)/dt if i==1 else (3*d.x-4*old+prev)/(2*dt)
        prev=old;prev_vel=vel;vel=new_vel;prev_dev=olddev;d.cprev=dev_gram(F)
        _,resid=d.objective(d.x.ravel(),pred,gravity);mu=getattr(res,'multipliers',None);adjusted=False;comp=None
        if mu is not None and len(mu)==len(ids) and len(ids):resid-=jac(d.x.ravel()).T@mu;comp=float(np.max(np.abs(mu*gap(d.x.ravel()))));adjusted=True
        for k,(lo,hi) in enumerate(bounds):
            if lo is not None and res.x[k]<=lo+1e-9 and resid[k]>0:resid[k]=0
            if hi is not None and res.x[k]>=hi-1e-9 and resid[k]<0:resid[k]=0
        refit_note=None
        if len(ids) and float(np.max(np.abs(resid)))>1e-6:
            _,raw_g=d.objective(d.x.ravel(),pred,gravity)
            refit_note=refit(d.x.ravel(),raw_g,jac(d.x.ravel()),gap(d.x.ravel()),bounds,margin=margin)
        c0=np.average(s.p,axis=0,weights=s.mass);cv=np.average(d.x[s.t].mean(1),axis=0,weights=s.vol*J)
        rows.append({'t':t,'support_load':close,'volume_ratio':float(np.dot(s.vol,J)/s.rest_volume),'min_J':float(J.min()),'volume_centroid_delta_m':((cv-c0)*d.radius).tolist(),'max_local_speed_m_s':float(np.max(np.linalg.norm((d.x-old)*d.radius/dt,axis=1))),'max_world_speed_m_s':float(np.max(np.linalg.norm(vel*d.radius,axis=1))),'numerical_gap_m':min_gap*d.radius,'uncertain_shrunk_boundary':int(uncertain),'violating_tets':len(bad),'constraint_count':len(ids),'optimizer_iterations':int(res.nit),'projected_residual_inf':float(np.max(np.abs(resid))),'contact_adjusted':adjusted,'independent_fixed_state_LP':refit_note,'complementarity':comp,'solver_success':bool(res.success),'approved_numerical_kkt':kkt_accepted,'approved_refitted_kkt':refit_accepted,'success':bool(res.success or kkt_accepted)})
    valid=[x for x in rows if x.get('success')];result={'scope':'single neutral mechanical specimen with fixed holder and moving rigid support; sampled-time numerical clearance (no continuous CCD, no paired/native case)','shape':shape,'sample_contact_margin_R':margin,'status':status,'n':n,'rate':rate,'valid_frames':len(valid),'requested_frames':round(duration*rate),'rows':rows,'end_boundary_check':boundary_contact_diagnostic(d.x,s.surface)}
    if valid:result.update(max_volume_error=max(abs(v['volume_ratio']-1) for v in valid),min_J=min(v['min_J'] for v in valid),worst_gap_m=min(v['numerical_gap_m'] for v in valid),uncertain_count=sum(v['uncertain_shrunk_boundary'] for v in valid),max_residual_inf=max(v['projected_residual_inf'] for v in valid),max_complementarity=max((v['complementarity'] or 0) for v in valid),kkt_equilibrium_steps=sum(v['approved_numerical_kkt'] for v in valid),refitted_equilibrium_steps=sum(v['approved_refitted_kkt'] for v in valid))
    return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--n',type=int,choices=[2,3],required=True);p.add_argument('--rate',type=int,choices=[60,120,240],required=True);p.add_argument('--duration',type=float,default=5.);p.add_argument('--shape',choices=['capsule','cylinder'],default='cylinder');p.add_argument('--sample-margin',type=float,choices=[0.,1e-7],default=0.);a1=p.parse_args();print(json.dumps(run(a1.n,a1.rate,a1.duration,a1.shape,a1.sample_margin),allow_nan=False))

