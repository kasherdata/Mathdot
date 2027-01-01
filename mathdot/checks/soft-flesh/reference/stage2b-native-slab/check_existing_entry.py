"""Exact corner/skin-link counterexample for existing native build; not engine execution."""
from fractions import Fraction as F
from itertools import product

for h in (F(1,64),F(1,32),F(1,16)):
    low=(-2,)*3
    corner=tuple(v*h for v in low)
    fine=h/2
    physical_vertices=list(product((F(0),h),repeat=3))
    shell={tuple(int((p[i]-corner[i])//fine) for i in range(3)) for p in physical_vertices}
    # 417-431 visits each vertex, 547-550 retains all shell cells, 718-728 allocates coarse index/2.
    coarse={tuple(v//2 for v in c) for c in shell}
    assert shell==set(product((4,6),repeat=3))
    assert coarse==set(product((2,3),repeat=3))
    incidence={}
    for c in coarse:
        for d in product((0,1),repeat=3):
            key=tuple(c[i]+d[i] for i in range(3))
            incidence[key]=incidence.get(key,0)+1
    assert len(incidence)==27 and incidence[(3,3,3)]==8
    lower_face_nodes=[(2+i,2+j,2) for i,j in product((0,1),repeat=2)]
    base_degree=[incidence[n] for n in lower_face_nodes]
    assert sorted(base_degree)==[1,2,2,4]
    assert F(1,2)/8+F(7,8)==F(15,16)
    # 1095-1131 at z=0: renormalized B-spline, no lower layer.
    zshares=(F(1,8),F(3,4),F(1,8))
    upper=zshares[2]/(zshares[1]+zshares[2])
    assert upper==F(1,7)
    assert upper*F(7,1000)==F(1,1000)
    print(f"h={h}: mandatory coarse cells={len(coarse)}, mandatory nodes={len(incidence)}, physical base corner degrees={sorted(base_degree)}, intended cell full <=15/16, hard-normal surface leak=1/7")
