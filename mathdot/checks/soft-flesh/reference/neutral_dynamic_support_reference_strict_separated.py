#!/usr/bin/env python3
'''Fixed-holder neutral mechanical FEM transient support test. Uses ordinary
BDF2 incremental energy with SLSQP contact inequalities and numerical all-tet
witness refinement. Reference candidate only, not engine or exact CCD.
'''
from __future__ import annotations
import argparse,json,math,sys,numpy as np
from scipy.optimize import minimize
from strict_frame_gate import strict_trial_gate,reject
from frozen_active_set_newton import newton_attempt
from frozen_bounded_active_set import bounded_attempt
from frozen_separated_newton import separated_attempt
from pathlib import Path
from neutral_dynamic_reference import DynamicSpecimen,dev_gram,smooth
from neutral_static_reference import boundary_contact_diagnostic
from neutral_support_reference import segment_tet_distance,cylinder_tet_violations
from slanted_support_witness import capsule,cylinder,a,r,hs

def sample_key(ids,w):
    return tuple(sorted((int(j),round(float(i),9)) for j,i in zip(ids,w) if i>1e-9))

def save_snapshot(path,d,trial,pred,gravity,bounds,ids,weights,cids,cw,center,axis,margin,multipliers,gate,old,olddev,prev,vel,prev_vel,prev_dev):
    f,g=d.objective(trial.ravel().copy(),pred,gravity)
    np.savez_compressed(path,trial=trial,old=old,olddev=olddev,prev=prev,vel=vel,prev_vel=prev_vel,prev_dev=prev_dev,pred=pred,gravity=gravity,center=center,axis=axis,margin=margin,ids=ids,weights=weights,catalog_ids=cids,catalog_weights=cw,objective=f,gradient=g,lo=np.array([np.nan if lo is None else lo for lo,hi in bounds]),hi=np.array([np.nan if hi is None else hi for lo,hi in bounds]),optimizer_multipliers=multipliers,gate_json=json.dumps(gate,allow_nan=False),active_inertial=d.active_inertial,active_rate=d.active_rate,active_c=d.active_c,active_slide=d.active_slide)

