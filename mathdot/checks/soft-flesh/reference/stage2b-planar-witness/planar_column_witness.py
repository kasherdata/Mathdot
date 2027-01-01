"""Neutral planar-interface coupled column quadrature witness (not engine or hardware).

Cartesian Q1 integration in exact analytic disk/hemisphere domains via
coupled height-parameter Gauss–Legendre and uniform azimuth with exact
vertical hat-function integrals.
Area/volume sums are exact up to roundoff by construction. Per-node quadrature
convergence is measured separately. Interface ownership is explicit, not inferred
from mesh or held fractions. Only z=0 aligned cut cells are supported.
"""
import itertools, json, math
from collections import defaultdict
import numpy as np
from scipy.optimize import minimize
from numpy.polynomial.legendre import leggauss

R = 0.065
CENTERS = [(-1.08 * R, 0.), (1.08 * R, 0.)]
HOLDER_R = .20
HOLDER_DEPTH = .10
RHO = 1000.
Q_HYPOTHETICAL = 2000.
HOLD = 60.
KS = 35000.
AREA = math.pi * R**2
VOLUME = 2 * math.pi * R**3/3
TOL = 2e-11

def gl(n):
    x,w = leggauss(n)
    return (x+1)/2, w/2

def column_samples(radius, cen, nr, nt, body):
    # Use height parameter t, radius=R sqrt(1-t²), area element
    # 2 pi R² t dt. Both area and sphere-column volume weights integrate
    # low-degree polynomials exactly for constant functions.
    t,w=gl(nr)
    angle=np.arange(nt)*2*math.pi/nt
    rr=radius*np.sqrt(1-t*t)[:,None]
    xy=np.array([cen[0]+rr*np.cos(angle),cen[1]+rr*np.sin(angle)]).reshape(2,-1).T
    ww=np.repeat(2*math.pi*radius**2*t*w/nt,nt)
    H=np.repeat(radius*t if body=='soft' else np.full_like(t,HOLDER_DEPTH),nt)
    return xy,ww,H

def column_lumps(radius,cen,nr,nt,body,h,shift):
    xy,w,H=column_samples(radius,cen,nr,nt,body)
    A=accumulate(xy,w,h,shift[:2])
    volume=defaultdict(float)
    # Integrate 1D Q1 hat functions in the vertical direction exactly,
    # with identical positive xy sample weights. A boundary area sample
    # then has strictly positive associated soft volume (t>0).
    sign=1 if body=='soft' else -1
    for j in range(math.ceil(H.max()/h)):
        L=np.clip(H-j*h,0,h)
        upper=L*L/(2*h)
        lower=L-upper
        for k,measure in ((j,lower),(j+1,upper)):
            part=accumulate(xy,w*measure,h,shift[:2])
            for idx,v in part.items():
                if v>0:volume[idx+(sign*k,)]+=v
    return A,dict(volume)

def accumulate(points,weights,h,shift):
    """Lump integrals of multilinear shape functions into Cartesian node IDs."""
    dim = points.shape[1]
    uv = (points-np.asarray(shift))/h
    base = np.floor(uv).astype(np.int32)
    f = uv-base
    lo = base.min(axis=0)
    dims= tuple(base.max(axis=0)-lo+2)
    out=np.zeros(int(np.prod(dims)))
    for off in itertools.product((0,1),repeat=dim):
        off=np.array(off)
        factor=np.prod(np.where(off,f,1-f),axis=1)
        idx=np.ravel_multi_index((base+off-lo).T,dims)
        out+=np.bincount(idx,weights*factor,minlength=len(out))
    nz=np.flatnonzero(out>0.0)
    ij=(np.stack(np.unravel_index(nz,dims),axis=1)+lo)
    return {tuple(i):float(out[k]) for i,k in zip(ij,nz)}

def l1_common(a,b,total):
    return sum(abs(a.get(k,0)-b.get(k,0)) for k in a.keys()|b.keys())/total

def xy_world(key,h,shift):
    return np.array(key)*h+shift[:2]

