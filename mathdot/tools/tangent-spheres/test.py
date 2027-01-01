import json,time,math,numpy as np,mpmath as mp
from tangent_spheres import solve
mp.mp.dps=65
rng=np.random.default_rng(917651)
n=2300
def oracle(C,R):
    # Separate high-precision 4x4 lifted elimination, based on exact input floats.
    q=[[mp.mpf(float(x))-mp.mpf(float(C[0,j])) for j,x in enumerate(row)] for row in C]
    r=list(map(lambda v:mp.mpf(float(v)),R))
    M=mp.matrix([[2*v for v in ci]+[2*ri] for ci,ri in zip(q,r)])
    w=mp.matrix([sum(v*v for v in ci)-ri*ri for ci,ri in zip(q,r)])
    try:A=mp.lu_solve(M,w);B=mp.lu_solve(M,mp.matrix([1]*4))
    except ZeroDivisionError:return None
    sig=[1,1,1,-1]
    a=sum(sig[i]*B[i]**2 for i in range(4));b=2*sum(sig[i]*A[i]*B[i] for i in range(4))-1;g=sum(sig[i]*A[i]**2 for i in range(4))
    if a==0:
        zs=[] if b==0 else [-g/b]
    else:
        D=b*b-4*a*g
        zs=[] if D<0 else [(-b+mp.sqrt(D))/(2*a),(-b-mp.sqrt(D))/(2*a)]
    out=[]
    for z in zs:
        X=A+B*z
        if X[3]<=0:continue
        if max(abs(mp.sqrt(sum((X[j]-q[i][j])**2 for j in range(3)))-X[3]-r[i]) for i in range(4))>mp.mpf('1e-35'):continue
        out.append(np.array([float(X[j]+mp.mpf(float(C[0,j]))) for j in range(3)]+[float(X[3])]))
    return out
def arr(result):
    return [np.r_[s.center,s.radius] for s in result.solutions]
def dist(a,b):
    return float(np.linalg.norm(a-b)/max(1.,np.linalg.norm(b)))
def compare(a,b,tol=1e-5):
    if b is None:return None
    return (max((min((dist(x,y) for y in a),default=float('inf')) for x in b),default=0),max((min((dist(x,y) for y in b),default=float('inf')) for x in a),default=0))
cases=[]
for i in range(n):
    x=rng.uniform(-4,4,3);rad=rng.uniform(.02,2.0);rr=rng.uniform(.01,1.5,4)
    u=rng.normal(size=(4,3))
    if i<200:u[:,2]*=1e-5
    elif i<400:u[:,2]*=1e-8
    u/=np.linalg.norm(u,axis=1,keepdims=True)
    C=x+(rad+rr)[:,None]*u
    # 300 arbitrary sets for no/2-root behavior and overlap cases.
    if i>=2000:C=rng.uniform(-2,2,(4,3));rr=rng.uniform(.1,3,4)
    cases.append((C,rr))
stats=dict(n=n,oracle_cases=0,oracle_two=0,oracle_none=0,conclusive_misses=0,conclusive_extras=0,max_error=0.,uncertain=0,ill=0,rank=0,ok=0,no=0,issues=[],candidate_tests=0)
tt=time.perf_counter()
for i,(C,R) in enumerate(cases):
    b=oracle(C,R)
    if b is None:continue
    a=solve(C,R);aa=arr(a)
    stats['oracle_cases']+=1;stats['oracle_two']+=len(b)==2;stats['oracle_none']+=len(b)==0
    if a.status=='ok':stats['ok']+=1
    elif a.status=='no_valid_root':stats['no']+=1
    elif a.status=='uncertain':stats['uncertain']+=1
    elif a.status=='ill_conditioned':stats['ill']+=1
    else:stats['rank']+=1
    miss,extra=compare(aa,b)
    if a.status in ['ok','no_valid_root']:
        if miss>1e-5:stats['conclusive_misses']+=1
        if extra>1e-5:stats['conclusive_extras']+=1
        if miss>1e-5 or extra>1e-5:stats['issues'].append([i,a.status,len(aa),len(b),miss,extra])
        if math.isfinite(miss) and math.isfinite(extra):stats['max_error']=max(stats['max_error'],miss,extra)
    if aa:
        for s in aa:
            err=max(abs(np.linalg.norm(s[:3]-C,axis=1)-s[3]-R));assert err<1e-7*max(1,s[3]),(i,err)
            stats['candidate_tests']+=1
