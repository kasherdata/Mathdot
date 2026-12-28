import json, math, copy
import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation
from local_mass_properties import compute, Rejected

rng=np.random.default_rng(22410)
def make(v):
    v=np.asarray(v,float)
    hull=ConvexHull(v)
    faces=[]
    for s,eq in zip(hull.simplices,hull.equations):
        a,b,c=v[s]
        if np.dot(np.cross(b-a,c-a),eq[:3])<0:s=s[[0,2,1]]
        faces.append(s.tolist())
    return {"vertices":v.tolist(),"triangles":faces}

errors=np.zeros(3)
checks=0
for i in range(240):
    d=np.exp(rng.uniform(-3,3,3))
    R=Rotation.random(random_state=rng).as_matrix()
    center=rng.uniform(-5,5,3)
    signs=np.array([[x,y,z] for x in (-.5,.5) for y in (-.5,.5) for z in (-.5,.5)])
    v=(signs*d)@R.T+center
    p=compute(make(v.astype(np.float32).astype(float)))
    V=np.prod(d)
    I=R@np.diag(V/12*(np.sum(d*d)-d*d))@R.T
    actual_center=np.array(p["local_reference"])+p["local_centroid_offset"]
    err=np.array([abs(p["volume"]/V-1),np.linalg.norm(actual_center-center)/max(d),np.linalg.norm(np.array(p["centroidal_inertia"])-I)/np.linalg.norm(I)])
    assert np.all(err < [1e-4,1e-4,1e-3]),(i,err)
    errors=np.maximum(errors,err)
    checks+=1

# Exact axis-aligned tetrahedron volume, centroid and central inertia.
v=np.array([[0,0,0],[2,0,0],[0,3,0],[0,0,4]],float)
doc=make(v);p=compute(doc)
mu=np.sum(v,axis=0)/4
C=(v.T@v/4-np.outer(mu,mu))/5 * 4
I=np.trace(C)*np.eye(3)-C
assert abs(p["volume"]-4)<1e-13
assert np.max(abs(np.array(p["local_reference"])+p["local_centroid_offset"]-mu))<1e-13
assert np.max(abs(np.array(p["centroidal_inertia"])-I))<1e-13
checks+=1
# Compute identical original local geometry, not lossy world float32.
base=make(np.array([[x,y,z] for x in (0,1) for y in (0,2) for z in (0,3)],float))
ref=compute(base)
for offset in [1e3,1e6,1e9,1e12]:
    world=copy.deepcopy(base);world["vertices"]=(np.array(base["vertices"])+offset).tolist()
    r=compute(world)
    assert abs(r["volume"]-ref["volume"])<1e-12 and np.max(abs(np.array(r["centroidal_inertia"])-ref["centroidal_inertia"]))<1e-12
    checks+=1
bad=[]
d=copy.deepcopy(base);d["triangles"].pop();bad.append(d)
d=copy.deepcopy(base);d["triangles"][0].reverse();bad.append(d)
d=copy.deepcopy(base);d["triangles"].append(d["triangles"][0]);bad.append(d)
d=copy.deepcopy(base);d["vertices"]+=copy.deepcopy(d["vertices"]);d["triangles"] += [[x+8 for x in tr] for tr in base["triangles"]];bad.append(d)
d=copy.deepcopy(base);d["vertices"]=(np.array(d["vertices"])+1e9).astype(np.float32).astype(float).tolist();bad.append(d)
d=copy.deepcopy(base);d["vertices"][0]=[.5,1,1.5];bad.append(d)
# Review witness: normalized inertia is positive but physical rescale would
# produce a singular partially underflowed tensor.
d=copy.deepcopy(base);d["vertices"]=(np.array(d["vertices"])*[1e-64,5e-66,1e-65/3]).tolist();bad.append(d)
d=copy.deepcopy(base);d["vertices"]=(np.array(d["vertices"])*1e70).tolist();bad.append(d)
for d in bad:
    try: compute(d)
    except Rejected: checks+=1
    else: raise AssertionError("expected invalid input refusal")
print(json.dumps({"accepted":245,"rejected":len(bad),"checks":checks,"max_error_float32_local_box":errors.tolist()}))
