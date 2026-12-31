#!/usr/bin/env python3
# Source-world guard supplement for exact 033f212 witness. Research only, IEEE binary32 model.
import json,sys,math,struct,hashlib,collections,copy,time
from pathlib import Path
import witness_final as w
_prior=Path(w.__file__).read_bytes()
assert hashlib.sha1(("blob "+str(len(_prior))+"\0").encode()+_prior).hexdigest()=="e5a177f95904a4bbaabab7a3735ee377d7a426dd"
MAX_V=4096
MAX_F=8192
MAX_I=65536
MAX_RESELECT_WORK=65536 # both full meshes, conservative V+F+all face-index visits
MAX_FACE=256
FULL_CLIP_PEAK=0
class ClipCapacity(Exception):pass

def f32(x):
    return struct.unpack('f',struct.pack('f',x))[0]
def fa(a,b):return f32(a+b)
def fs(a,b):return f32(a-b)
def fm(a,b):return f32(a*b)
def fv(a):return tuple(map(f32,a))
def fsub(a,b):return tuple(fs(x,y) for x,y in zip(a,b))
def fadd(a,b):return tuple(fa(x,y) for x,y in zip(a,b))
def fmul(a,k):return tuple(fm(x,k) for x in a)
def fdot(a,b):return fa(fa(fm(a[0],b[0]),fm(a[1],b[1])),fm(a[2],b[2]))
def fcross(a,b):return (fs(fm(a[1],b[2]),fm(a[2],b[1])),fs(fm(a[2],b[0]),fm(a[0],b[2])),fs(fm(a[0],b[1]),fm(a[1],b[0])))
def fnorm(a):
    # Vector3::normalize source order, no-FMA binary32 model.
    if not all(math.isfinite(x) for x in a):return (0.,0.,0.)
    l=fdot(a,a)
    if l==0:return (0.,0.,0.)
    l=f32(math.sqrt(l))
    if not math.isfinite(l) or l==0:return (0.,0.,0.)
    return tuple(f32(x/l) for x in a)
def fplane(points):
    a,b,c=points[:3]
    n=fnorm(fcross(fsub(a,c),fsub(a,b))) # CLOCKWISE native Plane(first3)
    return n,fdot(n,a)
def dist(plane,p):return fs(fdot(plane[0],p),plane[1])
def edge_plane(a,b,n):
    nn=fnorm(fcross(fsub(a,b),n))
    return nn,fdot(nn,a)
def old_clip_emulate(A,B,axis):
    # Equivalent feature FACE/FACE original source clip arithmetic/order, bounded cap32.
    # This is explicitly emulated completion/emission, not actual native instrumentation.
    if not (3<=len(A)<=16 and 3<=len(B)<=16):return {"completed":False,"error":True,"calls":0,"peak":0}
    p=list(map(fv,A));B=list(map(fv,B));axis=fv(axis)
    plane_B=fplane(B);peak=len(p)
    if plane_B[0]==(0.,0.,0.): # actual old may complete empty; classify unsupported here.
        return {"completed":False,"error":True,"calls":0,"peak":peak}
    for i,b0 in enumerate(B):
        bp=edge_plane(b0,B[(i+1)%len(B)],plane_B[0]);out=[]
        if bp[0]==(0.,0.,0.):return {"completed":False,"error":True,"calls":0,"peak":peak}
        if not p:break
        for j,a0 in enumerate(p):
            a1=p[(j+1)%len(p)];d0=dist(bp,a0);d1=dist(bp,a1)
            if not all(math.isfinite(x) for x in (d0,d1)):return {"completed":False,"error":True,"calls":0,"peak":peak}
            if d0<=0:
                if len(out)>=32:return {"completed":False,"error":True,"calls":0,"peak":peak}
                out.append(a0)
            if fm(d0,d1)<0 and not (len(p)==2 and j):
                rel=fsub(a1,a0);den=fdot(bp[0],rel)
                if den==0 or not math.isfinite(den):return {"completed":False,"error":True,"calls":0,"peak":peak}
                t=f32(-dist(bp,a0)/den);inter=fadd(a0,fmul(rel,t))
                if not all(math.isfinite(x) for x in inter) or len(out)>=32:return {"completed":False,"error":True,"calls":0,"peak":peak}
                out.append(inter)
        p=out;peak=max(peak,len(p))
    calls=0
    for a in p:
        b=fsub(a,fmul(plane_B[0],dist(plane_B,a)))
        if not all(math.isfinite(x) for x in b):return {"completed":False,"error":True,"calls":calls,"peak":peak}
        if fdot(axis,a)<fdot(axis,b):calls+=1
    return {"completed":True,"error":False,"calls":calls,"peak":peak}
