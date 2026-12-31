#!/usr/bin/env python3
# Independent bounded planar-chart witness; not engine code.
import math, json, random, struct, sys, collections, time
from fractions import Fraction as F
EPS32=2**-23
MAX_N=256
MAX_WORK=5*MAX_N**2
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def mul(a,t):return tuple(x*t for x in a)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cr(a,b):return a[0]*b[1]-a[1]*b[0]
def cr3(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def orient(a,b,p):return cr(sub(b,a),sub(p,a))
def edges(p):return zip(p,p[1:]+p[:1])
def f32(x):return struct.unpack("f",struct.pack("f",x))[0]
def ccw(p):
    return p if sum(cr(a,b) for a,b in edges(p))>0 else list(reversed(p))
def finite_poly(p):return all(math.isfinite(x) for v in p for x in v)
def inside(p,poly,tol=0.):
    return all(orient(a,b,p)>=-tol for a,b in edges(poly))
def convex(p,eps):
    if len(p)<3 or not finite_poly(p):return False
    for a,b in edges(p):
        if dot(sub(b,a),sub(b,a))<=eps**2:return False
        if not all(orient(a,b,q)>=-eps for q in p):return False
    return all(orient(p[i-1],p[i],p[(i+1)%len(p)])>eps for i in range(len(p)))
def clip(a,b):
    p=list(a)
    for x,y in edges(b):
        if not p:break
        q=[]
        for s,t in edges(p):
            u=orient(x,y,s);v=orient(x,y,t)
            if u>=0:q.append(s)
            if (u<0<v) or (v<0<u):
                q.append(add(s,mul(sub(t,s),u/(u-v))))
            elif u<0 and v==0: pass # next iteration includes t
        p=q
    return p
def seg_cross(a,b,c,d,tol):
    u=sub(b,a);v=sub(d,c);den=cr(u,v)
    if abs(den)<=tol:return None
    k=cr(sub(c,a),v)/den; l=cr(sub(c,a),u)/den
    if -tol<=k<=1+tol and -tol<=l<=1+tol:return add(a,mul(u,k))
    return None
# Outward arithmetic sign guard; binary64 nextafter each elementary operation.
def iv(x):return (float(x),float(x))
def lower(x):return math.nextafter(x,-math.inf)
def upper(x):return math.nextafter(x,math.inf)
def ia(a,b):return (lower(a[0]+b[0]),upper(a[1]+b[1]))
def isu(a,b):return (lower(a[0]-b[1]),upper(a[1]-b[0]))
def im(a,b):
    t=[x*y for x in a for y in b]
    return (lower(min(t)),upper(max(t)))
def i_vec(x):return tuple(map(iv,x))
def i_sub(a,b):return tuple(isu(x,y) for x,y in zip(a,b))
def i_dot(a,b):
    s=iv(0)
    for x,y in zip(a,b):s=ia(s,im(x,y))
    return s
def i_cross3(a,b):
    return tuple(isu(im(a[j],b[k]),im(a[k],b[j])) for j,k in [(1,2),(2,0),(0,1)])
def i_orient(a,b,p):
    u=i_sub(i_vec(b),i_vec(a));v=i_sub(i_vec(p),i_vec(a))
    return isu(im(u[0],v[1]),im(u[1],v[0]))
def fvec(x):return tuple(map(F,x))
def exact_ints(data):
    # All binary floating numbers are dyadic; multiply by common power of two.
    ratios=[[float(x).as_integer_ratio() for x in v] for v in data]
    den=max(d for row in ratios for a,d in row)
    return [tuple(a*(den//d) for a,d in row) for row in ratios]
def exact_inside(p,poly):
    q,*pp=exact_ints([p]+poly)
    return all(orient(a,b,q)>0 for a,b in edges(pp))
def exact_edge_B(p,B,n):
    q,nn,*bb=exact_ints([p,n]+B)
    return all(dot(cr3(sub(x,y),nn),sub(q,x))<0 for x,y in edges(bb))
def exact_depth(a,b,axis):
    aa,bb,ax=exact_ints([a,b,axis])
    return dot(ax,sub(bb,aa))>0
def depth(x,n,d,axis):
    p=(x[0],x[1],0.)
    return (d-dot(n,p))*dot(axis,n)/dot(n,n)
def B_to_chart(b,n):
    # Project along B normal to A plane z=0.
    return (b[0]-n[0]*b[2]/n[2],b[1]-n[1]*b[2]/n[2])
def chart_to_B(p,n,d):
    a=(p[0],p[1],0.)
    return add(a,mul(n,(d-dot(n,a))/dot(n,n)))
def source_cap_nonempty(a,b,n,d,axis):
    c=clip(ccw(a[:16]),ccw(b[:16]))
    return any(depth(p,n,d,axis)>0 for p in c)
def strict_certify(a,p,B,n,d,axis,origin,scale,margin,preB):
    # A plane z=0, native/world rounded coordinates. Work in rounded local frame.
    aw=tuple(f32(x+o) for x,o in zip((p[0],p[1],0.),origin))
    al=tuple(x-o for x,o in zip(aw,origin))
    if al[2]!=0:return None
    bp=chart_to_B(al,n,d)
    bw=tuple(f32(x+o) for x,o in zip(bp,origin))
    bl=tuple(x-o for x,o in zip(bw,origin))
    if not all(math.isfinite(x) for x in al+bl):return None
    if abs(dot(n,bl)-d)>margin:return None
    q=al[:2]
    # Strict clearance in A, and both A point and rounded B contact behind every original B edge.
    # B points ordered to match source clockwise Plane constructor, outward n points toward A.
    if any(i_orient(x,y,q)[0]<=margin*math.hypot(*(sub(y,x))) for x,y in edges(a)):return None
    for x,out,threshold in preB:
        if i_dot(out,i_sub(i_vec(al),i_vec(x)))[1]>=-threshold:return None
        if i_dot(out,i_sub(i_vec(bl),i_vec(x)))[1]>=-threshold:return None
    if i_dot(i_vec(axis),i_sub(i_vec(bl),i_vec(al)))[0]<=margin:return None
    # Independent exact rational confirmation of returned stored coordinates, not candidate generation.
    assert exact_inside(q,a)
    assert exact_edge_B(al,B,n) and exact_edge_B(bl,B,n)
    assert exact_depth(al,bl,axis)
    return (aw,bw)
def candidate(A,B,n,d,axis,old,origin=(0.,0.,0.),mode="stream",rigid=True):
    if old:return "preserved",[],0
    if not rigid:return "transform",[],0
    m,k=len(A),len(B)
    if max(m,k)<=16:return "small_preserved",[],0
    if min(m,k)<3 or max(m,k)>MAX_N or m*m+k*k+3*m*k>MAX_WORK:return "budget",[],0
    if not finite_poly(A) or not finite_poly(B) or not all(math.isfinite(v) for v in (*n,d,*axis,*origin)):return "invalid",[],0
    nn=math.sqrt(dot(n,n));an=math.sqrt(dot(axis,axis))
    if nn==0 or an==0 or n[2]>=-.9998*nn or dot(n,axis)<.9998*nn*an or abs(axis[2])<.9998*an:return "orientation",[],0
    # Source Plane default clockwise: (p0-p2) cross (p0-p1).
    source_normal=cr3(sub(B[0],B[2]),sub(B[0],B[1]))
    source_len=math.sqrt(dot(source_normal,source_normal))
    if source_len==0 or dot(source_normal,n)<.99999*source_len*nn:return "winding",[],0
    # Plane normal supplied by exact supported chart/source; source sign checked.
    scale=max(1.,max(abs(x) for v in A+B for x in v))
    if scale>1e6 or max(abs(x) for x in origin)>1e6:return "scale",[],0
    margin=32*EPS32*max(scale,*(abs(x) for x in origin))
    if any(abs(dot(n,v)-d)>1e-10*scale*nn for v in B):return "nonplanar",[],0
    a=ccw(A);b=[B_to_chart(v,n) for v in B]
    # B required CCW when viewed along A positive z (source Plane normal points down).
    if sum(cr(x,y) for x,y in edges(b))<=0:return "winding",[],0
    tol=1e-12*scale*scale
    if not convex(a,tol) or not convex(b,tol):return "invalid",[],0
    ni=i_vec(n);preB=[]
    for x,y in edges(B):
        e=i_sub(i_vec(x),i_vec(y));out=i_cross3(e,ni)
        ef=cr3(sub(x,y),n);preB.append((x,out,margin*math.sqrt(dot(ef,ef))))
    count=0; total=(0.,0.); maxp=None; maxdep=-math.inf
    ext=[None]*4; dirs=[(1,0),(-1,0),(0,1),(0,-1)];pairchecks=0
    def offer(p):
        nonlocal count,total,maxp,maxdep
        if not all(math.isfinite(x) for x in p):return
        count+=1; total=add(total,p)
        dep=depth(p,n,d,axis)
        if dep>maxdep:maxdep=dep;maxp=p
        for i,dd in enumerate(dirs):
            if ext[i] is None or dot(dd,p)>dot(dd,ext[i]):ext[i]=p
    if mode=="clip":
        for p in clip(a,b):offer(p)
    else:
        for p in a:
            if inside(p,b,tol):offer(p)
        for p in b:
            if inside(p,a,tol):offer(p)
        for x,y in edges(a):
            for u,v in edges(b):
                pairchecks+=1
                p=seg_cross(x,y,u,v,tol)
                if p is not None:offer(p)
    if not count or maxdep<=2*margin:return "empty_or_shallow",[],pairchecks
    center=mul(total,1/count); dep=depth(center,n,d,axis)
    # Aim halfway between deepest candidate and required minimum if centroid has insufficient depth.
    if dep<2*margin:
        target=(maxdep+2*margin)/2
        t=(target-dep)/(maxdep-dep)
        center=add(center,mul(sub(maxp,center),t))
    cp=strict_certify(a,center,B,n,d,axis,origin,scale,margin,preB)
    if cp is None:return "uncertain",[],pairchecks
    out=[]
    # Up to four well-spaced interior witnesses; if candidates collapse/reject use center witness.
    for e in ext:
        de=depth(e,n,d,axis);dc=depth(center,n,d,axis)
        t=.75
        if de<2*margin:t=min(t,.75*(dc-2*margin)/(dc-de))
        p=add(center,mul(sub(e,center),max(0.,t)))
        c=strict_certify(a,p,B,n,d,axis,origin,scale,margin,preB)
        if c is not None and c not in out:out.append(c)
    if not out:out=[cp]
    return "recovered",out,pairchecks
def B_from_chart(poly,n,d):
    return [chart_to_B(p,n,d) for p in ccw(poly)]
def exact_reference(A,B,n,d,axis):
    # Rational independent full polygon halfspace clipping, using exact stored normal/vertices.
    nn=fvec(n);dd=F(d);ax=fvec(axis)
    a=ccw([fvec(p) for p in A]);b=ccw([B_to_chart(fvec(v),nn) for v in B])
    c=clip(a,b)
    if not c:return False
    # A positive-depth vertex suffices for nonempty penetration; candidate additionally requires strict interior.
    return any((dd-dot(nn,(p[0],p[1],F(0))))*dot(ax,nn)>0 for p in c)
def full_ref(A,B,n,d,axis):
    a=ccw(A);b=ccw([B_to_chart(v,n) for v in B])
    return any(depth(p,n,d,axis)>0 for p in clip(a,b))
def load_native(path):
    j=json.loads(next(l for l in open(path) if l.startswith("{")))
    cats={x["n"]:x for x in j["catalogs"]};stats=collections.Counter(); checks=0; tick=time.monotonic();stream_s=0.;clip_s=0.;max_pairchecks=0
    for q in j["queries"]:
        if q["far"]:
            assert not q["overlap"] and q["contact_count"]==0
            stats["not_collision"]+=1;continue
        c=cats[q["n"]];A=c["top" if q["side"]>0 else "bottom"]
        P=c[("permuted_" if q["perm"] else "")+("bottom" if q["side"]>0 else "top")]
        m=q["matrix"];dd=q["delta"];P=[(m[0]*x+m[1]*y+dd[0],m[2]*x+m[3]*y+dd[1]) for x,y in P]
        # Reflect scene in z for side=-1; planarity/penetration unchanged, B ccw in normalized chart.
        n=(0.,0.,-1.);d=.05;axis=n;B=B_from_chart(P,n,d)
        old=q["contact_count"]>0
        t=time.monotonic();r,p,w=candidate(A,B,n,d,axis,old,origin=(5.*list(cats).index(q["n"]),0.,0.));stream_s+=time.monotonic()-t;max_pairchecks=max(max_pairchecks,w)
        stats[r]+=1;checks+=len(p)
        if not old:
            assert full_ref(A,B,n,d,axis)
            t=time.monotonic();rc,pc,_=candidate(A,B,n,d,axis,old,origin=(5.*list(cats).index(q["n"]),0.,0.),mode="clip");clip_s+=time.monotonic()-t
            stats["clip_"+rc]+=1
            assert r=="recovered" and rc=="recovered"
    return {"statuses":stats,"certified_contacts":checks,"stream_seconds":stream_s,"clip_seconds":clip_s,"max_pairchecks":max_pairchecks,"seconds":time.monotonic()-tick}
def regular(n,r,ang,shift=(0.,0.)):
    return [(r*math.cos(2*math.pi*i/n+ang)+shift[0],r*math.sin(2*math.pi*i/n+ang)+shift[1]) for i in range(n)]
def synthetic():
    rng=random.Random(490132);stats=collections.defaultdict(collections.Counter);maxcnt=0;maxpairs=0;start=time.monotonic();false=0
    for i in range(768):
        typ=i%12;na=16+1+rng.randrange(48);nb=16+1+rng.randrange(48)
        if typ==0:na=8;nb=12
        if typ==1:na=17;nb=16
        a=regular(na,1.,rng.uniform(-math.pi,math.pi))
        angle=rng.uniform(-math.pi,math.pi)
        shift=(rng.uniform(-.6,.6),rng.uniform(-.6,.6))
        d=.03;nx=rng.uniform(-.012,.012);ny=rng.uniform(-.012,.012);origin=(0.,0.,0.)
        if typ==2:shift=(2.3,0)
        if typ==3:shift=(1.999999999,0);angle=0.
        if typ==4:d=0.;nx=ny=0.
        if typ==5:d=-.03
        if typ==6:d=1e-10;nx=ny=0.
        if typ==7:d=0.;nx=.012;ny=0. # affine signed penetration crossing
        if typ==8:origin=(100000.,0.,0.)
        if typ==9:na=270;a=regular(na,1.,0.)
        if typ==10:d=.002;nx=.018;ny=.008
        if typ==11:shift=(1.75,0.);d=.01
        b=regular(nb,1.,angle,shift); n=(nx,ny,-1.);axis=(0.,0.,-1.);B=B_from_chart(b,n,d)
        old=source_cap_nonempty(a,[B_to_chart(v,n) for v in B],n,d,axis)
        rr=full_ref(a,B,n,d,axis)
        # Independent exact full reference on smaller fixed subset incl all families and all recovered.
        if i<120: assert exact_reference(a,B,n,d,axis)==rr
        s=stats[str(typ)];s["queries"]+=1;s["old_positive"]+=old;s["full_positive"]+=rr
        r,p,w=candidate(a,B,n,d,axis,old,origin);r2,p2,_=candidate(a,B,n,d,axis,old,origin,mode="clip")
        s[r]+=1;s["clip_"+r2]+=1
        if old:assert r==r2=="preserved" and not p and not p2
        if p or p2:
            assert rr and exact_reference(a,B,n,d,axis)
            maxcnt=max(maxcnt,len(p),len(p2));maxpairs=max(maxpairs,w)
        if not rr and (p or p2):false+=1
    # Explicit exact tangency with squares, duplicated vertices, wrong winding, nonplanarity and invalid.
    # Large A polygon approximates convex square by authored regular 32-gon, B tangent at extreme x=1.
    a=regular(32,1.,0.);n=(0.,0.,-1.);axis=n;d=.05
    positives=0;controls=[]
    for gap in [0.,1e-12,-1e-12,-.02]:
        b=regular(32,1.,0.,(2+gap,0.));B=B_from_chart(b,n,d)
        r,p,_=candidate(a,B,n,d,axis,False)
        controls.append(("tangent_gap",gap,r,len(p)))
        if gap>=0:assert not p
        if p:assert exact_reference(a,B,n,d,axis)
    B=B_from_chart(regular(32,1.,0.),n,d)
    variants=[("duplicate",a+[a[0]],B,n,d,axis),("wrong_winding",a,list(reversed(B)),n,d,axis),("nonplanar",a,B[:-1]+[(B[-1][0],B[-1][1],B[-1][2]+.01)],n,d,axis),("nonfinite",a[:-1]+[(math.inf,0.)],B,n,d,axis),("opposed_axis",a,B,n,d,(0.,0.,1.))]
    for name,A,BV,N,D,AX in variants:
        r,p,_=candidate(A,BV,N,D,AX,False);assert not p;controls.append((name,r))
    # Explicit old-empty small-face and shallow/overlap controls; no change to old small path.
    small=regular(8,1.,0.); smallB=B_from_chart(small,n,d)
    r,p,_=candidate(small,smallB,n,d,axis,False);assert r=="small_preserved" and not p;controls.append(("subcap_empty",r))
    B=B_from_chart(regular(32,1.,0.),n,1e-11)
    r,p,_=candidate(a,B,n,1e-11,axis,False);assert not p;controls.append(("near_coplanar_empty",r))
    thin=[(x,y*1e-11) for x,y in a];B=B_from_chart(thin,n,d)
    r,p,_=candidate(thin,B,n,d,axis,False);assert not p;controls.append(("sliver",r))
    B=B_from_chart(regular(32,1.,0.),n,d)
    for name in ["nonuniform_scale","shear","reflection"]:
        r,p,_=candidate(a,B,n,d,axis,False,rigid=False);assert r=="transform" and not p;controls.append((name,r))
    large=regular(256,1.,0.);B=B_from_chart(large,n,d)
    r,p,w=candidate(large,B,n,d,axis,False);assert r=="recovered" and w==65536;controls.append(("pair_limit_256",r,w))
    large=regular(257,1.,0.);B=B_from_chart(large,n,d)
    r,p,w=candidate(large,B,n,d,axis,False);assert r=="budget" and not p;controls.append(("over_limit_257",r,w))
    return {"stats":stats,"max_contacts":maxcnt,"max_pairs":maxpairs,"false":false,"controls":controls,"seconds":time.monotonic()-start}

if __name__ == "__main__":
    native=load_native(sys.argv[1])
    print("NATIVE COMPLETE",native,file=sys.stderr,flush=True)
    print(json.dumps({"native_replay":native,"synthetic":synthetic()},indent=2))
