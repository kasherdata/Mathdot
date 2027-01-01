"""Offline convex power cell volume solver for game assets; independent prototype."""
import argparse, json, math, os, sys, tempfile
from pathlib import Path
from collections import Counter
import numpy as np
from scipy.optimize import linprog
from scipy.spatial import ConvexHull, HalfspaceIntersection, QhullError
from scipy.spatial.distance import pdist

class Rejected(ValueError): pass

def require(ok, message):
    if not ok: raise Rejected(message)

def scalar(x,label):
    require(type(x) in (int,float) and math.isfinite(x), f"{label} must be finite")
    return float(x)

def matrix(x, label, width):
    try: a=np.asarray(x,dtype=float)
    except (TypeError,ValueError): raise Rejected(f"{label}: invalid array")
    require(a.ndim==2 and a.shape[1]==width and np.all(np.isfinite(a)),f"{label}: expected finite Nx{width}")
    return a

def mesh_checks(v,f,eps):
    # Edges must occur exactly twice, oppositely oriented. Reject disconnected or unreferenced mesh.
    require(len(v)>=4 and len(f)>=4,"need a 3D closed mesh")
    E=Counter(); T=set();used=set()
    for a,b,c in f:
        require(len({a,b,c})==3,"degenerate triangle indices")
        require(np.linalg.norm(np.cross(v[b]-v[a],v[c]-v[a]))>eps,"degenerate triangle area")
        t=tuple(sorted((a,b,c)));require(t not in T,"duplicate triangle");T.add(t);used.update(t)
        E.update(((a,b),(b,c),(c,a)))
    require(len(used)==len(v),"unused vertices")
    require(all(n==1 and E[(b,a)]==1 for (a,b),n in E.items()),"mesh is not closed with consistent winding")
    # Connected and Euler characteristic 2 for sphere topology.
    adj={i:[] for i in range(len(v))}
    for a,b in E:adj[a].append(b)
    seen={0};todo=[0]
    while todo:
        a=todo.pop()
        for b in adj[a]:
            if b not in seen:seen.add(b);todo.append(b)
    require(len(seen)==len(v) and len(v)-len(E)//2+len(f)==2,"mesh topology is not a connected convex shell")
    vol=float(sum(np.dot(v[a],np.cross(v[b],v[c])) for a,b,c in f)/6)
    require(vol>eps,"non-positive/degenerate volume or inward winding")
    return vol

def input_domain(doc):
    require(isinstance(doc,dict),"document must be an object")
    raw=matrix(doc.get("vertices"),"vertices",3)
    require(4<=len(raw)<=256,"domain accepts 4..256 vertices")
    lo=np.min(raw,axis=0);hi=np.max(raw,axis=0);scale=float(max(hi-lo))
    require(np.isfinite(scale) and scale>0,"degenerate domain")
    origin=lo+(hi-lo)/2;v=(raw-origin)/scale
    require(len(np.unique(v,axis=0))==len(v),"duplicate domain vertices")
    ff=doc.get("triangles")
    require(isinstance(ff,list) and 4<=len(ff)<=512,"triangles: expected 4..512 triples")
    require(all(isinstance(row,list) and len(row)==3 and all(type(i) is int and 0<=i<len(v) for i in row) for row in ff),"triangle index invalid")
    f=np.asarray(ff,dtype=int)
    vol=mesh_checks(v,f,1e-12)
    # A convex outward oriented input surface has every vertex on the inward side of every triangle plane.
    for a,b,c in f:
        n=np.cross(v[b]-v[a],v[c]-v[a]);n/=np.linalg.norm(n)
        require(float(max((v-v[a])@n))<=1e-9,"nonconvex mesh, inward triangle or unsupported geometry")
    try:hull=ConvexHull(v)
    except QhullError as e:raise Rejected("degenerate domain convex hull") from e
    require(abs(hull.volume-vol)<=1e-8*max(hull.volume,1e-12),"mesh shell volume differs from convex hull")
    # QHull may have repeated supporting planes from triangulated coplanar facets.
    a=[];b=[]
    for eq in hull.equations:
        n=eq[:3];offset=-eq[3]
        if any(np.linalg.norm(n-u)<1e-10 and abs(offset-z)<1e-10 for u,z in zip(a,b)):continue
        a.append(n);b.append(offset)
    return v,np.asarray(a),np.asarray(b),float(hull.volume),origin,scale

def bounds_cell(p,w,i,a,b):
    idx=np.flatnonzero(np.arange(len(p))!=i)
    q=2*(p[idx]-p[i]);r=np.sum(p[idx]**2,axis=1)-np.sum(p[i]**2)+w[i]-w[idx]
    norm=np.linalg.norm(q,axis=1)
    return np.vstack([a,q/norm[:,None]]),np.r_[b,r/norm],idx

def cell(p,w,i,a,b,vol):
    A,B,idx=bounds_cell(p,w,i,a,b)
    r=linprog([0,0,0,-1],A_ub=np.c_[A,np.ones(len(A))],b_ub=B,bounds=[(None,None)]*4,method="highs",options={"time_limit":2})
    if not r.success or r.x[-1]<1e-9:raise Rejected("vanished/degenerate cell or interior LP failure")
    try:
        v=HalfspaceIntersection(np.c_[A,-B],r.x[:3]).intersections
        # deterministic lexicographic vertex order, do not merge nearby points.
        v=v[np.lexsort((v[:,2],v[:,1],v[:,0]))]
        h=ConvexHull(v)
    except (QhullError, ValueError) as e:raise Rejected("degenerate cell intersection") from e
    require(len(v)>=4 and h.volume>1e-10*vol,"vanished/degenerate cell")
    # derivative from contact areas, raw Euclidean distance.
    d=np.zeros(len(p));f=[]
    for s,eq in zip(h.simplices,h.equations):
        tr=v[s];cr=np.cross(tr[1]-tr[0],tr[2]-tr[0])
        k=int(np.argmin(abs(A@tr.mean(axis=0)-B)))
        if k>=len(a):
            j=idx[k-len(a)]; d[j]-=np.linalg.norm(cr)/(4*np.linalg.norm(p[i]-p[j]))
        if np.dot(cr,eq[:3])<0:s=s[[0,2,1]]
        # rotate to smallest index, preserve orientation
        f.append(tuple(np.roll(s,-int(np.argmin(s))).tolist()))
    f=np.asarray(sorted(f),int);d[i]=-sum(d)
    return h.volume,d,v,f

def cells(p,w,a,b,vol):
    r=[cell(p,w,i,a,b,vol) for i in range(len(p))]
    return np.array([x[0] for x in r]),np.array([x[1] for x in r]),r

def solve(doc, *, min_compactness=.03,max_relative_error=.02,max_iterations=24):
    v,a,b,vol,origin,scale=input_domain(doc)
    p=(matrix(doc.get("sites"),"sites",3)-origin)/scale
    n=len(p)
    require(2<=n<=64,"site count must be 2..64")
    require(np.all(p@a.T<=b+1e-10),"site lies outside convex domain")
    require(min(pdist(p))>1e-7,"coincident or numerically close sites")
    f=np.asarray(doc.get("fractions"),dtype=float)
    require(f.shape==(n,) and np.all(np.isfinite(f)) and np.all(f>=1e-6) and abs(float(sum(f))-1)<=1e-10,"fractions must be >=1e-6 and sum to 1")
    target=f*vol
    require(.001<=min_compactness<=1 and 1e-5<=max_relative_error<=.02,"unsupported quality/tolerance option")
    w=np.zeros(n);volumes,J,r=cells(p,w,a,b,vol);ordinary=volumes.copy();it=0
    for it in range(max_iterations+1):
        err=max(abs(volumes-target)/target)
        if err<=max_relative_error:break
        require(it<max_iterations,"target tolerance not met within iteration budget")
        try:d=np.r_[np.linalg.solve((J+J.T)[:-1,:-1]/2,(target-volumes)[:-1]),0]
        except np.linalg.LinAlgError as e:raise Rejected("singular active cell graph") from e
        old=np.linalg.norm(volumes-target);step=1
        for _ in range(20):
            try:trial=cells(p,w+d*step,a,b,vol)
            except Rejected:step*=.5;continue
            if np.linalg.norm(trial[0]-target)<old:break
            step*=.5
        else:raise Rejected("no safe Newton step; cells would vanish or error not decrease")
        w+=d*step;volumes,J,r=trial
    require(abs(sum(volumes)-vol)<=1e-7*vol,"partition volume not conserved")
    result=[]
    for i,(vv,_,verts,tri) in enumerate(r):
        A,B,_=bounds_cell(p,w,i,a,b)
        require(np.max(verts@A.T-B)<=1e-8,"cell outside its halfspaces; nonoverlap not certified")
        mv=mesh_checks(verts,tri,1e-12)
        require(abs(mv-vv)<=max(1e-9*vv,1e-12),"cell hull volume disagrees with oriented shell")
        compact=float(vv/(np.pi/6*max(pdist(verts))**3))
        require(compact>=min_compactness,f"cell {i} compactness {compact:.6g} below {min_compactness}; refuse export")
        world=verts*scale+origin
        # Verify bounds and shell survive a float32 game mesh round trip, transformed back to normalized frame.
        with np.errstate(over='ignore',invalid='ignore'):
            stored=world.astype(np.float32).astype(float)
        require(np.all(np.isfinite(stored)),"world coordinates cannot be stored as finite float32")
        quant=(stored-origin)/scale
        require(np.max(abs(quant-verts))<=1e-6,"world float32 rounding exceeds normalization tolerance")
        try:qvol=mesh_checks(quant,tri,1e-12)
        except Rejected as e:raise Rejected(f"cell {i} float32 mesh invalid: {e}") from e
        require(abs(qvol-vv)<=max(1e-7*vol,1e-4*vv),"float32 volume loss unsafe")
        require(np.max(quant@A.T-B)<=1e-6,"float32 mesh violates conservative halfspace tolerance")
        result.append({"id":i,"target_fraction":float(f[i]),"actual_fraction":float(vv/vol),"compactness":compact,
                       "vertices":world.tolist(),"triangles":tri.tolist()})
    return {"schema":"mathdot-convex-power-cells-v1","cells":result,"iterations":it,
            "max_relative_error":float(max(abs(volumes-target)/target)),
            "ordinary_max_relative_error":float(max(abs(ordinary-target)/target)),
            "volume_sum_fraction":float(sum(volumes)/vol),
            "weights_normalized":w.tolist(),"normalization_origin":origin.tolist(),"normalization_scale":scale,
            "min_compactness":min_compactness,"float32_validation":"checked within normalized tolerances; exact geometric nonoverlap is double precision halfspace model only"}

def validate_cli_numeric_json(doc):
    """JSON CLI accepts literal finite numbers; programmatic solve stays unchanged."""
    require(isinstance(doc,dict),"document must be an object")
    def numeric(x):
        if type(x) not in (int,float):return False
        try:return math.isfinite(x)
        except OverflowError:return False
    for name in ("vertices","sites"):
        rows=doc.get(name)
        require(isinstance(rows,list) and all(isinstance(row,list) and len(row)==3 and all(numeric(x) for x in row) for row in rows),
                f"{name}: expected finite JSON number triples (not strings or booleans)")
    fractions=doc.get("fractions")
    require(isinstance(fractions,list) and all(numeric(x) for x in fractions),
            "fractions: expected finite JSON numbers (not strings or booleans)")


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input",type=Path);ap.add_argument("output",type=Path)
    ap.add_argument("--min-compactness",type=float,default=.03)
    ap.add_argument("--max-relative-error",type=float,default=.002)
    ns=ap.parse_args()
    try:
        require(not ns.output.exists(),"output already exists")
        require(ns.input.stat().st_size<=1_000_000,"input exceeds 1 MB")
        doc=json.loads(ns.input.read_text())
        validate_cli_numeric_json(doc)
        out=solve(doc,min_compactness=scalar(ns.min_compactness,"compactness"),max_relative_error=scalar(ns.max_relative_error,"relative error"))
        # Publish only complete validated output, never overwrite existing artifact.
        tmp=None
        try:
            with tempfile.NamedTemporaryFile("w",dir=ns.output.parent,delete=False) as fo:
                tmp=fo.name;json.dump(out,fo,sort_keys=True,allow_nan=False);fo.write("\n")
            os.link(tmp,ns.output)
        finally:
            if tmp:os.unlink(tmp)
        print(json.dumps({"status":"ok","cells":len(out["cells"]),"max_relative_error":out["max_relative_error"]}))
    except (Rejected,ValueError,TypeError,OSError) as e:
        print(json.dumps({"status":"rejected","reason":str(e)}),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