def finite(points):return all(math.isfinite(x) and abs(x)<=1e6 for v in points for x in v)
def proper_upright(basis):
    if len(basis)!=3 or not finite(basis):return False
    if tuple(basis[2])!=(0.,0.,1.):return False # initial scope deliberately excludes tilt, reflection/shear
    if any(abs(w.dot(basis[i],basis[j])-(1. if i==j else 0.))>2e-6 for i in range(3) for j in range(3)):return False
    return w.dot(w.cr3(basis[0],basis[1]),basis[2])>0.999998
def precheck_plane(face):
    # Inspect actual stored transformed-world first-three coordinates, not reconstructed local plane.
    P=face.get("world",[])
    if len(P)<3 or not finite(P[:3]):return None
    P3=list(map(fv,P[:3]))
    pp=fplane(P3)
    if pp[0]==(0.,0.,0.) or not all(math.isfinite(x) for x in (*pp[0],pp[1])):return None
    stored=face.get("plane")
    if stored is None or fv(stored[:3])!=pp[0] or f32(stored[3])!=pp[1]:return None
    return pp
def bounded_clip(a,b):
    # Preferred full-clip path with explicit capacity BEFORE each append.
    global FULL_CLIP_PEAK
    limit=len(a)+len(b)
    if max(len(a),len(b))>MAX_FACE or limit>512:raise ClipCapacity()
    p=list(a);FULL_CLIP_PEAK=max(FULL_CLIP_PEAK,len(p))
    for x,y in w.edges(b):
        if not p:break
        q=[]
        for s,t in w.edges(p):
            u=w.orient(x,y,s);v=w.orient(x,y,t)
            if u>=0:
                if len(q)>=limit:raise ClipCapacity()
                q.append(s)
            if (u<0<v) or (v<0<u):
                if len(q)>=limit:raise ClipCapacity()
                q.append(w.add(s,w.mul(w.sub(t,s),u/(u-v))))
        p=q
        FULL_CLIP_PEAK=max(FULL_CLIP_PEAK,len(p))
    return p
def whole_mesh_count(face):
    vals=[face.get(k) for k in ("V","F","I")]
    if any(type(x) is not int or x<=0 for x in vals):return None
    V,F,I=vals
    if V>MAX_V or F>MAX_F or I>MAX_I:return None
    if not isinstance(face.get("face_id"),int) or not 0<=face["face_id"]<F:return None
    if not isinstance(face.get("first_max"),int) or not 0<=face["first_max"]<V:return None
    if face.get("count",0)>I or face.get("count",0)>V:return None
    used=face.get("reselect_work")
    if type(used) is not int or used<0 or used>V+F+I:return None
    return V+F+I
def convex_world(P,n):
    # This narrow initial source gate admits horizontal faces only. Exact dyadic XY turns/halfspaces.
    pp=w.exact_ints([tuple(v[:2]) for v in P])
    if len(set(pp))!=len(pp):return False
    sign=-int(n[2])
    for i,(x,y) in enumerate(pp):
        u,v=pp[(i+1)%len(pp)];dx=u-x;dy=v-y
        for j,(xx,yy) in enumerate(pp):
            if j==i or j==(i+1)%len(pp):continue
            if sign*(dx*(yy-y)-dy*(xx-x))<=0:return False
    return True