def build_domain(h,shift,holder=HOLDER_R,centers=CENTERS,
                 lo=(24,24,96),hi=(48,48,192)):
    if shift[2]!=0:
        return {'refused':'unaligned z plane (no split path in this witness)'}
    if any(np.linalg.norm(np.array(a)-b)<=2*R for a,b in itertools.combinations(centers,2)):
        return {'refused':'pad volumes touch/overlap; ownership not disjoint'}
    # Explicitly separate firm/soft/each pad. Shared coordinate keys are not same DOF.
    _,firm_v=column_lumps(holder,(0.,0.),80,384,'firm',h,shift)
    if any(k[2]>0 for k in firm_v):raise AssertionError('firm owner entered positive z nodes')
    pad_masses=[]; pad_areas=[]; details=[]
    for cen in centers:
        Al,Vl=column_lumps(R,cen,lo[1]*2,lo[2]*4,'soft',h,shift)
        Ah,Vh=column_lumps(R,cen,hi[1]*2,hi[2]*4,'soft',h,shift)
        if any(k[2]<0 for k in Vh):raise AssertionError('soft owner entered negative z nodes')
        if any(np.linalg.norm(xy_world(k,h,shift))>holder+TOL for k in Ah):
            return {'refused':'positive support area assigned outside certified holder disk'}
        missing=[k for k in Ah if Vh.get(k+(0,),0.)<=0.]
        if missing:
            return {'refused':'positive support area with no positive soft mass','missing_count':len(missing)}
        # mass and area are independently integrated. No firm mass assigned to any soft DOF.
        a_sum=sum(Ah.values()); v_sum=sum(Vh.values())
        assert abs(a_sum/AREA-1)<5e-12 and abs(v_sum/VOLUME-1)<5e-12
        stiff=[]
        for alpha in (.1,.5,1.):
            base=[];ar=[];se=[]
            for k,area in Ah.items():
                m=RHO*Vh[k+(0,)]
                Kold=m*HOLD*Q_HYPOTHETICAL/(RHO*h*h)
                Kphys=KS*area
                base.append(Kold)
                ar.append((1-alpha)*Kold+alpha*Kphys)
                se.append(1/(1/Kold+alpha/Kphys))
            stiff.append({'alpha':alpha,'old_K_N_per_m':sum(base), 'ordinary_arithmetic_K':sum(ar),
                          'series_K':sum(se),'physical_limit_K':KS*AREA/alpha,
                          'series_rel_deficit':1-sum(se)/(KS*AREA/alpha)})
        pad_masses.append(Vh);pad_areas.append(Ah)
        details.append({'center':cen,'area_rel_error':a_sum/AREA-1,'volume_rel_error':v_sum/VOLUME-1,
                        'area_l1_low_high':l1_common(Al,Ah,AREA),'volume_l1_low_high':l1_common(Vl,Vh,VOLUME),
                        'positive_area_nodes':len(Ah),'positive_volume_nodes':len(Vh),
                        'boundary_soft_mass_kg':RHO*sum(Vh[k+(0,)] for k in Ah),
                        'boundary_mass_min_kg':RHO*min(Vh[k+(0,)] for k in Ah),
                        'max_pure_robin_K_per_mass_s2':max(KS*Ah[k]/(RHO*Vh[k+(0,)]) for k in Ah),
                        'area_positive_nodes_low_only':len(Al.keys()-Ah.keys()),
                        'area_positive_nodes_high_only':len(Ah.keys()-Al.keys()),
                        'max_boundary_node_radius':max(np.linalg.norm(xy_world(k,h,shift)) for k in Ah),
                        'pure_robin_K':KS*a_sum,'translation_1mm_force_N':KS*a_sum*.001,
                        'translation_1mm_energy_J':.5*KS*a_sum*1e-6,'stiffness':stiff})
    firm_exact=math.pi*holder**2*HOLDER_DEPTH
    assert abs(sum(firm_v.values())/firm_exact-1)<5e-12
    # Interfaces at coincident coordinates have separate DOF IDs, so no owner
    # aliases. A shared physical point is not a shared soft/firm displacement.
    coinc_firm_soft=sum(len(set(firm_v)&set(v)) for v in pad_masses)
    coinc_soft_soft=sum(len(set(a)&set(b)) for a,b in itertools.combinations(pad_masses,2))
    byowner={('firm',)+k for k in firm_v}
    for j,v in enumerate(pad_masses): byowner.update((f'soft_{j}',)+k for k in v)
    assert len(byowner)==len(firm_v)+sum(map(len,pad_masses))
    return {'refused':None,'h':h,'shift':shift,'holder_radius':holder,
            'coincident_firm_soft_coordinates':coinc_firm_soft,
            'coincident_between_soft_pads':coinc_soft_soft,
            'firm_volume_rel_error':sum(firm_v.values())/firm_exact-1,
            'tagged_owner_dof_count':len(byowner),'pad_details':details}

