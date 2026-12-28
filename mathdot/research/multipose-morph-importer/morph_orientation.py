#!/usr/bin/env python3
"""Offline exact local projected-area check over explicitly authored convex morph poses."""
from __future__ import annotations
import argparse
import json
import math
import re
import struct
import sys
from fractions import Fraction
from pathlib import Path

MAX_FILE = 128 * 1024 * 1024
MAX_JSON = 4 * 1024 * 1024
MAX_MANIFEST = 64 * 1024
MAX_VERTICES = 200_000
MAX_TARGETS = 32
MAX_POSES = 64
MAX_COMPONENTS = 2_000_000
MAX_TRIANGLES = 100_000
MAX_REPORT = 1000

class Unsupported(ValueError):
    pass

class Exhausted(RuntimeError):
    pass

class Budget:
    def __init__(self, maximum):
        self.maximum = maximum
        self.used = 0
    def tick(self, n=1):
        if n < 0 or self.used + n > self.maximum:
            raise Exhausted("global work budget exhausted")
        self.used += n

def need(ok, msg):
    if not ok:
        raise Unsupported(msg)

def integer(x, name, lo=0, hi=None):
    need(type(x) is int and x >= lo and (hi is None or x <= hi),
         f"invalid {name}")
    return x

def get_item(items, i, name):
    need(isinstance(items, list), f"invalid {name} list")
    return items[integer(i, name, hi=len(items)-1)]

def bounded_read(path, limit):
    with Path(path).open("rb") as f:
        data = f.read(limit + 1)
    need(len(data) <= limit, "input exceeds size limit")
    return data

def json_data(b):
    def reject(_):
        raise Unsupported("nonfinite JSON literal")
    def unique(pairs):
        obj = {}
        for k, v in pairs:
            need(k not in obj, "duplicate JSON key")
            obj[k] = v
        return obj
    try:
        result = json.loads(b.decode("utf-8"), parse_constant=reject,
                            object_pairs_hook=unique)
    except (UnicodeError, json.JSONDecodeError, RecursionError, ValueError) as exc:
        raise Unsupported("invalid JSON") from exc
    need(isinstance(result, dict), "JSON object required")
    return result

def unpack_glb(data):
    need(12 <= len(data) <= MAX_FILE, "GLB size out of bounds")
    magic, ver, length = struct.unpack_from("<4sII", data)
    need(magic == b"glTF" and ver == 2 and length == len(data), "invalid GLB header")
    chunks = []
    off = 12
    while off < len(data):
        need(off + 8 <= len(data), "truncated chunk header")
        n, typ = struct.unpack_from("<II", data, off)
        off += 8
        need(n % 4 == 0 and n <= len(data)-off, "bad chunk alignment or bounds")
        need(len(chunks) < 2, "unexpected additional GLB chunk")
        chunks.append((typ, memoryview(data)[off:off+n]))
        off += n
    need(len(chunks)==2 and chunks[0][0]==0x4E4F534A and chunks[1][0]==0x004E4942,
         "only JSON then internal BIN GLB supported")
    need(len(chunks[0][1]) <= MAX_JSON, "GLB JSON exceeds limit")
    doc = json_data(bytes(chunks[0][1]))
    asset = doc.get("asset")
    need(isinstance(asset, dict) and asset.get("version") == "2.0", "unsupported glTF version")
    need(not doc.get("extensionsRequired"), "required extensions out of scope")
    bufs = doc.get("buffers")
    need(isinstance(bufs, list) and len(bufs)==1 and isinstance(bufs[0], dict)
         and "uri" not in bufs[0], "external or multiple buffers out of scope")
    declared = integer(bufs[0].get("byteLength"), "buffer length", 1, MAX_FILE)
    raw = chunks[1][1]
    need(declared <= len(raw) <= declared+3, "BIN declared length mismatch")
    return doc, raw[:declared]

