#!/usr/bin/env python3
"""Independent transient FEM test of a single neutral elastomer hemisphere.

Uses the static reference's closed tetrahedra and hyperelastic energy, with
inertial-world implicit Euler and objective Green-strain viscous dissipation.
No engine code, no character geometry. This is a numerical reference candidate,
not an accepted judge: verify time/space/optimizer convergence and all contact
requirements before comparing with native. No paired-pad contact/cylinder yet.
"""
from __future__ import annotations
import argparse
import json
import math
import numpy as np
from scipy.optimize import minimize
from neutral_static_reference import Specimen, boundary_contact_diagnostic, contact_area
from neutral_pair_symmetry_reference import bounds_for as symmetric_pair_bounds


def smooth(a,b,t):
    x=np.clip((t-a)/(b-a),0.,1.)
    return float(x*x*(3-2*x))


def history(scene,t,radius):
    max_angle={'standing':0,'lean75':75,'inverted':180,'backward_tilt':-45,
               'facing_down':90,'front_press':0,'sudden_stop':0,
               'side_press':0,'release':0}.get(scene)
    if max_angle is None:raise ValueError('unknown single-specimen scenario')
    angle=math.radians(max_angle)*(smooth(.3,1.3,t)-smooth(3.,4.2,t))
    c,s=math.cos(angle),math.sin(angle)
    rot=np.array([[1.,0.,0.],[0.,c,-s],[0.,s,c]])
    shift=np.zeros(3)
    if scene=='sudden_stop':
        u=np.clip((t-.3)/.2,0.,1.)
        shift[2]=(.35*.2*(u**3-.5*u**4)+.35*np.clip(t-.5,0.,.5))/radius
    close=smooth(.3,2.,t)-smooth(3.,4.2,t)
    plane=(1+.002/radius-(.027/.065)*close) if scene=='front_press' else None
    return angle,rot,shift,plane


def dev_gram(F):
    C=F.transpose(0,2,1)@F
    mean=np.trace(C,axis1=1,axis2=2)/3.
    return C-mean[:,None,None]*np.eye(3)