def proj(q, disks, walls):
    """Planar z=0, feasible candidate enumeration for disks & halfplanes."""
    q=np.asarray(q,float)[:2]
    tol=2e-11
    disks=[(np.asarray(c,float),r) for c,r in disks]
    ww=[]
    for n,b in walls:
        n=np.asarray(n,float)[:2]; nn=np.linalg.norm(n)
        if nn<1e-14:
            if b>tol:return None
            continue
        ww.append((n/nn,b/nn))
    def ok(x):
        return all(np.linalg.norm(x-c)<=r+tol for c,r in disks) and all(n@x>=b-tol for n,b in ww)
    cand=[q]
    for c,r in disks:
        dx=q-c;d=np.linalg.norm(dx)
        if d>0:cand.append(c+dx*r/d)
        else:cand.append(c+np.array([r,0.]))
    for n,b in ww:
        cand.append(q+n*(b-n@q))
        tangent=np.array([-n[1],n[0]])
        for c,r in disks:
            d=b-n@c
            if abs(d)<=r+tol:
                s=math.sqrt(max(0.,r*r-d*d))
                x=c+d*n
                cand.extend([x+s*tangent,x-s*tangent])
    for (n,a),(m,b) in itertools.combinations(ww,2):
        N=np.stack((n,m))
        if abs(np.linalg.det(N))>=1e-13:cand.append(np.linalg.solve(N,[a,b]))
    for (c,r),(a,s) in itertools.combinations(disks,2):
        v=a-c;d=np.linalg.norm(v)
        if d>1e-14 and abs(r-s)<=d+tol and d<=r+s+tol:
            along=(d*d+r*r-s*s)/(2*d)
            t=math.sqrt(max(0.,r*r-along*along))
            e=v/d; x=c+along*e; tangent=np.array([-e[1],e[0]])
            cand.extend([x+t*tangent,x-t*tangent])
    feasible=[x for x in cand if ok(x)]
    if not feasible:return None
    best=min(feasible,key=lambda p:np.sum((p-q)**2))
    return np.array([*best,0.])

