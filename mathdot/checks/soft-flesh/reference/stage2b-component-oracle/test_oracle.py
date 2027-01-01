"""Independent dense ordinary reference and transactional negative controls."""
import dataclasses
import json
import math
import numpy as np
from scipy.optimize import minimize,LinearConstraint
from component_oracle import Recipe,Step,State,advance,zero,BASE,UPPER

checks=0
results={'active_cases':[],'refusals':{}}
maxq=maxv=maxreaction=maxold=maxkkt=maxvkkt=0.
minspd=float('inf')

def check(b,msg):
    global checks
    checks+=1
    if not b:
        raise AssertionError(msg)

def dense_reference(r,s,old):
    """Independent 24x24 matrix, exact Q1 product Gram, direct dense solve + SLSQP."""
    mass=r.rho*r.h**3/8
    structural=math.floor(r.mount*r.h*r.h/(4*mass))*mass
    gram=np.empty((4,4))
    for i in range(4):
        for j in range(4):
            # Each dimension integrates [2 1;1 2]/6 over its unit interval.
            gram[i,j]=r.h*r.h*(1 if (i^j)&1 else 2)*(1 if (i^j)&2 else 2)/36
    Ks=np.linalg.inv(np.eye(4)/structural+r.alpha*np.linalg.inv(r.ks*gram))
    rate=[]
    for i in range(8):
        hold=math.floor(min(s.total_hold[i],500000))
        reach=min(s.reach_index[i],31)*.004
        norm2=float(sum(old.x[i,a]**2 for a in range(3)))
        taut=10000*min((norm2/(reach*reach))**2,20) if reach>0 else 0.
        rate.append(hold+taut)
    K=np.diag(np.repeat(np.array(rate)*mass,3))
    for a in (0,1):
        ids=[3*i+a for i in BASE]
        K[np.ix_(ids,ids)]+=Ks-np.eye(4)*structural
    # Remove exactly constrained hard normal coordinates, not a penalty.
    ids=[3*i+a for i in range(8) for a in range(3) if not (i in BASE and a==2)]
    K=K[np.ix_(ids,ids)]
    A=mass*(1+s.dt*s.drag)*np.eye(20)+s.dt*(s.dt+s.lag)*K
    x=old.x.reshape(-1)[ids]
    v=old.v.reshape(-1)[ids]
    b=mass*v+s.dt*(s.force+mass*s.pull).reshape(-1)[ids]-s.dt*K@x
    vstar=np.linalg.solve(A,b)
    qstar=x+s.dt*vstar
    # Independent constraints in native-order coordinates from physical rest position.
    rr=np.array([[(i>>2&1)*r.h,(i>>1&1)*r.h,(i&1)*r.h] for i in range(8)])
    ga=[];ba=[]
    def plane(i,n,bound):
        row=np.zeros(24)
        row[3*i:3*i+3]=n
        row=row[ids]
        b=bound-sum(n[a]*rr[i,a] for a in range(3))
        if np.any(row):
            ga.append(row);ba.append(b)
        elif b>0:
            raise RuntimeError('reference infeasible')
    for i in BASE:
        plane(i,(1,0,0),r.lo[0]);plane(i,(-1,0,0),-r.hi[0])
        plane(i,(0,1,0),r.lo[1]);plane(i,(0,-1,0),-r.hi[1])
    for i in UPPER:
        plane(i,(0,0,1),0.)
    for n,bound in s.planes:
        for i in range(8):
            plane(i,n,bound)
    G=np.array(ga);bounds=np.array(ba)
    if np.min(G@qstar-bounds)>=0:
        q=qstar
    else:
        # SLSQP is ordinary dense constrained optimization, not candidate active-set solver.
        length=r.h
        mat=A/mass
        star=qstar/length
        def objective(y):
            d=y-star
            return .5*d@mat@d
        def jac(y):
            return mat@(y-star)
        sol=minimize(objective,x/length,jac=jac,method='SLSQP',constraints=[LinearConstraint(G,bounds/length,np.full(len(bounds),np.inf))],options={'ftol':1e-14,'maxiter':500})
        check(sol.success,f'independent SLSQP not converged: {sol.message}')
        q=sol.x*length
        check(np.min(G@q-bounds)>=-1e-10,'dense reference feasibility')
    ref=zero()
    ref.x.reshape(-1)[ids]=q
    vfree=(q-x)/s.dt
    # Independent reference uses near-equality rows at dense solution and
    # solves the ordinary unilateral velocity minimization with SLSQP.
    at_contact=np.abs(G@q-bounds)<1e-8
    if np.any(at_contact):
        Ga=G[at_contact]
        if np.min(Ga@vfree)<0:
            scale=max(1.,np.max(np.abs(vfree)))
            V=Ga
            mat=A/mass
            star=vfree/scale
            def objective_v(y):
                d=y-star
                return .5*d@mat@d
            sol=minimize(objective_v,np.zeros(20),jac=lambda y:mat@(y-star),method='SLSQP',constraints=[LinearConstraint(V,np.zeros(len(V)),np.full(len(V),np.inf))],options={'ftol':1e-14,'maxiter':500})
            check(sol.success,f'independent velocity SLSQP: {sol.message}')
            check(np.min(V@sol.x)>=-1e-10,'dense reference velocity feasibility')
            vfree=sol.x*scale
    ref.v.reshape(-1)[ids]=vfree
    ref.reaction=-s.dt*(s.force[list(BASE),2]+mass*s.pull[list(BASE),2])
    return ref,rate

