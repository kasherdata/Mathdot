# Python 3: independent 2D separating-axis overlap of stored native debug face polygons.
import json,math,sys,collections,hashlib
from fractions import Fraction
def read(path):
    return json.loads(next(l for l in open(path) if l.startswith("{")))
def transform(poly,m,d):
    a,b,c,e=m
    return [(a*x+b*y+d[0],c*x+e*y+d[1]) for x,y in poly]
def sat(a,b):
    min_overlap=math.inf
    for p in (a,b):
        for i,(x,y) in enumerate(p):
            u,v=p[(i+1)%len(p)]
            nx,ny=-(v-y),u-x
            length=math.hypot(nx,ny)
            if length==0: raise ValueError("zero edge")
            ap=[nx*x+ny*y for x,y in a]
            bp=[nx*x+ny*y for x,y in b]
            ov=(min(max(ap),max(bp))-max(min(ap),min(bp)))/length
            min_overlap=min(ov,min_overlap)
    return min_overlap
def exact_separated(a,b):
    a=[tuple(map(Fraction,p)) for p in a];b=[tuple(map(Fraction,p)) for p in b]
    for p in (a,b):
        for i,(x,y) in enumerate(p):
            u,v=p[(i+1)%len(p)]; nx,ny=-(v-y),u-x
            ap=[nx*x+ny*y for x,y in a];bp=[nx*x+ny*y for x,y in b]
            if max(ap)<min(bp) or max(bp)<min(ap):return True
    return False
j=read(sys.argv[1]);catalogs={x["n"]:x for x in j["catalogs"]}
stats=collections.defaultdict(collections.Counter)
mismatch=[];examples=[];ambiguous=[]
min_pos=math.inf;min_neg=math.inf
for q in j["queries"]:
    if q["far"]:continue
    n=q["n"]; c=catalogs[n]
    a=c["top" if q["side"]>0 else "bottom"]
    b=c[("permuted_" if q["perm"] else "")+("bottom" if q["side"]>0 else "top")]
    b=transform(b,q["matrix"],q["delta"])
    # Full reference overlap follows from each centered polygon containing radius 0.70 disk.
    # Verify actual min distance of each boundary from its own center elsewhere.
    ma=sat(a[:16],b[:16])
    actual=q["contact_count"]>0
    s=stats[n];s["queries"]+=1;s["missing"]+=not actual
    if abs(ma)<1e-5:
        s["ambiguous"]+=1;ambiguous.append((n,q["j"],ma,actual))
        continue
    predicted=ma>0
    s["pred_missing"]+=not predicted
    s["mismatch"]+=predicted!=actual
    if predicted!=actual:mismatch.append((n,q["perm"],q["j"],q["mag"],q["side"],ma,actual))
    if ma<0:
        min_neg=min(min_neg,-ma)
        if not actual and len(examples)<8:
            # Exact arithmetic for already-transformed stored floating coordinates.
            assert exact_separated(a[:16],b[:16])
            full=sat(a,b)
            assert full>0
            examples.append((n,q["perm"],q["j"],q["mag"],q["side"],ma,full))
    else:min_pos=min(min_pos,ma)
# verify inscribed radius (centered ordered convex native polygons) independent of q.
min_inradius=math.inf
for c in catalogs.values():
    for p in [c["top"],c["bottom"],c["permuted_top"],c["permuted_bottom"]]:
        signs=[]
        for i,(x,y) in enumerate(p):
            u,v=p[(i+1)%len(p)]; dx=u-x;dy=v-y
            cross=x*v-y*u
            signs.append(cross)
            min_inradius=min(min_inradius,abs(cross)/math.hypot(dx,dy))
        assert all(x>0 for x in signs) or all(x<0 for x in signs)
print(json.dumps({"engine":j["engine"],"native_failures":j["failures"],"max_pair_xy":j["max_pair_xy"],"max_pair_zerr":j["max_pair_zerr"],"native_queries":len(j["queries"]),"stats":stats,"ambiguous":ambiguous,"mismatch_count":len(mismatch),"first_mismatches":mismatch[:16],"examples_exact_cap_separation":examples,"min_native_polygon_inradius":min_inradius,"min_robust_positive_margin":min_pos,"min_robust_negative_gap":min_neg,"record_sha256":hashlib.sha256(json.dumps(j,separators=(",",":"),sort_keys=True).encode()).hexdigest()},indent=2))