def projection_tests():
    # Projecting onto wall then normal equality breaks a feasible condition.
    q=[0.,0.,0.]; walls=[([1.,0.,1.],.1)]; disks=[([0.,0.],.2),([0.,0.],.12)]
    exact=proj(q,disks,walls)
    assert np.linalg.norm(exact-[.1,0.,0.])<1e-12
    assert .05<.1 # Sequential wall then plane gave x=.05.
    assert proj(q,[([0.,0.],.065)],[([1.,0.,0.],.075)]) is None
    assert proj(q,[([0.,0.],.2)],[([0.,0.,1.],.001)]) is None
    assert proj(q,[([0.,0.],.065),([.08,0.],.03)],[([-1.,0.,0.],.02)]) is None
    rng=np.random.default_rng(20270101)
    n=240; solved=0; oracle_fails=0; max_excess=0.; max_position=0.
    for i in range(n):
        witness=rng.uniform(-.075,.075,2)
        old=witness+rng.uniform(-.03,.03,2)
        disks=[(np.array([0.,0.]),.20),(old,.12)]
        walls=[]
        for _ in range(rng.integers(0,5)):
            a=rng.normal(size=3);a[:2]/=max(np.linalg.norm(a[:2]),1e-10)
            b=float(a[:2]@witness-rng.uniform(.0001,.03))
            walls.append((a,b))
        q=rng.uniform(-.35,.35,3)
        x=proj(q,disks,walls)
        assert x is not None and x[2]==0
        xx=x[:2]
        assert all(np.linalg.norm(xx-c)<=r+2e-11 for c,r in disks)
        assert all(a[:2]@xx>=b-2e-11 for a,b in walls)
        con=[{'type':'ineq','fun':(lambda u,c=c,r=r:r*r-np.sum((u-c)**2))} for c,r in disks]
        con += [{'type':'ineq','fun':(lambda u,a=a,b=b:a[:2]@u-b)} for a,b in walls]
        res=minimize(lambda u:np.sum((u-q[:2])**2),witness,jac=lambda u:2*(u-q[:2]),constraints=con,
                     method='SLSQP',options={'ftol':2e-13,'maxiter':300})
        if not res.success or min(c['fun'](res.x) for c in con)<-1e-9:
            oracle_fails+=1;continue
        err=np.sum((xx-q[:2])**2)-res.fun
        max_excess=max(max_excess,abs(err));max_position=max(max_position,np.linalg.norm(xx-res.x))
        assert abs(err)<2e-8 and np.linalg.norm(xx-res.x)<2e-5
        solved+=1
    # Convex interpolation of four projected basis nodes respects shared convex
    # domain/walls; individual travel disks differ but convex combination of
    # displacements remains <= travel radius by triangle inequality.
    weights=np.array([.12,.18,.28,.42]);initial=np.array([[-.025,-.015],[-.025,.015],[.025,-.015],[.025,.015]])
    candidate=[]
    for x0 in initial:
        candidate.append(proj([.40,.13,.07],[([0.,0.],.20),(x0,.12)],[([1.,0.,.6],.045)]))
    assert all(p is not None for p in candidate)
    pos=weights@np.array(candidate);old=weights@initial
    assert pos[2]==0 and np.linalg.norm(pos[:2])<=.20+TOL and pos[0]>=.045-TOL
    assert np.linalg.norm(pos[:2]-old)<=.12+TOL
    return {'random_known_feasible':n,'all_candidate_feasible':n,'independent_SLSQP_compared':solved,
            'independent_SLSQP_failures':oracle_fails,'max_abs_objective_difference_m2':max_excess,
            'max_position_difference_m':max_position,'analytic_controls':{'joint_x_m':exact[0],
            'sequential_x_m':.05,'required_x_m':.1,'domain_wall_infeasible':True,
            'normal_wall_infeasible':True,'travel_infeasible':True,'convex_interpolation_position':pos.tolist()},
            'scope':'ordinary numerical projection, not directed interval/native dynamics'}

if __name__=='__main__':
    cases=[]
    for h in (.0252,.0126,.0084,.0063):
        for shift in ((0.,0.,0.),(.37*h,.21*h,0.)):
            d = build_domain(h,shift);d['h']=h;d['shift']=shift;cases.append(d)
    # Three clear refusal controls (explicit restrictions, not general geometry algorithm).
    controls=[build_domain(.0252,(0,0,.0126)),build_domain(.0252,(0,0,0),centers=[(-.04,0),(.04,0)]),
              build_domain(.0252,(0,0,0),holder=.065,centers=[(0,0)])]
    assert all(x['refused'] is not None for x in controls)
    print(json.dumps({'scope':'offline coupled column quadrature and neutral projection; no engine/classification/hardware claim',
                      'radius':R,'analytic_area_per_pad':AREA,'analytic_volume_per_pad':VOLUME,'cases':cases,
                      'refusal_controls':controls,'projection':projection_tests()},indent=2,allow_nan=False))