def read_access(doc, raw, number, kind, floating=False, expected=None):
    a = get_item(doc.get("accessors"), number, "accessor")
    need(isinstance(a, dict) and a.get("type")==kind and not a.get("normalized")
         and "sparse" not in a and not a.get("extensions"), "unsupported accessor")
    ct = a.get("componentType")
    need(type(ct) is int, "invalid component type")
    if floating:
        need(ct==5126 and kind=="VEC3", "POSITION must be float32 VEC3")
        size, comps, fmt = 4, 3, "<III"
    else:
        types = {5121:(1,"<B"), 5123:(2,"<H"), 5125:(4,"<I")}
        need(kind=="SCALAR" and ct in types, "unsupported index accessor")
        size, fmt = types[ct]
        comps = 1
    maximum = MAX_VERTICES if floating else 3*MAX_TRIANGLES
    count = integer(a.get("count"), "accessor count", 1, maximum)
    need(expected is None or count == expected, "target count mismatch")
    v = get_item(doc.get("bufferViews"), a.get("bufferView"), "bufferView")
    need(isinstance(v, dict) and type(v.get("buffer")) is int and v.get("buffer")==0
         and not v.get("extensions"), "unsupported bufferView")
    off = integer(v.get("byteOffset",0), "view offset", hi=len(raw))
    length = integer(v.get("byteLength"), "view length", 1, len(raw))
    need(off + length <= len(raw), "bufferView exceeds BIN")
    local = integer(a.get("byteOffset",0), "accessor offset", hi=length)
    elem = size * comps
    stride = integer(v.get("byteStride",elem), "stride", elem, 252)
    need(stride % size == 0 and (off+local)%size==0,
         "accessor alignment not supported")
    if "byteStride" in v:
        need(floating and stride>=4 and stride%4==0, "unsupported explicit stride")
    need(local+(count-1)*stride+elem <= length, "accessor exceeds bufferView")
    if floating:
        return [tuple(f32_grid(b) for b in struct.unpack_from(fmt,raw,off+local+i*stride))
                for i in range(count)]
    return [struct.unpack_from(fmt,raw,off+local+i*stride)[0] for i in range(count)]

def f32_grid(bits):
    sign = -1 if bits>>31 else 1
    exp, frac = (bits>>23)&255, bits&0x7fffff
    need(exp != 255, "nonfinite POSITION")
    return sign*(frac if exp==0 else ((1<<23)|frac)<<(exp-1))

def weight(s):
    if type(s) is int:
        f = Fraction(s)
    else:
        need(type(s) is str and len(s)<=24 and re.fullmatch(r"[0-9]+(?:/[1-9][0-9]*)?",s),
             "weight must be bounded integer/dyadic string")
        terms=s.split("/")
        den=int(terms[1]) if len(terms)==2 else 1
        need(den <= 1<<24 and den & (den-1)==0, "dyadic denominator required")
        f=Fraction(s)
    need(0 <= f <= 1 and f.denominator<=1<<24, "weight outside supported [0,1]")
    return f

def select_geometry(doc, raw, manifest, max_triangles):
    need(set(manifest)=={"mesh","primitive","reference_pose","poses"},
         "manifest keys must be mesh, primitive, reference_pose, poses")
    mesh = get_item(doc.get("meshes"),manifest["mesh"],"mesh")
    need(isinstance(mesh,dict), "invalid mesh")
    prim = get_item(mesh.get("primitives"),manifest["primitive"],"primitive")
    need(isinstance(prim,dict) and type(prim.get("mode",4)) is int
         and prim.get("mode",4)==4 and not prim.get("extensions"),"only uncompressed TRIANGLES")
    attrs=prim.get("attributes")
    need(isinstance(attrs,dict) and "POSITION" in attrs,"POSITION required")
    target=prim.get("targets",[])
    need(isinstance(target,list) and len(target)<=MAX_TARGETS,"target limit")
    poses=manifest["poses"]
    need(isinstance(poses,list) and 1<=len(poses)<=MAX_POSES
         and all(isinstance(w,list) and len(w)==len(target) for w in poses),"pose count/weight length mismatch")
    ref=integer(manifest["reference_pose"],"reference pose",hi=len(poses)-1)
    w=[[weight(x) for x in row] for row in poses]
    denom=max((x.denominator for row in w for x in row),default=1)
    wi=[[int(x*denom) for x in row] for row in w]
    # Preflight component budget before constructing target arrays.
    ba=get_item(doc.get("accessors"),attrs["POSITION"],"base accessor")
    need(isinstance(ba,dict),"invalid base accessor")
    count=integer(ba.get("count"),"vertex count",1,MAX_VERTICES)
    need(3*count*(1+len(target))<=MAX_COMPONENTS,"position component budget exceeded")
    base=read_access(doc,raw,attrs["POSITION"],"VEC3",True)
    ds=[]
    for j,t in enumerate(target):
        need(isinstance(t,dict),"invalid target")
        if "POSITION" not in t:
            need(all(row[j]==0 for row in wi),"used target lacks POSITION")
            ds.append(None)
        else:
            ds.append(read_access(doc,raw,t["POSITION"],"VEC3",True,len(base)))
    if "indices" in prim:
        ids=read_access(doc,raw,prim["indices"],"SCALAR")
    else:
        ids=range(count)
    need(len(ids)%3==0 and len(ids)//3<=max_triangles,"triangle count or budget")
    need(all(0<=i<count for i in ids),"index out of range")
    return base,ds,ids,wi,denom,ref

def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))
def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def determinant(e,f):
    return e[0]*f[1]-e[1]*f[0]