def make_step(r,dt=.002,lag=.003,drag=2.):
    m=r.rho*r.h**3/8
    raw_struct=r.mount*r.h*r.h/(4*m)
    hold=np.array([raw_struct+(100+20*i) if i in BASE else (100+30*i) for i in range(8)],dtype=float)
    # Fractional hold demonstrates preserved old floor split.
    hold+=.37
    return Step(dt,lag,drag,np.zeros((8,3)),np.zeros((8,3)),hold,np.array([1+i%5 for i in range(8)]))

def same_bytes(a,b):
    return a.x.tobytes()==b.x.tobytes() and a.v.tobytes()==b.v.tobytes() and a.reaction.tobytes()==b.reaction.tobytes()

def accepted(label,r,s,old,expect_active=None,check_old=False):
    global maxq,maxv,maxreaction,maxold,minspd,maxkkt,maxvkkt
    out=zero()
    status,info=advance(r,s,old,out)
    check(status=='ok',f'{label} candidate refused {status}')
    ref,rate=dense_reference(r,s,old)
    q=float(np.max(np.abs(out.x-ref.x)))
    v=float(np.max(np.abs(out.v-ref.v)))
    reaction=float(np.max(np.abs(out.reaction-ref.reaction)))
    maxq=max(maxq,q);maxv=max(maxv,v);maxreaction=max(maxreaction,reaction)
    minspd=min(minspd,info['min_spd']);maxkkt=max(maxkkt,info['stationarity']);maxvkkt=max(maxvkkt,info['velocity_stationarity'])
    check(q<5e-8,f'{label} dense position error {q}')
    check(v<5e-5,f'{label} dense velocity error {v}')
    check(reaction==0,'normal reaction not identical')
    check(np.all(out.x[list(BASE),2]==0) and np.all(out.v[list(BASE),2]==0),'normal exact')
    if expect_active is not None:
        check((info['active']>0)==expect_active,f'{label} active count {info["active"]}')
    if check_old:
        m=r.rho*r.h**3/8
        for i in UPPER:
            # Existing scalar shader point update without contact, using actual lag.
            v_native=(old.v[i]+s.dt*(s.force[i]/m+s.pull[i])-s.dt*rate[i]*old.x[i])/(1+s.dt*s.drag+s.dt*(s.dt+s.lag)*rate[i])
            expected=old.x[i]+s.dt*v_native
            delta=max(float(np.max(np.abs(out.x[i]-expected))),float(np.max(np.abs(out.v[i]-v_native))))
            maxold=max(maxold,delta)
            check(delta<2e-13,'unselected upper scalar mismatch')
    if info['active']>0:
        results['active_cases'].append({'label':label,'active':info['active'],'iterations':info['iterations'],'position_delta':q,'velocity_delta':v,'stationarity':info['stationarity'],'complementarity':info['complementarity'],'minimum_primal_residual':info['primal'],'velocity_active':info['velocity_active'],'velocity_stationarity':info['velocity_stationarity'],'velocity_iterations':info['velocity_iterations']})
    return out

def refused(label,r,s,old,expected=None):
    out=State(np.full((8,3),7.),np.full((8,3),-8.),np.full(4,9.))
    before=out.copy()
    status,_=advance(r,s,old,out)
    check(status!='ok',f'{label} unexpected success')
    if expected is not None:
        check(status in expected,f'{label} wrong refusal {status}')
    check(same_bytes(out,before),'refusal modified output')
    results['refusals'][label]=status

