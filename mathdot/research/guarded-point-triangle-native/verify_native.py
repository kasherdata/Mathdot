"""Independent exact rational oracle for MathdotTriangleDistance native output.
Usage: python verify_native.py native.log
No native outputs are inferred; every returned binary64 interval is checked.
"""
import json, struct, sys
from fractions import Fraction as F
from pathlib import Path

def f64(s):
    return F.from_float(struct.unpack("<d", bytes.fromhex(s))[0])
def power2(e):
    return F(1 << e) if e >= 0 else F(1, 1 << (-e))
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def norm(a): return dot(a,a)
def oracle(pts):
    p,a,b,c = (pts[i:i+3] for i in range(0,12,3))
    u,v,q=sub(b,a),sub(c,a),sub(p,a)
    uu,vv,uv,uq,vq=dot(u,u),dot(v,v),dot(u,v),dot(u,q),dot(v,q)
    d=uu*vv-uv*uv
    s,t=uq*vv-vq*uv,vq*uu-uq*uv
    vals=[]
    feature="DEGENERATE" if not d else ("FACE" if s>0 and t>0 and s+t<d else "BOUNDARY")
    if d>0 and s>=0 and t>=0 and s+t<=d:
        vals.append(norm(tuple(w-s*x/d-t*y/d for w,x,y in zip(q,u,v))))
    for x,y in ((a,b),(b,c),(c,a)):
        e,q=sub(y,x),sub(p,x); l=norm(e)
        z=max(F(0),min(F(1),dot(q,e)/l)) if l else F(0)
        vals.append(norm(tuple(w-z*x for w,x in zip(q,e))))
    return min(vals),feature

def main():
    base=Path(__file__).resolve().parent
    cases=sum((json.loads((base/f"oracle_{i}.json").read_text()) for i in range(2)),[])
    lines=Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()
    rows=[json.loads(s.split(" ",1)[1]) for s in lines if s.startswith("MATHDOT_TRIANGLE_NATIVE_JSON ")]
    if len(rows)!=1 or len(rows[0])!=len(cases):
        raise SystemExit("missing/duplicate/incomplete native output")
    errors=[]; accepted=0; reg=0; regular_accept=0; ordinary=0; ordinary_accept=0
    for i,(case,r) in enumerate(zip(cases,rows[0])):
        pts=tuple(F.from_float(x) for x in struct.unpack("<12d",bytes.fromhex(case["points"])))
        d,feature=oracle(pts); scale=power2(2*int(case["exp"]))
        if not f64(case["lo"])*scale<=d<=f64(case["hi"])*scale or case["feature"]!=feature:
            errors.append((i,"fixture oracle mismatch"))
        if r["index"]!=i or (r["feature"]!="UNCERTAIN" and r["feature"]!=feature):
            errors.append((i,"feature/order"))
        if case["mode"]<12: reg+=1
        if case["mode"]==0: ordinary+=1
        if r["status"]!="OK":
            if r["status"] not in ("REFUSED_TOLERANCE","UNSUPPORTED_ARITHMETIC") or any(k in r for k in ("lo","hi","dl","dh")):
                errors.append((i,"bad refusal"))
            continue
        accepted+=1
        if case["mode"]<12: regular_accept+=1
        if case["mode"]==0: ordinary_accept+=1
        q=d/power2(2*int(r["exp"]))
        lo,hi,dl,dh=(f64(r[key]) for key in ("lo","hi","dl","dh"))
        if not 0<=lo<=q<=hi or not 0<=dl<=dh or not dl*dl<=q<=dh*dh:
            errors.append((i,"exact rational enclosure miss"))
        # Lower bound in relative tolerance makes this check stronger than
        # tolerance relative to true distance. Inputs use binary64 1e-11, 1e-8.
        if dh-dl>F.from_float(1e-11)+F.from_float(1e-8)*dl:
            errors.append((i,"width exceeds exact tolerance"))
    if ordinary_accept!=ordinary or regular_accept*10<reg*9:
        errors.append(("aggregate","acceptance gate failed"))
    print(json.dumps({"queries":len(cases),"accepted":accepted,"regular":reg,"regular_accepted":regular_accept,"ordinary":ordinary,"ordinary_accepted":ordinary_accept,"errors":errors},indent=2))
    if errors: raise SystemExit(1)

if __name__=="__main__": main()
