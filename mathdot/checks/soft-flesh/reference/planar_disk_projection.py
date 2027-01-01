#!/usr/bin/env python3
'''Neutral planar interface: closest point in intersection of two disks and
up to three halfplanes. Ordinary 2D active-set enumeration; double numerical
QA vs SLSQP, not shader/CCD/physical solver. Infeasible or uncertain refuses.
'''
import math,itertools,json,numpy as np
from scipy.optimize import minimize

def unit(v):return v/np.linalg.norm(v)
def perp(v):return np.array([-v[1],v[0]])
def projection(desired,disks,planes,tol=1e-10):
    x=np.asarray(desired,float);ds=[(np.asarray(c,float),float(r)) for c,r in disks];hs=[]
    if len(ds)>2 or len(planes)>3 or not np.isfinite(x).all():return None,'bad_input',0
    for c,r in ds:
        if not np.isfinite(c).all() or not np.isfinite(r) or r<0:return None,'bad_disk',0
    for a,b in planes:
        a=np.asarray(a,float);b=float(b);norm=np.linalg.norm(a)
        if not np.isfinite(a).all() or not np.isfinite(b):return None,'bad_plane',0
        if norm<=1e-14:
            if b>tol:return None,'axially_incompatible',0
            continue
        hs.append((a/norm,b/norm))
    def feasible(y):return all(np.linalg.norm(y-c)<=r+tol for c,r in ds) and all(n@y>=b-tol for n,b in hs)
    if feasible(x):return x.copy(),'interior',1
    cands=[]
    # If closest point is on precisely one active boundary, it is the
    # perpendicular projection to that line or radial projection to circle.
    for n,b in hs:cands.append(x+n*(b-n@x))
    for c,r in ds:
        v=x-c;L=np.linalg.norm(v)
        if L>1e-14:cands.append(c+r*v/L)
        elif r==0:cands.append(c.copy())
        else:
            # At circle center the distance to all boundary points ties.
            # Candidate arbitrary representative; other active boundaries
            # supply intersections if one representative is infeasible.
            cands.append(c+np.array([r,0.]))
    for (n,b),(q,d) in itertools.combinations(hs,2):
        A=np.stack([n,q]);det=np.linalg.det(A)
        if abs(det)>1e-14:cands.append(np.linalg.solve(A,[b,d]))
    for n,b in hs:
        for c,r in ds:
            s=b-n@c;rad=r*r-s*s
            if rad>=-tol*max(1.,r*r):
                u=math.sqrt(max(0.,rad));mid=c+s*n;cands.extend([mid+u*perp(n),mid-u*perp(n)])
    for (c,r),(d,s) in itertools.combinations(ds,2):
        v=d-c;l=np.linalg.norm(v)
        if l<=1e-14:continue # equal-center nested or coincident disks handled above
        if l>r+s+tol or l<abs(r-s)-tol:continue
        q=(r*r-s*s+l*l)/(2*l);v=v/l;rad=r*r-q*q
        if rad>=-tol*max(1.,r*r):
            u=math.sqrt(max(0.,rad));mid=c+q*v;cands.extend([mid+u*perp(v),mid-u*perp(v)])
    candidates=[v for v in cands if np.isfinite(v).all() and feasible(v)]
    if not candidates:return None,'infeasible_or_uncertain',len(cands)
    y=min(candidates,key=lambda v:float(np.dot(v-x,v-x)))
    return y,'boundary',len(cands)

def oracle(desired,disks,planes,seed):
    con=[]
    for c,r in disks:
        con.append({'type':'ineq','fun':lambda y,c=c,r=r:r*r-np.sum((y-c)**2),'jac':lambda y,c=c:-2*(y-c)})
    for n,b in planes:con.append({'type':'ineq','fun':lambda y,n=n,b=b:n@y-b,'jac':lambda y,n=n:n})
    res=minimize(lambda y:.5*np.dot(y-desired,y-desired),seed,jac=lambda y:y-desired,method='SLSQP',constraints=con,options={'ftol':1e-13,'maxiter':300});return res

def dykstra(x,disks,planes,n):
    # Established alternating projection with correction terms; fixed
    # iteration count comparator only, same convex set and known feasible.
    x=x.copy();corrections=[np.zeros(2) for _ in range(len(disks)+len(planes))]
    for _ in range(n):
        k=0
        for c,r in disks:
            y=x+corrections[k];v=y-c;L=np.linalg.norm(v);q=c+v*min(1.,r/max(L,1e-30));corrections[k]=y-q;x=q;k+=1
        for a,b in planes:
            y=x+corrections[k];q=y+a*max(0.,b-a@y);corrections[k]=y-q;x=q;k+=1
    return x

