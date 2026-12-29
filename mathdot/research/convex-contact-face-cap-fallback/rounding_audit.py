# Additional source expression audit for moderate shifted, nonparallel charts.
from witness_final import *
def dot32(a,b):
    return f32(f32(f32(a[0]*b[0])+f32(a[1]*b[1]))+f32(a[2]*b[2]))
def normalize32(x):
    l=f32(math.sqrt(dot32(x,x)))
    return tuple(f32(v/l) for v in x)
r=random.Random(999471)
stats=collections.Counter(); minsep=math.inf
for j in range(144):
    na=17+r.randrange(32);nb=17+r.randrange(32)
    A=regular(na,1.,r.uniform(-math.pi,math.pi))
    Bp=regular(nb,1.,r.uniform(-math.pi,math.pi),(r.uniform(-.7,.7),r.uniform(-.7,.7)))
    n=(r.uniform(-.008,.008),r.uniform(-.008,.008),-1.)
    axis=normalize32((r.uniform(-.006,.006),r.uniform(-.006,.006),-1.))
    d=.04 if j%4<3 else 1e-10
    origin=(float([0,16,256,1024][j%4]),float([0,-8,-128,-512][(j//4)%4]),0.)
    B=B_from_chart(Bp,n,d)
    # Deliberately force empty fallback entry to stress candidate; not claim actual legacy output.
    status,contacts,_=candidate(A,B,n,d,axis,False,origin)
    stats[status]+=1
    for a,b in contacts:
        va,vb=dot32(axis,a),dot32(axis,b)
        normal=normalize32(n)
        # Exact source comparison (without FMA) and callback's candidate normal flip convention.
        assert va<vb
        delta=tuple(f32(y-x) for x,y in zip(a,b))
        assert dot32(normal,delta)>0
        minsep=min(minsep,vb-va);stats["contact_pairs"]+=1
# Actual planar axis source comparison is exact on native chart z (axis=(0,0,-1));
# all candidate stored pairs have strictly positive exact depth verified by witness.
print(json.dumps({"statuses":stats,"minimum_source_dot_separation":minsep},indent=2))