def validate_face(face,plane,expected_normal):
    n=face.get("count");P=face.get("world",[])
    if type(n) is not int or n<3 or n>MAX_FACE or len(P)!=n or not finite(P):return None
    if face.get("prefix")!=P[:min(16,n)]:return None
    if plane[0]!=expected_normal or tuple(face.get("local_plane",[]))!=expected_normal:return None
    if not proper_upright(face.get("basis",[])):return None
    Pf=list(map(fv,P))
    if not convex_world(Pf,plane[0]):return None
    # Native stored-world coordinates must be horizontal planar, exact representable; reject uncertain plane.
    if any(v[2]!=Pf[0][2] or dist(plane,v)!=0 for v in Pf):return None
    E=[edge_plane(a,b,plane[0]) for a,b in w.edges(Pf)]
    if any(ep[0]==(0.,0.,0.) or not all(math.isfinite(x) for x in (*ep[0],ep[1])) for ep in E):return None
    return Pf,E
def actual_pair_ok(pa,pb,axis,planeA,planeB,PA,PB,EA,EB,min_depth):
    # All coordinates are actual native/world float32 values; no projected chart-only acceptance.
    if not finite([pa,pb]) or fv(pa)!=pa or fv(pb)!=pb:return False
    if dist(planeA,pa)!=0 or dist(planeB,pb)!=0:return False
    expected=fsub(pa,fmul(planeB[0],dist(planeB,pa)))
    if expected!=pb:return False # narrow horizontal source projection must be exact same world result
    # Actual source uses separate dot comparisons; positive robust difference alone is insufficient.
    va,vb=fdot(axis,pa),fdot(axis,pb)
    if not va<vb or fs(vb,va)<=min_depth:return False
    if fdot(planeB[0],fsub(pb,pa))<=0:return False
    if not w.exact_depth(pa,pb,axis):return False
    # Require behind all complete actual source edge planes (strict interior, not merely approximate chart).
    if any(dist(e,pa)>=0 for e in EA):return False
    if any(dist(e,pa)>=0 or dist(e,pb)>=0 for e in EB):return False
    # Independently exact dyadic world halfspace signs using the actual stored normal, not rounded side-plane d.
    if not w.exact_edge_B(pa,PA,planeA[0]):return False
    if not w.exact_edge_B(pa,PB,planeB[0]) or not w.exact_edge_B(pb,PB,planeB[0]):return False
    return True