def tests():
    rng=np.random.default_rng(20270101);passed=0;unresolved=0;maxerr=0.;maxobj=0.;maxviol=0.;interior=0;maxc=0;near=[];candidate_failed=0;oracle_failed=0;own_feasible=0;dyk={k:{'max_error':0.,'max_violation':0.,'violation_gt_1e_6':0,'sq_errors':[]} for k in [8,32,128]}
    for i in range(3500):
        # Construct a feasible known point in both disks and all halfplanes.
        seed=rng.uniform(-1,1,2);ds=[]
        for j in range(2):
            c=seed+rng.uniform(-1,1,2);r=np.linalg.norm(seed-c)+rng.uniform(.02,1.);ds.append((c,r))
        hs=[]
        for j in range(i%4):
            n=unit(rng.normal(size=2));b=n@seed-rng.uniform(.01,.8);hs.append((n,b))
        desired=rng.uniform(-3,3,2);a,status,nc=projection(desired,ds,hs);truth=oracle(desired,ds,hs,seed);maxc=max(maxc,nc)
        if a is None:
            candidate_failed+=1;unresolved+=1;continue
        own_feasible+=1
        for k,rec in dyk.items():
            q=dykstra(desired,ds,hs,k);e=float(np.linalg.norm(q-a));vv=max([0.]+[float(np.linalg.norm(q-c)-r) for c,r in ds]+[float(b-n@q) for n,b in hs]);rec['max_error']=max(rec['max_error'],e);rec['max_violation']=max(rec['max_violation'],vv);rec['violation_gt_1e_6']+=int(vv>1e-6);rec['sq_errors'].append(e*e)
        if not truth.success:oracle_failed+=1;unresolved+=1;continue
        err=np.linalg.norm(a-truth.x);obj=abs(np.dot(a-desired,a-desired)-np.dot(truth.x-desired,truth.x-desired));maxerr=max(maxerr,err);maxobj=max(maxobj,obj);viol=max([0.]+[float(np.linalg.norm(a-c)-r) for c,r in ds]+[float(b-n@a) for n,b in hs]);maxviol=max(maxviol,viol);passed+=int(err<=2e-6 and viol<=1e-9);interior+=int(status=='interior')
    # Geometrically infeasible and exact tangent/boundary controls.
    tests=[('disjoint_disks',[(np.array([0.,0.]),1.),(np.array([2.01,0.]),1.)],[],False),('tangent_disks',[(np.array([0.,0.]),1.),(np.array([2.,0.]),1.)],[],True),('parallel_contradiction',[(np.array([0.,0.]),2.)],[(np.array([1.,0.]),.1),(np.array([-1.,0.]),.1)],False),('disk_tangent_line',[(np.array([0.,0.]),1.)],[(np.array([1.,0.]),1.)],True),('axial_wall',[(np.array([0.,0.]),1.)],[(np.zeros(2),.1)],False),('zero_radius',[(np.array([.2,.3]),0.),(np.zeros(2),1.)],[],True)]
    for name,ds,hs,expected in tests:
        a,s,nc=projection(np.array([1.5,.7]),ds,hs);assert (a is not None)==expected;near.append({'name':name,'admitted':a is not None,'status':s,'point':a.tolist() if a is not None else None})
    return {'scope':'3500 known feasible neutral planar cases (two disks/up to three unit halfplanes), numerical double, no exact predicates or native result','seed':20270101,'oracle_compared':3500-unresolved,'unresolved_or_oracle_failed':unresolved,'agreement_within_2e_6':passed,'max_position_error':maxerr,'max_squared_objective_gap':maxobj,'max_constraint_violation':maxviol,'desired_inside_among_oracle_success':interior,'own_candidate_feasible':own_feasible,'own_candidate_failed':candidate_failed,'oracle_failed':oracle_failed,'dykstra_fixed_cycles':{k:{**{j:w for j,w in a.items() if j!='sq_errors'},'rms_error':float(np.sqrt(np.mean(a['sq_errors'])))} for k,a in dyk.items()},'max_candidate_count':maxc,'controls':near}
if __name__=='__main__':print(json.dumps(tests(),indent=2,allow_nan=False))