def dot(a,b):
    return a[0]*b[0]+a[1]*b[1]

def projected_matrices(base,ds,tri,weights,denom,ref,budget):
    budget.tick(len(weights)*(1+len(ds)))
    a,b,c=tri
    e0,f0=sub(base[b],base[a]),sub(base[c],base[a])
    edges=[(sub(d[b],d[a]),sub(d[c],d[a])) if d is not None else None for d in ds]
    posed=[]
    for row in weights:
        e=[denom*x for x in e0]; f=[denom*x for x in f0]
        for k,W in enumerate(row):
            if W and edges[k] is not None:
                de,df=edges[k]
                for j in range(3):
                    e[j]+=W*de[j]; f[j]+=W*df[j]
        posed.append((e,f))
    # Remove a common positive power-of-two factor, exact and sign-invariant.
    nonzero=[abs(q) for m in posed for col in m for q in col if q]
    if nonzero:
        shift=min((v&-v).bit_length()-1 for v in nonzero)
        if shift:
            posed=[([x>>shift for x in e],[x>>shift for x in f]) for e,f in posed]
    n=cross(*posed[ref])
    axis=max(range(3),key=lambda i:abs(n[i]))
    if n[axis]==0:
        return None,None
    u,v=(axis+1)%3,(axis+2)%3
    if n[axis]<0: u,v=v,u
    M=[((e[u],e[v]),(f[u],f[v])) for e,f in posed]
    return M, [u,v]

def cone(M,budget):
    P=[((a+d,b-c),(a-d,b+c)) for ((a,c),(b,d)) in M]
    directions=[(sum(x[0] for x,y in P),sum(x[1] for x,y in P)),
                (1,0),(-1,0),(0,1),(0,-1)]
    for d in directions:
        d2=dot(d,d)
        if d2==0: continue
        works=True
        for x,y in P:
            budget.tick()
            t=dot(d,x)
            if t<=0 or t*t<=d2*dot(y,y):
                works=False
                break
        if works:return True
    return False