def source_world_candidate(rec,status):
    # Explicit source call receipt required. On the offline replay 'completed'/'calls' are emulated.
    # A future source patch must instrument actual per-invocation status, not infer from sink output.
    if not status.get("callback_present",False) or status.get("collision_only",False):return "no_callback",[]
    calls=status.get("calls")
    if type(calls) is not int or calls<0:return "old_status_refused",[]
    if calls>0:return "old_emitted_preserved",[]
    if not status.get("known",False) or not status.get("completed",False) or status.get("error",False):return "old_status_refused",[]
    if status.get("calls")!=0:return "old_status_refused",[]
    if rec.get("margin")!=0 or rec.get("with_margin") is not False:return "margin",[]
    if rec.get("precision")!="F32":return "precision",[]
    if rec.get("shape_A")!="convex" or rec.get("shape_B")!="convex" or rec.get("feature_A")!="face" or rec.get("feature_B")!="face":return "feature",[]
    A=rec.get("A",{});B=rec.get("B",{})
    # Check actual world B first-three separately even if remaining receipt is absent (independent counterexample).
    planeB=precheck_plane(B)
    if planeB is None:return "source_world_plane_B",[]
    planeA=precheck_plane(A)
    if planeA is None:return "source_world_plane_A",[]
    if max(A.get("count",0),B.get("count",0))<=16:return "subcap_preserved",[]
    if max(A.get("count",0),B.get("count",0))>MAX_FACE:return "face_budget",[]
    wa,wb=whole_mesh_count(A),whole_mesh_count(B)
    if wa is None or wb is None or wa+wb>MAX_RESELECT_WORK:return "whole_mesh_budget",[]
    axis=fv(rec.get("axis",()))
    if axis not in [(0.,0.,1.),(0.,0.,-1.)]:return "axis",[]
    if not proper_upright(A.get("basis",[])) or not proper_upright(B.get("basis",[])):return "transform",[]
    if A.get("prefix")!=A.get("world",[])[:min(16,A["count"])] or B.get("prefix")!=B.get("world",[])[:min(16,B["count"])]:return "prefix",[]
    va=validate_face(A,planeA,tuple(-x for x in axis));vb=validate_face(B,planeB,axis)
    if va is None or vb is None:return "world_geometry",[]
    PA,EA=va;PB,EB=vb
    plane_depth=fs(fdot(axis,PB[0]),fdot(axis,PA[0]))
    face_scale=max(1.,max(abs(x-y) for P in (PA,PB) for v in P for x,y in zip(v,P[0])))
    world_scale=max(1.,max(abs(x) for v in PA+PB for x in v))
    min_depth=max(1e-4*face_scale,64*w.EPS32*world_scale)
    if not plane_depth>min_depth:return "shallow_or_tangent",[]
    # Exact coordinate-permutation/sign-flip-only chart (no arbitrary orientation transform).
    s=-axis[2]
    o=tuple(map(f32,B["origin"]))
    origin=(o[0],s*o[1],s*PA[0][2])
    def chart(v):return (v[0]-origin[0],s*v[1]-origin[1],s*v[2]-origin[2])
    a=[chart(v)[:2] for v in PA];b=[chart(v) for v in PB]
    # Test adapter only: reuse exact previously published candidate with its clip routine temporarily
    # replaced by the same-order bounded append version. Production would call bounded helper directly.
    unbounded=w.clip
    w.clip=bounded_clip
    try:
        r,pairs,_=w.candidate(a,b,(0.,0.,-1.),-b[0][2],(0.,0.,-1.),False,origin,mode="clip")
    except ClipCapacity:
        return "clip_capacity",[]
    finally:
        w.clip=unbounded
    if r!="recovered":return "chart_"+r,[]
    result=[]
    for pa,pb in pairs:
        pa=(pa[0],s*pa[1],s*pa[2]);pb=(pb[0],s*pb[1],s*pb[2])
        if not actual_pair_ok(pa,pb,axis,planeA,planeB,PA,PB,EA,EB,min_depth):return "world_output_refused",[]
        if (pa,pb) not in result:result.append((pa,pb))
    if not 1<=len(result)<=4:return "count_refused",[]
    return "recovered",result
def read_json(path):return json.loads(next(l for l in open(path) if l.startswith("{")))
def read_controls(path):return json.loads(next(l for l in open(path) if l.startswith("[")))
def status_for_emulated_clip(rec):
    s=old_clip_emulate(rec["A"]["prefix"],rec["B"]["prefix"],rec["axis"])
    s.update({"known":True,"callback_present":True,"collision_only":False,"emulated":True})
    return s
