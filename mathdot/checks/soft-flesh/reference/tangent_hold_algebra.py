#!/usr/bin/env python3
'''Neutral mechanical orthogonal spring solve: mathematical QA only.
No native implementation or material calibration. Given a unit normal n,
use the eigenbasis of H = h_t I +(h_n-h_t) n n^T. The original scalar
hold is the h_t=h_n case; native glide=0 must retain its old scalar path
rather than assume reassociation is bit-identical in float32.
'''
import json,numpy as np

def step(x,v,f,n,ht,hn,dt,lag,drag):
    # Frozen tangent frame, nonnegative restoring/damping coefficients.
    # Same implicit damping structure as scalar hold, expanded as rank-one.
    vn=n*np.dot(n,v+dt*f);xn=n*np.dot(n,x)
    vt=v+dt*f-vn;xt=x-xn
    a=1+dt*drag;scale=dt*(dt+lag)
    speed=(vt-dt*ht*xt)/(a+scale*ht)+(vn-dt*hn*xn)/(a+scale*hn)
    return x+dt*speed,speed

def cylindrical_chart(q, R, ht, hn):
    # Axis z; rest point (R,0,0). Valid local angular chart |theta|<pi,
    # positive radius, fixed exact cylindrical support. Intrinsic tangential
    # displacement is (R*theta,z). Normal displacement is radial difference.
    rho=np.hypot(q[0],q[1]);theta=np.arctan2(q[1],q[0]);z=q[2]
    if rho<=1e-8*R or abs(theta)>np.pi-1e-5:raise ValueError('singular chart')
    radial=np.array([q[0],q[1],0.])/rho;azimuth=np.array([-radial[1],radial[0],0.]);axis=np.array([0.,0.,1.])
    energy=.5*hn*(rho-R)**2+.5*ht*((R*theta)**2+z*z)
    grad=hn*(rho-R)*radial+ht*R*R*theta/rho*azimuth+ht*z*axis
    return energy,grad

def clip_intrinsic(q,R,cap):
    theta=np.arctan2(q[1],q[0]);rho=np.hypot(q[0],q[1]);s=np.array([R*theta,q[2]])
    length=np.linalg.norm(s)
    if length>cap:s*=cap/length
    return np.array([rho*np.cos(s[0]/R),rho*np.sin(s[0]/R),s[1]])

def main():
    rng=np.random.default_rng(20270101);max_rel=0.;max_abs=0.;legacy=0.;normal_error=0.
    for _ in range(12000):
        n=rng.normal(size=3);n/=np.linalg.norm(n);x=rng.normal(size=3)*.05;v=rng.normal(size=3);f=rng.normal(size=3)*10
        hn=10**rng.uniform(0,5);ht=hn*rng.uniform(.01,1);dt=1/rng.choice([20,30,60,120,240,480]);lag=rng.uniform(0,.1);drag=rng.uniform(0,10)
        H=ht*np.eye(3)+(hn-ht)*np.outer(n,n);A=np.eye(3)*(1+dt*drag)+dt*(dt+lag)*H
        expected=np.linalg.solve(A,v+dt*f-dt*H@x);_,s=step(x,v,f,n,ht,hn,dt,lag,drag);error=np.linalg.norm(expected-s);max_abs=max(max_abs,error);max_rel=max(max_rel,error/max(np.linalg.norm(expected),1e-12));
        scalar=(v+dt*f-dt*hn*x)/(1+dt*(dt+lag)*hn+dt*drag);_,eq=step(x,v,f,n,hn,hn,dt,lag,drag);legacy=max(legacy,np.linalg.norm(eq-scalar));normal_error=max(normal_error,abs(np.dot(s-scalar,n)))
    # Fixed frame conservative spring and ordinary implicit integration:
    # discrete mechanical energy must be nonincreasing absent external force.
    energy_increase=0.;cases=0
    for _ in range(100):
        n=rng.normal(size=3);n/=np.linalg.norm(n);x=rng.normal(size=3)*.05;v=rng.normal(size=3);hn=10**rng.uniform(0,5);ht=hn*rng.uniform(.01,1);dt=1/rng.choice([20,30,60,120]);H=ht*np.eye(3)+(hn-ht)*np.outer(n,n)
        def energy(x,v):return .5*(v@v+x@H@x)
        for i in range(100):
            e=energy(x,v);x,v=step(x,v,np.zeros(3),n,ht,hn,dt,0.,0.);energy_increase=max(energy_increase,energy(x,v)-e);cases+=1
    # A tangent plane is not a curved support. For a radial support cylinder
    # R and one-radius tangential shift, gap=sqrt(R²+s²)-R=.4142 R.
    r=.32; s=.065; tangent_departure=np.hypot(r,s)-r
    # Cylindrical fixed-support coordinates keep the radial offset exactly
    # while limiting intrinsic travel. This is not a general curved or
    # blended support and not yet a time-stepping rule.
    fd_error=0.;radial_change=0.;cap_excess=0.
    for _ in range(10000):
        R=rng.uniform(.05,.5);theta=rng.uniform(-1.2,1.2);rho=R*rng.uniform(.5,1.5);z=rng.uniform(-R,R)
        q=np.array([rho*np.cos(theta),rho*np.sin(theta),z]);ht=rng.uniform(1,100);hn=rng.uniform(100,1000)
        E,g=cylindrical_chart(q,R,ht,hn);d=rng.normal(size=3);d/=np.linalg.norm(d);delta=R*1e-6
        fd=(cylindrical_chart(q+delta*d,R,ht,hn)[0]-cylindrical_chart(q-delta*d,R,ht,hn)[0])/(2*delta)
        fd_error=max(fd_error,abs(fd-g@d)/max(1.,abs(fd),abs(g@d)));cap=.4*R
        p=clip_intrinsic(q,R,cap);radial_change=max(radial_change,abs(np.hypot(*p[:2])-rho));cap_excess=max(cap_excess,np.hypot(R*np.arctan2(p[1],p[0]),p[2])-cap)
    assert max_rel<1e-9 and normal_error<1e-10 and energy_increase<1e-9 and fd_error<1e-6 and radial_change<1e-12 and cap_excess<1e-12
    print(json.dumps({'scope':'fixed-frame mechanical spring, mathematical comparison only','random_matrix_cases':12000,'max_rel_speed_error':max_rel,'max_abs_speed_error':max_abs,'equal_hold_reassociation_abs':legacy,'normal_component_error':normal_error,'zero_force_energy_steps':cases,'max_energy_increase':energy_increase,'tangent_plane_curve_example':{'radius_m':r,'tangent_shift_m':s,'outward_gap_m':tangent_departure},'cylindrical_chart_qa':{'cases':10000,'max_relative_gradient_error':fd_error,'max_radius_change_m':radial_change,'max_cap_excess_m':cap_excess},'limits':'changing normal, nonlinear skin, collision, active cap, pose and finite precision not tested; native legacy path unchanged'},indent=2))
if __name__=='__main__':main()