class DynamicSpecimen:
    def __init__(self,n,radius,anchor,dt,slip=.5,mu=700,density=1000,bulk=50,lag=.012,method='be',slide_damping='none'):
        self.s=Specimen(n,radius,anchor,bulk)
        self.dt=dt; self.slip=slip; self.mu=mu; self.density=density; self.lag=lag
        self.inertial=density*radius**2/(mu*dt**2)
        self.grav_scale=density*9.81*radius/mu
        self.radius=radius
        self.x=self.s.p.copy()
        self.world=self.x.copy();self.vel=np.zeros_like(self.x)
        self.cprev=dev_gram(self.s.deformation(self.x)[0])
        self.method=method
        self.prev_world=None;self.prev_vel=None;self.prev_c=None
        self.active_inertial=self.inertial
        self.active_c=self.cprev
        self.active_rate=1/self.dt
        self.slide_damping=slide_damping
        # Declared separate holder-interface sensitivity, not calibrated
        # material truth: Kelvin-Voigt dashpot parallel to the tangential
        # spring. The rigid translating mode's approximate physical
        # stiffness is anchor*mu*R*sum(area), mass density*R^3*sum(mass).
        self.slide_omega=math.sqrt(anchor*mu*np.sum(self.s.area)/(density*radius**2*np.sum(self.s.mass)))
        self.slide_lag={'none':0.,'material':lag,'half-critical':1/self.slide_omega,'critical':2/self.slide_omega}[slide_damping]
        self.prev_local=None
        self.active_slide=self.x.copy()

    def objective(self,flat,pred,pull):
        s=self.s;x=flat.reshape(-1,3)
        elastic,gradient=s.objective(flat,pull)
        g=gradient.reshape(-1,3)
        residual=x-pred
        inertial=.5*self.active_inertial*np.sum(s.mass[:,None]*residual**2)
        g+=self.active_inertial*s.mass[:,None]*residual
        if self.lag:
            F,_,_=s.deformation(x)
            # Viscous incremental potential in the deviatoric Green strain.
            # eta=mu*lag, eta/(4dt)*|dev(C-Cprev)|^2 in physical units;
            # derivative wrt F = eta/dt F dev(C-Cprev). A rigid rotation
            # has C=I, so it creates no false viscous strain.
            dC=dev_gram(F)-self.active_c
            viscous=self.lag*self.active_rate/4*np.sum(s.vol[:,None,None]*dC*dC)
            P=self.lag*self.active_rate*(F@dC)
            local=((P@s.inv.transpose(0,2,1))*s.vol[:,None,None]).transpose(0,2,1)
            np.add.at(g,s.t[:,0],-local.sum(axis=1))
            for j in range(3):np.add.at(g,s.t[:,j+1],local[:,j])
        else:viscous=0.
        if self.slide_lag:
            # Holder tangential displacement viscosity independent of bulk
            # tissue shear; only nodes on the base have nonzero area.
            delta=x[:,:2]-self.active_slide[:,:2]
            coeff=s.anchor*self.slide_lag*self.active_rate
            interface=.5*coeff*np.sum(s.area[:,None]*delta*delta)
            g[:,:2]+=coeff*s.area[:,None]*delta
        else:interface=0.
        return float(elastic+inertial+viscous+interface),g.ravel()

    def step(self,scene,t,strict=False):
        s=self.s
        angle,rot,shift,plane=history(scene,t,self.radius)
        # Previous inertial world velocity is retained when holder rotates.
        # Transform the unconstrained predicted world point to current local
        # frame; the Euclidean inertial norm is rotation invariant. No
        # fictitious-force approximation or hardcoded motion response.
        # Conventional BDF2 applied to both position and velocity. The
        # eliminated acceleration is 9/(4h²)*(w1-predictor); the
        # material strain rate is 3/(2h)*(C1-(4C0-Cminus)/3).
        # At the prescribed stop's velocity discontinuity use one-sided
        # backward Euler on the crossing/first following step.
        event_restart=scene=='sudden_stop' and 1.-1e-10<=t<=1.+self.dt+1e-10
        bdf=self.method=='bdf2' and self.prev_world is not None and not event_restart
        if bdf:
            predworld=(4*self.world-self.prev_world)/3+self.dt*(8*self.vel-2*self.prev_vel)/9
            self.active_inertial=2.25*self.inertial
            self.active_c=(4*self.cprev-self.prev_c)/3
            self.active_slide=(4*self.x-self.prev_local)/3
            self.active_rate=1.5/self.dt
        else:
            predworld=self.world+self.dt*self.vel
            self.active_inertial=self.inertial
            self.active_c=self.cprev
            self.active_slide=self.x
            self.active_rate=1/self.dt
        pred=(predworld-shift)@rot
        pull=np.array([0,1-math.cos(angle),math.sin(angle)])*self.grav_scale
        pair=scene in ('side_press','release')
        side=None
        if pair:
            close=smooth(.3,2.,t)-smooth(3.,3.12 if scene=='release' else 4.2,t)
            initial=2.08+.002/self.radius
            side=initial+(1.04-initial)*close
            bounds,violations=symmetric_pair_bounds(s,side,self.slip)
            if violations:raise ValueError('paired holder slip cannot geometrically fit this plate position')
        else:
            bounds=[(0,plane) if j%3==2 else (None,None) for j in range(self.x.size)]
            for i in s.base:
                bounds[3*i+2]=(0,0)
                for a in range(2):bounds[3*i+a]=(s.p[i,a]-self.slip,s.p[i,a]+self.slip)
        res=minimize(self.objective,self.x.ravel(),args=(pred,pull),jac=True,method='L-BFGS-B',bounds=bounds,
                     options={'maxiter':350 if strict else 150,'ftol':1e-13 if strict else 2e-11,
                              'gtol':1e-8 if strict else 1e-6,'maxls':35})
        prev_local=self.x
        self.x=res.x.reshape(-1,3)
        F,_,J=s.deformation(self.x)
        if np.min(J)<=.05:raise RuntimeError('invalid element crossed continuation region')
        new_world=self.x@rot.T+shift
        new_vel=(3*new_world-4*self.world+self.prev_world)/(2*self.dt) if bdf else (new_world-self.world)/self.dt
        self.prev_world=self.world;self.prev_vel=self.vel;self.prev_c=self.cprev
        self.prev_local=prev_local
        self.vel=new_vel
        self.world=new_world
        self.cprev=dev_gram(F)
        pg=res.jac.copy()
        for i,(lo,hi) in enumerate(bounds):
            if lo is not None and res.x[i]<=lo+1e-9 and pg[i]>0:pg[i]=0
            if hi is not None and res.x[i]>=hi-1e-9 and pg[i]<0:pg[i]=0
        pm=np.linalg.norm(pg.reshape(-1,3),axis=1)/s.mass
        free=np.array([not (lo is not None and hi is not None and lo==hi) for lo,hi in bounds])
        free_mass=np.repeat(s.mass,3)[free]
        free_residual=pg[free]/free_mass
        c0=np.average(s.p,axis=0,weights=s.mass)
        c=np.average(self.x,axis=0,weights=s.mass)
        cv=np.average(self.x[s.t].mean(axis=1),axis=0,weights=s.vol*J)
        ratio=np.linalg.norm(self.x[s.edges[:,1]]-self.x[s.edges[:,0]],axis=1)/s.rest_edges
        vel=np.linalg.norm((self.x-prev_local)*self.radius/self.dt,axis=1)
        direction=np.array([0,-math.cos(angle),math.sin(angle)])
        result=dict(t=float(t),angle_deg=math.degrees(angle),shift_m=(shift*self.radius).tolist(),
                    integrator_step='bdf2' if bdf else 'backward_euler',
                    volume_ratio=float(np.dot(s.vol,J)/s.rest_volume),min_J=float(J.min()),
                    centroid_delta_m=((c-c0)*self.radius).tolist(),
                    volume_centroid_delta_m=((cv-c0)*self.radius).tolist(),
                    hanger_ratio=float(np.max(self.x@direction)/np.max(s.p@direction)),
                    stretch_top5_mean=float(np.sort(ratio)[-max(1,math.ceil(.05*len(ratio))):].mean()),
                    displacement_max_m=float(np.max(np.linalg.norm(self.x-s.p,axis=1))*self.radius),
                    local_speed_max_m_s=float(vel.max()),
                    force_residual_inf=float(np.max(np.abs(pg))),
                    force_residual_per_mass_max=float(pm.max()),
                    force_residual_per_mass_rms=float(np.sqrt(np.average(pm**2,weights=s.mass))),
                    force_residual_free_dof_rms=float(np.sqrt(np.average(free_residual**2,weights=free_mass))),
                    optimizer_iterations=int(res.nit),success=bool(res.success),
                    min_free_z_m=float(np.min(self.x[np.setdiff1d(np.arange(len(self.x)),s.base),2])*self.radius),
                    penetration_m=max(0.,float(np.max(self.x[:,2])-plane))*self.radius if plane is not None else None)
        if pair:
            result.update(median_clearance_m=max(0.,float(1.08-self.x[:,0].max()))*2*self.radius,
                          outer_penetration_m=max(0.,float(1.08-side-self.x[:,0].min()))*self.radius,
                          medial_penetration_m=max(0.,float(self.x[:,0].max()-1.08))*self.radius,
                          side_m=side*self.radius,
                          extent_y_m=float(np.ptp(self.x[:,1])*self.radius),
                          extent_z_m=float(np.ptp(self.x[:,2])*self.radius),
                          outer_plate_footprint_contains_all=bool(np.all(np.abs(self.x[:,1])<=2) and np.all(self.x[:,2]<=2)))
        return result


