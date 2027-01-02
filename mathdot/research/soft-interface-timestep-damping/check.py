"""Linear rigid-translation Rayleigh toy, not FEM acceptance.
Uses original weak consistent cap uniform stiffness and pad mass.
No material damping in pure rigid translation; interface tau is sensitivity.
Initial x=67.6mm, v=0 arbitrary static release witness, NOT actual FEM release.
Compare exact flow, backward Euler, implicit midpoint (trapezoid on linear system).
All rates use identical physical coefficients; no parameter fitting.
"""
import math,json
m=.564953982993309;k=28.383732859031234
omega=math.sqrt(k/m);x0=.0676;v0=0.;T=11.8
def energy(x,v):return .5*(m*v*v+k*x*x)
def exact(x,v,h,c):
    g=c/(2*m);w=math.sqrt(omega**2-g*g);a=math.exp(-g*h)
    co=math.cos(w*h);si=math.sin(w*h)
    return a*(x*co+(v+g*x)*si/w),a*(v*co-(omega**2*x+g*v)*si/w)
def be(x,v,h,c):
    v1=(v-h*k*x/m)/(1+h*c/m+h*h*k/m)
    return x+h*v1,v1
def mid(x,v,h,c):
    vm=(v-.5*h*k*x/m)/(1+.5*h*c/m+.25*h*h*k/m)
    return x+h*vm,2*vm-v
def run(h,tau,method):
    c=tau*k;x=x0;v=v0
    init=energy(x,v);loss=0.;num=0.;res=0.;max_x=0.;max_v=0.;states=[]
    gamma=c/(2*m);w=math.sqrt(omega**2-gamma**2)
    if method=="BE":mod=1/math.sqrt((1+h*gamma)**2+(h*w)**2)
    elif method=="midpoint":mod=math.sqrt(((1-.5*h*gamma)**2+(.5*h*w)**2)/((1+.5*h*gamma)**2+(.5*h*w)**2))
    else:mod=math.exp(-gamma*h)
    fn={"BE":be,"midpoint":mid,"exact":exact}[method]
    for i in range(1,round(T/h)+1):
        q,u=fn(x,v,h,c);e=energy(q,u);prev=energy(x,v)
        if method=="BE":
            d=h*c*u*u;n=.5*(m*(u-v)**2+k*(q-x)**2)
        elif method=="midpoint":d=h*c*(.5*(v+u))**2;n=0.
        else:d=prev-e;n=0. # exact continuous dissipation, identity by integration
        loss+=d;num+=n;res=max(res,abs(e-prev+d+n))
        qe,ue=exact(x0,v0,i*h,c)
        max_x=max(max_x,abs(q-qe));max_v=max(max_v,abs(u-ue))
        states.append((i*h,q,u));x,v=q,u
    # Same observation length and analogous scalar speed/position tail;
    # not original full FEM COM/local criterion.
    rest=None
    for j,(t,q,u) in enumerate(states):
        if T-t>=.5 and all(abs(vv)<.001 and abs(qq-x)<.001 for _,qq,vv in states[j:]):
            rest=t;break
    return dict(hz=round(1/h),tau_s=tau,method=method,modal_decay_per_s=-math.log(mod)/h,
                physical_decay_per_s=gamma,initial_J=init,terminal_J=energy(x,v),
                physical_dissipation_J=loss,numerical_dissipation_J=num,
                relative_budget_residual=abs(init-energy(x,v)-loss-num)/init,
                max_step_budget_residual_J=res,max_position_error_m=max_x,max_speed_error_m_s=max_v,
                terminal_displacement_m=x,terminal_speed_m_s=v,scalar_observed_rest_s=rest)
out=dict(scope=__doc__,m_kg=m,k_N_m=k,omega_rad_s=omega,observation_s=T,
         cases=[run(1/hz,tau,method) for hz in [20,30,60,120] for tau in [0.,.012] for method in ["BE","midpoint","exact"]])
assert max(x["relative_budget_residual"] for x in out["cases"])<1e-11
assert max(x["max_step_budget_residual_J"] for x in out["cases"])<1e-12
assert max(abs(x["terminal_J"]-x["initial_J"]) for x in out["cases"] if x["method"]=="midpoint" and x["tau_s"]==0)<1e-12
print(json.dumps(out,indent=2,allow_nan=False))