def check_projected(M,budget,triple_cap):
    m=len(M)
    budget.tick(m)
    v=[determinant(*A) for A in M]
    def bad(indices,witness,route):
        e=[sum(M[i][0][j]*w for i,w in zip(indices,witness)) for j in range(2)]
        f=[sum(M[i][1][j]*w for i,w in zip(indices,witness)) for j in range(2)]
        den=sum(witness)
        if den<=0 or any(w<0 for w in witness) or determinant(e,f)>0:
            raise RuntimeError("internal invalid witness")
        return ("projected_nonpositive",route,
                [{"pose":i,"weight":str(Fraction(w,den))} for i,w in zip(indices,witness)])
    for i,x in enumerate(v):
        if x<=0:return bad([i],[1],"vertex")
    if cone(M,budget):
        return "projected_positive","cone",None
    n=[[0]*m for _ in range(m)]
    adj=[[] for _ in range(m)]
    for i in range(m):
        for j in range(i+1,m):
            budget.tick()
            q=determinant(M[i][0],M[j][1])+determinant(M[j][0],M[i][1])
            n[i][j]=n[j][i]=q
            if q>=0:continue
            adj[i].append(j);adj[j].append(i)
            a=v[i]+v[j]-q;b=q-2*v[i]
            if a>0 and b<0 and -b<2*a and 4*a*v[i]<=b*b:
                return bad([i,j],[2*a+b,-b],"edge")
    wedge=sum(len(L)*(len(L)-1)//2 for L in adj)
    full=m*(m-1)*(m-2)//6
    def triples():
        if full and 2*wedge>=full:
            for i in range(m):
                for j in range(i+1,m):
                    for k in range(j+1,m):
                        yield i,j,k
        else:
            for center,L in enumerate(adj):
                for p,j in enumerate(L):
                    for k in L[p+1:]:
                        budget.tick()
                        if n[j][k]<0 and center>min(j,k):continue
                        yield tuple(sorted((center,j,k)))
    tested=0
    for i,j,k in triples():
        if tested>=triple_cap:
            return "unknown","triangle triple budget exhausted",None
        budget.tick();tested+=1
        a=v[i]+v[j]-n[i][j];c=v[i]+v[k]-n[i][k]
        b=2*v[i]-n[i][j]-n[i][k]+n[j][k]
        d=n[i][j]-2*v[i];e=n[i][k]-2*v[i]
        D=4*a*c-b*b;S=b*e-2*c*d;T=b*d-2*a*e
        if D<0:D,S,T=-D,-S,-T
        if D>0 and S>0 and T>0 and S+T<D:
            W=(D-S-T,S,T)
            val=v[i]*W[0]**2+v[j]*W[1]**2+v[k]*W[2]**2+n[i][j]*W[0]*W[1]+n[i][k]*W[0]*W[2]+n[j][k]*W[1]*W[2]
            if val<=0:return bad([i,j,k],W,"triple")
    return "projected_positive","exhausted required supports",None

def validate(data,manifest,max_triangles=10000,triple_cap=2000,max_work=2_000_000,max_report=100):
    need(type(max_triangles) is int and 1<=max_triangles<=MAX_TRIANGLES,"invalid triangle limit")
    need(type(triple_cap) is int and 0<=triple_cap<=100000,"invalid triple limit")
    need(type(max_work) is int and 0<=max_work<=100_000_000,"invalid work limit")
    need(type(max_report) is int and 0<=max_report<=MAX_REPORT,"invalid report limit")
    doc,raw=unpack_glb(data)
    base,ds,ids,weights,denom,ref=select_geometry(doc,raw,manifest,max_triangles)
    counts={"projected_positive":0,"projected_nonpositive":0,"unknown":0}
    reasons={}; details=[];budget=Budget(max_work); total=len(ids)//3
    for t in range(total):
        try:
            M,axes=projected_matrices(base,ds,ids[3*t:3*t+3],weights,denom,ref,budget)
            if M is None: result,why,witness="unknown","degenerate reference triangle",None
            else:result,why,witness=check_projected(M,budget,triple_cap)
        except Exhausted:
            n=total-t
            counts["unknown"]+=n
            reasons["global work budget exhausted"]=reasons.get("global work budget exhausted",0)+n
            if len(details)<max_report:details.append({"triangle":t,"status":"unknown","reason":"global work budget exhausted","remaining_unknown":n})
            break
        counts[result]+=1
        reasons[why]=reasons.get(why,0)+1
        if result!="projected_positive" and len(details)<max_report:
            obj={"triangle":t,"status":result,"reason":why,"projection_axes":axes}
            if witness is not None:obj["witness"]=witness
            details.append(obj)
    return {"scope":"fixed signed local projection over explicit convex authored pose blends, not 3D inversion",
            "mesh":manifest["mesh"],"primitive":manifest["primitive"],"reference_pose":ref,
            "pose_count":len(weights),"triangle_count":total,"counts":counts,"reasons":reasons,
            "work_units":budget.used,"details":details,"complete":counts["unknown"]==0}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--glb",required=True)
    p.add_argument("--poses",required=True)
    p.add_argument("--out",help="new report path only; otherwise stdout")
    p.add_argument("--max-triangles",type=int,default=10000)
    p.add_argument("--max-triples",type=int,default=2000)
    p.add_argument("--max-work",type=int,default=2_000_000)
    p.add_argument("--max-report",type=int,default=100)
    a=p.parse_args(argv)
    try:
        report=validate(bounded_read(a.glb,MAX_FILE),json_data(bounded_read(a.poses,MAX_MANIFEST)),
                        a.max_triangles,a.max_triples,a.max_work,a.max_report)
        status=2 if report["counts"]["unknown"] else 1 if report["counts"]["projected_nonpositive"] else 0
    except (Unsupported,OSError,TypeError,KeyError,OverflowError,struct.error,RecursionError) as e:
        # Do not include private filesystem paths or input data in the report.
        report={"complete":False,"status":"unknown","reason":str(e) if isinstance(e,Unsupported) else "malformed or unavailable input"}
        status=2
    payload=json.dumps(report,indent=2)+"\n"
    if a.out:
        try:
            with Path(a.out).open("x",encoding="utf-8") as f:f.write(payload)
        except OSError:
            print("cannot create a new report file",file=sys.stderr)
            return 2
    else:sys.stdout.write(payload)
    return status

if __name__=="__main__":
    raise SystemExit(main())