print('oracle elapsed',time.perf_counter()-tt,flush=True)
# Transform invariance for ordinary well-conditioned outputs and exact inputs.
inv=[]
for C,R in cases[500:800]:
    ref=arr(solve(C,R))
    for s in [1e-10,1e-3,1e3,1e10]:
        shift=np.array([100.,-5.,32.])*s
        a=solve(C*s+shift,R*s)
        got=[np.r_[(p[:3]-shift)/s,p[3]/s] for p in arr(a)]
        err=compare(got,ref)
        inv.append(max(err))
stats['invariance_cases']=len(inv);stats['invariance_max']=max(inv)
# Explicit statuses; obstacle test with each baseline solution center as a forbidden sphere.
C,R=cases[650]
ref=solve(C,R);obs=solve(C,R,obstacle_centers=[p.center for p in ref.solutions],obstacle_radii=[.01]*len(ref.solutions))
stats['obstacle']=dict(before=len(ref.solutions),after=len(obs.solutions),status=obs.status)
stats['degenerate']={
 'duplicate':solve([[0,0,0],[0,0,0],[1,0,0],[0,1,0]],[1]*4).status,
 'nested':solve([[0,0,0]]*4,[1,2,1,1]).status,
 'identical':solve([[0,0,0]]*4,[1]*4).status,
 'negative':solve([[0,0,0]]*4,[1,-1,1,1]).status,
 'inconsistent':solve([[0,0,0],[1,0,0],[2,0,0],[3,0,0]],[1]*4).status,
 'nonfinite':solve([[0,0,0],[1,0,0],[2,0,0],[float('nan'),0,0]],[1]*4).status}
# Well-conditioned direct 4x4 solve, no roots/validation timed separately so honest.
def direct(C,R):
    c=C-C[:1];m=np.c_[2*c,2*R]; rhs=(c*c).sum(1)-R*R
    A,B=np.linalg.solve(m,np.c_[rhs,np.ones(4)]).T
    j=np.array([1,1,1,-1])
    aa=np.dot(B*B,j);bb=2*np.dot(A*B,j)-1;cc=np.dot(A*A,j)
    D=bb*bb-4*aa*cc
    if D<0:return []
    z=-.5*(bb+math.copysign(math.sqrt(D),bb))
    out=[]
    for t in [z/aa,cc/z]:
        x=A+B*t;x[:3]+=C[0]
        if x[3]>0 and max(abs(np.linalg.norm(x[:3]-C,axis=1)-R-x[3]))<1e-9*max(1,x[3]):out.append(x)
    return out
bc=cases[500:1500]
def tm(f):
    ts=[]
    for j in range(3):
        t=time.perf_counter();[f(C,R) for C,R in bc];ts.append(1000*(time.perf_counter()-t))
    return float(np.median(ts))
stats['bench_1k_ms']={'guarded_svd':tm(solve),'simple_direct':tm(direct)}
stats['direct_vs_svd_regular_max']=max(max(compare(direct(C,R),arr(solve(C,R)))) for C,R in bc)
# Permutation invariance (normal cases), scales spanning 300 orders.
perms=[]
for C,R in cases[600:800]:
    perm=rng.permutation(4)
    perms.append(max(compare(arr(solve(C[perm],R[perm])),arr(solve(C,R)))))
stats['permutation_cases']=len(perms);stats['permutation_max']=max(perms)
ext=[]
for C,R in cases[700:720]:
    ref=arr(solve(C,R))
    for sc in [1e-150,1e150]:
        a=solve(C*sc,R*sc)
        ext.append(max(compare([v/sc for v in arr(a)],ref)))
stats['extreme_scale_cases']=len(ext);stats['extreme_scale_max']=max(ext)
# Check obstacle culls one root while preserving another on a 2-root scene.
for C,R in cases[400:]:
    a=solve(C,R)
    if len(a.solutions)!=2:continue
    small,large=a.solutions
    v=np.array(large.center)-np.array(small.center);nrm=np.linalg.norm(v)
    if nrm==0:continue
    oc=np.asarray(large.center)+.99*large.radius*v/nrm
    b=solve(C,R,obstacle_centers=[oc],obstacle_radii=[large.radius*.001])
    if len(b.solutions)==1 and b.solutions[0]==small:
        stats['selective_obstacle']={'before':2,'after':1};break
else:raise AssertionError('no selective obstacle witness')
# Precision loss due huge world offsets means explicit failure instead of silently
# delivering mispositioned sphere. Here the four input positions are themselves
# lost to binary64 rounding, rank deficient (not recoverable by Decimal).
stats['precision_lost']=solve(np.full((4,3),1e30)+cases[700][0],cases[700][1]).status
assert stats['conclusive_misses']==stats['conclusive_extras']==0
assert stats['invariance_max']<1e-5 and stats['permutation_max']<1e-5 and stats['extreme_scale_max']<1e-5

print(json.dumps(stats,indent=2))