def main():
    rng=np.random.default_rng(1043)
    inactive=0
    for h in (1/64,1/32,1/16):
        for alpha in (.1,.5,1.):
            r=Recipe(h=h,alpha=alpha)
            for dt in (1/1200,1/800,1/480):
                for _ in range(5):
                    old=zero()
                    old.x[:]=rng.uniform(-.004,.004,(8,3))
                    old.v[:]=rng.uniform(-.08,.08,(8,3))
                    old.x[list(BASE),2]=0
                    old.v[list(BASE),2]=0
                    s=make_step(r,dt,lag=float(rng.uniform(.0001,.003)),drag=float(rng.uniform(0.,6.)))
                    s.force[:]=rng.uniform(-.02,.02,(8,3))
                    s.pull[:]=rng.uniform(-4.,4.,(8,3))
                    accepted('seeded inactive',r,s,old,False,True)
                    inactive+=1
    r=Recipe();s=make_step(r);old=zero()
    # One actual static side plane: right base node 6 forced beyond exact wall.
    # Plane x <= h+delta; binary delta keeps contacted coordinate representable.
    delta=1/1024
    wall=((-1.,0.,0.),-(r.h+delta))
    s.planes=(wall,);s.force[6,0]=4.
    out=accepted('one planar side wall',r,s,old,True)
    check(out.x[6,0]==delta,'active boundary not exact')
    check(out.v[6,0]<=0.,'active wall velocity inward')
    # Simultaneous right and top constraints different tangent axes.
    s=make_step(r)
    s.planes=(wall,((0.,-1.,0.),-(r.h+delta)))
    s.force[6,:2]=4.
    out=accepted('two side planes',r,s,old,True)
    check(out.v[6,0]<=0 and out.v[6,1]<=0,'two active wall velocities')
    # Upper active contact against holder top.
    s=make_step(r);s.force[7,2]=-100.
    out=accepted('upper contact holder top',r,s,old,True)
    check(out.v[7,2]>=0,'upper contact inward velocity')
    # Finite support edge is solved as one additional attachment inequality.
    small=dataclasses.replace(r,hi=(r.h+delta,.125,0.))
    s=make_step(small);s.force[6,0]=4.
    accepted('finite holder edge',small,s,old,True)
    # Already-active wall and an outward external force, exact start.
    s=make_step(r);s.planes=(wall,);s.force[6,0]=4.
    at=zero();at.x[6,0]=delta
    accepted('already active wall',r,s,at,True)
    # Oblique static plane inactive, exact rational endpoint verification.
    s=make_step(r)
    s.planes=(((math.sqrt(.5),math.sqrt(.5),0.),-.1),)
    accepted('oblique plane inactive',r,s,old,False,True)
    s=make_step(r);w=math.sqrt(.5)
    s.planes=(((-w,-w,0.),-2*w*r.h-delta),)
    s.force[6,:2]=4.
    refused('active oblique plane',r,s,old,{'active_oblique','endpoint'})
    # Fail-closed: hard normal contradiction, holder-edge contradiction,
    # travel limit, unsupported friction/NaN/mass/material, wrong normal.
    s=make_step(r);s.planes=(((0.,0.,1.),delta),)
    refused('hard normal contradiction',r,s,old,{'initial','contradiction'})
    s=make_step(small);s.planes=(((1.,0.,0.),small.hi[0]+delta),)
    refused('edge contradiction',small,s,old,{'initial','contradiction'})
    too_far=dataclasses.replace(r,travel=1/65536)
    s=make_step(too_far);s.force[6,0]=4.
    refused('active travel not solved',too_far,s,old,{'endpoint'})
    outside=zero();outside.x[6,0]=2*delta
    refused('initial holder edge violation',small,make_step(small),outside,{'initial'})
    s=make_step(r);s.friction=.2
    refused('unsupported active friction',r,s,old,{'material'})
    bad=old.copy();bad.x[0,2]=1e-9
    refused('nonzero hard normal',r,make_step(r),bad,{'normal'})
    s=make_step(r);s.force[0,0]=np.nan
    refused('nonfinite force',r,s,old,{'state'})
    s=make_step(r);s.total_hold[0]=500000.
    refused('saturated structural split',r,s,old,{'hold'})
    s=make_step(r);s.total_hold[0]=0.
    refused('uncertified positive structural hold',r,s,old,{'hold'})
    rzero=dataclasses.replace(r,alpha=0)
    refused('zero glide exact legacy dispatch',rzero,make_step(rzero),old,{'legacy'})
    tiny=dataclasses.replace(r,h=1e-6)
    refused('small mass floor',tiny,make_step(tiny),old,{'mass'})
    # More simultaneous active constraints than the bounded solver allows.
    s=make_step(r);s.planes=(wall,((0.,-1.,0.),-(r.h+delta)))
    s.force[2,1]=4.;s.force[4,0]=4.;s.force[6,:2]=4.;
    s.force[3,1]=4.;s.force[5,0]=4.;s.force[7,:2]=4.
    # Additional downward wall forces create holder contacts > rank cap.
    s.force[list(UPPER),2]=-100.
    refused('active cardinality cap',r,s,old,{'active_cap','rank'})
    bad_out=zero()
    bad_out.v.flags.writeable=False
    before=bad_out.copy()
    status,_=advance(r,make_step(r),old,bad_out)
    check(status=='output','invalid output shape/writeability refused')
    check(same_bytes(bad_out,before),'invalid output partially changed')
    results['refusals']['read-only output transaction']='output'
    results.update(checks=checks,inactive_cases=inactive,max_position_delta_m=maxq,max_velocity_delta_m_s=maxv,max_normal_reaction_impulse_delta_Ns=maxreaction,max_unselected_old_scalar_delta=maxold,min_spd_eigenvalue=minspd,max_kkt_stationarity=maxkkt,max_velocity_kkt_stationarity=maxvkkt)
    print(json.dumps(results,indent=2,sort_keys=True))

if __name__=='__main__':
    main()