def run(path,independent,controlpath):
    assert hashlib.sha256(Path(independent).read_bytes()).hexdigest()=="a69028debc8ba9302865f788087e6d2943eb80a4dceb77386fd4291bb7189285"
    assert hashlib.sha256(Path(controlpath).read_bytes()).hexdigest()=="3e1f11f3a972369438c15ebc6732995d7bb58955d984d24277a54c5a24c357da"
    j=read_json(path);base=j["baseline"]
    baseline_hash=hashlib.sha256(json.dumps(base,separators=(",",":"),sort_keys=True).encode()).hexdigest()
    assert baseline_hash=="f71086c8cb16f369087f9433a63199be2720e05c6669adff0f296388eaa09d40"
    assert base["failures"]==0 and len(j["world_receipts"])==760
    receipt_hash=hashlib.sha256(json.dumps(j["world_receipts"],separators=(",",":"),sort_keys=True).encode()).hexdigest()
    assert receipt_hash=="8ab426e96d4d3fcd7ada892e1de3ec83100021b86944c1ca7261825cc79806ec"
    stats=collections.Counter();max_peak=0;max_work=0;max_reselect_actual=0;total_pairs=0;seen=set()
    query_stats=collections.Counter("not_collision" if not q["overlap"] else "preserved" if q["contact_count"]>0 else "eligible_empty" for q in base["queries"])
    assert query_stats=={"not_collision":3744,"preserved":2984,"eligible_empty":760}
    start=time.monotonic()
    for r in j["world_receipts"]:
        idx=r["query_index"]
        assert idx not in seen;seen.add(idx)
        q=base["queries"][idx]
        assert q["overlap"] and q["contact_count"]==0
        r.update({"feature_A":"face","feature_B":"face","precision":"F32","with_margin":False})
        status=status_for_emulated_clip(r)
        max_peak=max(max_peak,status["peak"])
        assert status["completed"] and not status["error"] and status["calls"]==0
        max_work=max(max_work,whole_mesh_count(r["A"])+whole_mesh_count(r["B"]))
        max_reselect_actual=max(max_reselect_actual,r["A"]["reselect_work"]+r["B"]["reselect_work"])
        out,p=source_world_candidate(r,status)
        stats[out]+=1;total_pairs+=len(p)
        if out!="recovered":print("REFUSAL",idx,q["n"],out,file=sys.stderr,flush=True)
        assert out=="recovered"
    assert len(seen)==760
    print("NATIVE REPLAY COMPLETE",stats,total_pairs,"seconds",time.monotonic()-start,file=sys.stderr,flush=True)
    first=j["world_receipts"][0];st=status_for_emulated_clip(first)
    controls={}
    for name,change in [
        ("old_emitted_sink_empty",{"calls":1,"sink_count":0}),
        ("unknown_status",{"known":False}),
        ("old_incomplete",{"completed":False}),
        ("old_error",{"error":True}),
        ("negative_calls",{"calls":-1}),
        ("missing_calls",{"calls":None}),
        ("no_callback",{"callback_present":False}),
        ("collision_only",{"collision_only":True})]:
        s=dict(st);s.update(change);res,p=source_world_candidate(first,s);assert not p;controls[name]=res
    for name,mutate in [
        ("active_margin",lambda r:r.update(margin=.01)),
        ("source_margin_active",lambda r:r.update(with_margin=True)),
        ("unsupported_precision",lambda r:r.update(precision="F64")),
        ("other_feature",lambda r:r.update(feature_A="edge")),
        ("other_shape",lambda r:r.update(shape_B="box")),
        ("whole_V",lambda r:r["A"].update(V=4097)),
        ("whole_F",lambda r:r["A"].update(F=8193)),
        ("whole_I",lambda r:r["B"].update(I=65537)),
        ("whole_combined",lambda r:[v.update(V=4096,F=8192,I=30000) for v in (r["A"],r["B"])]),
        ("reselection_count_invalid",lambda r:r["A"].update(reselect_work=65537)),
        ("face_count257",lambda r:r["A"].update(count=257)),
        ("prefix_mismatch_A",lambda r:r["A"]["prefix"][0].__setitem__(0,r["A"]["prefix"][0][0]+.01)),
        ("prefix_mismatch_B",lambda r:r["B"]["prefix"][0].__setitem__(0,r["B"]["prefix"][0][0]+.01)),
        ("nonuniform",lambda r:r["A"]["basis"][0].__setitem__(0,.8)),
        ("reflection",lambda r:r["A"]["basis"].__setitem__(0,[-1.,0.,0.])),
        ("tilt",lambda r:r["A"]["basis"].__setitem__(2,[0.,.01,.99995])),
        ("world_duplicate",lambda r:r["A"]["world"].__setitem__(-1,r["A"]["world"][0][:])),
        ("world_nonplanar",lambda r:r["A"]["world"][-1].__setitem__(2,.001))]:
        r=copy.deepcopy(first);mutate(r);res,p=source_world_candidate(r,st);assert not p;controls[name]=res
    # Stress direct actual-world source depth gate with supported horizontal-world receipt modified in z only.
    for name,depth in [("world_exact_tangent",0.),("world_shallow",1e-5),("world_negative_depth",-.01)]:
        r=copy.deepcopy(first)
        z=f32(r["A"]["world"][0][2]+r["axis"][2]*depth)
        for key in ("world","prefix"):
            for v in r["B"][key]:v[2]=z
        pp=fplane(list(map(fv,r["B"]["world"])))
        r["B"]["plane"]=[*pp[0],pp[1]]
        res,p=source_world_candidate(r,st);assert res=="shallow_or_tangent" and not p;controls[name]=res
    # Actual independent captured counterexample: prior chart emits four; source world's Plane_B zero.
    k=read_json(independent)
    old,pairs,_=w.candidate([tuple(p) for p in k["chart_A"]],[tuple(p) for p in k["chart_B"]],(0.,0.,-1.),-k["chart_B"][0][2],(0.,0.,-1.),k["old_pairs"]>0,tuple(k["origin"]),mode="clip")
    assert old=="recovered" and len(pairs)==4 and k["overlap"] and k["old_pairs"]==0
    B=list(map(fv,k["world_B"]));pB=fplane(B)
    assert pB[0]==(0.,0.,0.)
    independent_rec={"A":{},"B":{"world":k["world_B"],"plane":[0.,0.,0.,0.],"count":len(B)},"axis":[0.,0.,1.],"margin":0,"with_margin":False,"precision":"F32","shape_A":"convex","shape_B":"convex","feature_A":"face","feature_B":"face"}
    # Grant synthetic completion/no-emission solely to stress actual world guard; A receipt absent, B checked first.
    bad,p=source_world_candidate(independent_rec,st);assert bad=="source_world_plane_B" and not p
    # Latest independent actual controls policy classification, not new native callback instrumentation.
    cc=read_controls(controlpath);cs=collections.Counter()
    for q in cc:
        if not q["hit"]:cs["not_collision"]+=1
        elif q["pairs"]>0:cs["old_nonempty_preserved"]+=1
        elif q["kind"]=="tilt":cs["unsupported_tilt_empty"]+=1
        elif q["margin"]!=0:cs["active_margin_empty"]+=1
        elif q["kind"]=="parallel" and q["z"]>=.1999:cs["shallow_or_tangent_empty"]+=1
        else:cs["missing_world_receipt_empty"]+=1
    assert len(cc)==239
    return {"baseline_hash":baseline_hash,"native_world_receipt_sha256":receipt_hash,"baseline_queries":query_stats,"native_world_receipts":len(seen),"replay":stats,"certified_pairs":total_pairs,"max_old_cap_emulation_peak":max_peak,"max_whole_reselection_work":max_work,"max_actual_reselection_work":max_reselect_actual,"max_bounded_full_clip_peak":FULL_CLIP_PEAK,"independent_actual":{"old_chart":old,"old_chart_pairs":len(pairs),"world_plane_B":pB,"new_guard":bad},"policy_controls_239":cs,"explicit_refusals":controls,"seconds":time.monotonic()-start}
if __name__=="__main__":print(json.dumps(run(*sys.argv[1:4]),indent=2))