def run(n,rate,duration,shape,margin=0.,capture_dir=None):
    if shape!='cylinder':raise ValueError('strict reference currently supports cylinder only')
    dt=1/rate;d=DynamicSpecimen(n,.065,.2,dt,method='bdf2');s=d.s;fn=cylinder
    bounds=[(0,None) if j%3==2 else (None,None) for j in range(d.x.size)]
    for i in s.base:
        bounds[3*i+2]=(0,0)
        for j in range(2):bounds[3*i+j]=(s.p[i,j]-.5,s.p[i,j]+.5)
    nodes=np.arange(len(d.x));node_ids=np.repeat(nodes[:,None],4,axis=1);node_w=np.zeros((len(nodes),4));node_w[:,0]=1
    ids=node_ids.copy();weights=node_w.copy();rows=[];gravity=np.zeros(3);status='TRANSIENT_CANDIDATE';prev=d.x.copy();vel=np.zeros_like(d.x);prev_vel=vel.copy();prev_dev=d.cprev.copy();catalog={}
    for i in range(1,round(duration*rate)+1):
        t=i/rate;close=smooth(.3,2.,t)-smooth(3.,4.2,t);center=np.array([0.,-1.55+close,.45])
        old=d.x.copy();olddev=d.cprev.copy();trial=old.copy()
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
        keys={sample_key(a,b) for a,b in zip(ids,weights)};retry=False;gate=reject('unresolved_refinement');newton_report=None;bounded_report=None;separated_report=None
        for refine in range(8):
            def gap(flat):return fn(np.einsum('nk,nkj->nj',weights,flat.reshape(-1,3)[ids]),center,a)[0]-margin
            def jac(flat):
                points=np.einsum('nk,nkj->nj',weights,flat.reshape(-1,3)[ids]);g=fn(points,center,a)[1];out=np.zeros((len(ids),flat.size));ri=np.arange(len(ids))
                for k in range(4):
                    for j in range(3):out[ri,ids[:,k]*3+j]+=weights[:,k]*g[:,j]
                return out
            if len(ids):res=minimize(d.objective,trial.ravel().copy(),args=(pred,gravity),jac=True,method='SLSQP',bounds=bounds,constraints=[{'type':'ineq','fun':gap,'jac':jac}],options={'maxiter':500 if retry else 150,'ftol':1e-12 if retry else 1e-9})
            else:res=minimize(d.objective,trial.ravel().copy(),args=(pred,gravity),jac=True,method='L-BFGS-B',bounds=bounds,options={'maxiter':150,'ftol':2e-11,'gtol':1e-6})
            trial=res.x.reshape(-1,3).copy()
            for ids0,w0 in zip(ids,weights):
                if np.count_nonzero(w0)>1:
                    catalog[(tuple(map(int,ids0)),tuple(map(float,w0)))]=(ids0.copy(),w0.copy())
            cids=[p[0] for p in catalog.values()];cw=[p[1] for p in catalog.values()]
            gate=strict_trial_gate(d,trial,pred,gravity,bounds,cids,cw,center,a,margin)
            if gate['accept']:break
            if gate.get('violating_tets',0)>0:
                bad,badw,uncertain,_,_=cylinder_tet_violations(trial[s.t],center,a)
                add=[]
                for k,bid in enumerate(bad):
                    key=sample_key(s.t[bid],badw[k])
                    if key not in keys:keys.add(key);add.append(k)
                if not add:break
                ids=np.concatenate([ids,s.t[bad[add]]]);weights=np.concatenate([weights,badw[add]])
                continue
            if gate['reason'] in ('kkt_unresolved','lp_unresolved') and not retry and len(ids):
                # Numerical starting-point heuristic only, never an admission relaxation.
                # Snap a near bound in the direction of the local negative gradient.
                # Fixed 1e-8 dimensionless seed radius is the declared existing sample
                # tolerance; the actual active-bound acceptance tolerance stays 1e-9.
                _,grad=d.objective(trial.ravel().copy(),pred,gravity)
                seed=trial.ravel().copy()
                for k,(lo,hi) in enumerate(bounds):
                    if lo is not None and hi is not None and lo==hi:continue
                    if lo is not None and 0<=seed[k]-lo<=1e-8 and grad[k]>0:seed[k]=lo
                    elif hi is not None and 0<=hi-seed[k]<=1e-8 and grad[k]<0:seed[k]=hi
                trial=seed.reshape(-1,3).copy()
                retry=True;continue
            if retry and gate['reason']=='kkt_unresolved' and len(ids):
                newton_report,repaired=newton_attempt(d,trial,pred,gravity,bounds,ids,weights,cids,cw,center,a,margin,np.asarray(getattr(res,'multipliers',[]),float))
                if repaired is not None and newton_report.get('accept'):
                    trial=repaired
                    gate=strict_trial_gate(d,trial,pred,gravity,bounds,cids,cw,center,a,margin)
                # Preserve the original path. Bounded correction is a distinct fallback
                # only after the old Newton attempt failed on a physically admissible KKT refusal.
                if repaired is None and gate['reason']=='kkt_unresolved':
                    multipliers=np.asarray(getattr(res,'multipliers',[]),float)
                    if capture_dir and i==150:
                        save_snapshot(Path(capture_dir)/'separated-driver-frame150.npz',d,trial,pred,gravity,bounds,ids,weights,cids,cw,center,a,margin,multipliers,gate,old,olddev,prev,vel,prev_vel,prev_dev)
                    bounded_report,repaired=bounded_attempt(d,trial,pred,gravity,bounds,ids,weights,cids,cw,center,a,margin,multipliers)
                    if repaired is not None and bounded_report.get('accept'):
                        trial=repaired
                        gate=strict_trial_gate(d,trial,pred,gravity,bounds,cids,cw,center,a,margin)
                    # Final specialized ordinary fallback: only fresh, exactly inactive
                    # contacts and nonfixed bounds on the unchanged original full gate.
                    if repaired is None:
                        fresh= strict_trial_gate(d,trial,pred,gravity,bounds,cids,cw,center,a,margin)
                        if fresh.get('reason')=='kkt_unresolved' and fresh.get('near_contacts')==0 and fresh.get('active_bounds')==0:
                            if capture_dir and i==240:
                                save_snapshot(Path(capture_dir)/'separated-driver-frame240.npz',d,trial,pred,gravity,bounds,ids,weights,cids,cw,center,a,margin,multipliers,fresh,old,olddev,prev,vel,prev_vel,prev_dev)
                            separated_report,repaired=separated_attempt(d,trial,pred,gravity,bounds,cids,cw,center,a,margin)
                            if repaired is not None and separated_report.get('accept'):
                                trial=repaired
                                gate=strict_trial_gate(d,trial,pred,gravity,bounds,cids,cw,center,a,margin)
            break
        new_vel=(trial-old)/dt if i==1 else (3*trial-4*old+prev)/(2*dt)
        if gate['accept']:
            F,_,J=s.deformation(trial);new_dev=dev_gram(F)
            c0=np.average(s.p,axis=0,weights=s.mass);cv=np.average(trial[s.t].mean(1),axis=0,weights=s.vol*J)
            if not np.isfinite(np.r_[new_vel.ravel(),new_dev.ravel(),cv,c0]).all():
                gate=reject('nonfinite_derived_history')
        assert np.array_equal(d.x,old) and np.array_equal(d.cprev,olddev)
        row=dict(t=t,support_load=close,optimizer_success=bool(res.success),optimizer_message=str(res.message),optimizer_iterations=int(res.nit),constraint_count=len(ids),catalog_count=len(catalog),retry=retry,refinement=refine+1,gate=gate,success=bool(gate['accept']))
        if newton_report is not None:row['newton_report']=newton_report
        if bounded_report is not None:row['bounded_report']=bounded_report
        if separated_report is not None:row['separated_report']=separated_report
        if not gate['accept']:
            if capture_dir:
                save_snapshot(Path(capture_dir)/('separated-driver-refused-%03d.npz'%i),d,trial,pred,gravity,bounds,ids,weights,cids,cw,center,a,margin,np.asarray(getattr(res,'multipliers',[]),float),gate,old,olddev,prev,vel,prev_vel,prev_dev)
            rows.append(row);status='STRICT_REFUSAL';print(json.dumps(row,allow_nan=False),file=sys.stderr,flush=True);break
        row.update(volume_centroid_delta_m=((cv-c0)*d.radius).tolist(),max_local_speed_m_s=float(np.max(np.linalg.norm((trial-old)*d.radius/dt,axis=1))),max_world_speed_m_s=float(np.max(np.linalg.norm(new_vel*d.radius,axis=1))))
        rows.append(row)
        d.x=trial.copy();prev=old;prev_vel=vel;vel=new_vel;prev_dev=olddev;d.cprev=new_dev
        print(json.dumps(row,allow_nan=False),file=sys.stderr,flush=True)
    valid=[x for x in rows if x['success']]
    result=dict(scope='strict sampled-time numerical cylinder reference, no CCD or native guarantee',status=status,n=n,rate=rate,margin_R=margin,requested_frames=round(duration*rate),valid_frames=len(valid),rows=rows,end_boundary_check=boundary_contact_diagnostic(d.x,s.surface))
    if valid:
        result.update(max_volume_error=max(abs(v['gate']['volume_ratio']-1) for v in valid),min_J=min(v['gate']['min_J'] for v in valid),max_stationarity=max(v['gate']['stationarity_inf'] for v in valid),max_complementarity=max(v['gate']['complementarity'] for v in valid),min_sample_gap_R=min(v['gate']['min_physical_sample_gap_R'] for v in valid),min_buffered_gap_R=min(v['gate']['min_buffered_sample_gap_R'] for v in valid),optimizer_non_success=sum(not v['optimizer_success'] for v in valid),max_catalog=max(v['catalog_count'] for v in valid))
    return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--n',type=int,choices=[2,3],required=True);p.add_argument('--rate',type=int,choices=[60,120,240],required=True);p.add_argument('--duration',type=float,default=5.);p.add_argument('--shape',choices=['cylinder'],default='cylinder');p.add_argument('--sample-margin',type=float,choices=[0.,1e-7],default=0.);p.add_argument('--capture-dir',default=None);a1=p.parse_args();print(json.dumps(run(a1.n,a1.rate,a1.duration,a1.shape,a1.sample_margin,a1.capture_dir),allow_nan=False))