def drive(n,radius,anchor,rate,scene,duration,strict=False,method='be',pair_slip=None,trajectory=None,slide_damping='none'):
    pair=scene in ('side_press','release')
    if pair and pair_slip not in (.5,1.25):raise ValueError('explicit pair-slip required')
    if not pair and pair_slip is not None:raise ValueError('pair-slip only applies to pair scenes')
    d=DynamicSpecimen(n,radius,anchor,1/rate,slip=pair_slip if pair else .5,method=method,slide_damping=slide_damping)
    if pair:
        _,violations=symmetric_pair_bounds(d.s,1.04,pair_slip)
        if violations:return {'status':'GEOMETRICALLY_INFEASIBLE','scope':'symmetric pair only',
                              'max_unavoidable_violation_m':max(v[1] for v in violations)*radius,'pair_slip':pair_slip}
    rows=[]
    local_history=[d.x.copy()] if trajectory else None
    world_history=[d.world.copy()] if trajectory else None
    velocity_history=[d.vel.copy()] if trajectory else None
    frames={}
    for i in range(1,round(duration*rate)+1):
        row=d.step(scene,i/rate,strict);rows.append(row)
        if trajectory:
            local_history.append(d.x.copy());world_history.append(d.world.copy());velocity_history.append(d.vel.copy())
        if pair and i in (round(2.8*rate),round(3.2*rate)):
            low=1.08-row['side_m']/radius
            frames[str(row['t'])]={'medial':contact_area(d.x[:,[1,2,0]],d.s.dome,1.08,radius),
                                   'outer':contact_area(d.x[:,[1,2,0]]*np.array([1,1,-1]),d.s.dome,-low,radius),
                                   'boundary':boundary_contact_diagnostic(d.x,d.s.surface)}
    end=1. if scene=='sudden_stop' else (0. if scene=='standing' else (3.12 if scene=='release' else 4.2))
    stable=None
    final_com=np.array(rows[-1]['centroid_delta_m'])
    centroids=np.array([x['centroid_delta_m'] for x in rows])
    com_vel=np.linalg.norm(np.diff(np.vstack((np.zeros((1,3)),centroids)),axis=0)*rate,axis=1)
    for i,row in enumerate(rows):
        if row['t']>=end and i+math.ceil(.5*rate)<=len(rows) and max(a['local_speed_max_m_s'] for a in rows[i:])<.001 and np.max(com_vel[i:])<.001 and np.max(np.linalg.norm(centroids[i:]-final_com,axis=1))<.001:
            stable=row['t']-end;break
    if trajectory:
        # local and world positions are dimensionless, world velocity in R/s.
        np.savez_compressed(trajectory,time=np.arange(len(local_history))/rate,
                            local=np.asarray(local_history),world=np.asarray(world_history),
                            velocity=np.asarray(velocity_history),rest=d.s.p,tets=d.s.t,surface=d.s.surface)
    result={'scope':('frictionless mirror-symmetric equal neutral pair; no general contact or native judge claim'
                     if pair else 'single mechanical specimen, independent transient model; no paired contacts, film, or native judge claim'),
            'n':n,'radius':radius,'anchor':anchor,'internal_rate':rate,'duration':round(duration*rate)/rate,'scene':scene,'strict':strict,'method':method,
            'viscous_lag_s':d.lag,'density_kg_m3':d.density,'shear_Pa':d.mu,'bulk_over_shear':50,'slip_per_axis_R':d.slip,
            'slide_damping_variant':slide_damping,'slide_lag_s':d.slide_lag,'approximate_rigid_slider_omega_rad_s':d.slide_omega,
            'max_volume_error':max(abs(x['volume_ratio']-1) for x in rows),'minimum_J':min(x['min_J'] for x in rows),
            'max_displacement_m':max(x['displacement_max_m'] for x in rows),'max_local_speed_m_s':max(x['local_speed_max_m_s'] for x in rows),
            'max_force_residual_inf':max(x['force_residual_inf'] for x in rows),'max_mass_weighted_rms_residual':max(x['force_residual_per_mass_rms'] for x in rows),
            'nonconverged_steps':sum(not x['success'] for x in rows),'rest_after_motion_s':stable,
            'settling_scope':'all later local speeds/centroid speeds <1mm/s and centroid offset from final <1mm, at least .5s',
            'final_boundary_check':boundary_contact_diagnostic(d.x,d.s.surface),'rows':rows}
    if pair:result['paired_contact_frames']=frames
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--n',type=int,choices=range(2,7),required=True)
    p.add_argument('--radius',type=float,choices=[.065,.10],default=.065)
    p.add_argument('--anchor',type=float,choices=[.2,8.],default=.2)
    p.add_argument('--rate',type=int,choices=[60,120,240,480,960,1920],default=120)
    p.add_argument('--scene',choices=['standing','lean75','inverted','backward_tilt','facing_down','front_press','sudden_stop','side_press','release'],required=True)
    p.add_argument('--duration',type=float,default=5.)
    p.add_argument('--strict',action='store_true')
    p.add_argument('--method',choices=['be','bdf2'],default='be')
    p.add_argument('--pair-slip',type=float,choices=[.5,1.25])
    p.add_argument('--trajectory',help='optional actual numeric trajectory NPZ, positions in R units')
    p.add_argument('--slide-damping',choices=['none','material','half-critical','critical'],default='none',
                   help='explicit holder-interface sensitivity, not calibrated physical reference')
    a=p.parse_args()
    if not 0<a.duration<=10:p.error('duration must be in (0,10]')
    print(json.dumps(drive(a.n,a.radius,a.anchor,a.rate,a.scene,a.duration,a.strict,a.method,a.pair_slip,a.trajectory,a.slide_damping),allow_nan=False))

if __name__=='__main__':main()
