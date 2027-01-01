"""Original synthetic linear-motion segment/capsule clearance bound."""
import json
import numpy as np
from pathlib import Path
rng=np.random.default_rng(8732)
N=6000
# Fixed upright capsule at beginning, with common translation and varying relative motion.
R=.105+.0175
q0=np.zeros((N,2,3));q0[:,0,1]=-.22;q0[:,1,1]=.22
ang=rng.uniform(0,2*np.pi,N);rad=rng.uniform(.06,.19,N)
center=np.stack((rad*np.cos(ang),rng.uniform(-.25,.25,N),rad*np.sin(ang)),axis=-1)
axis=rng.normal(size=(N,3));axis/=np.linalg.norm(axis,axis=-1,keepdims=True)
span=rng.uniform(.025,.09,N)
p0=np.stack([center-axis*span[:,None]/2,center+axis*span[:,None]/2],axis=1)
shared=rng.normal(size=(N,3));shared/=np.linalg.norm(shared,axis=-1,keepdims=True)
shared*=rng.uniform(0,.16,N)[:,None]
amps=np.repeat([.003,.025,.09],N//3)
def jitter():
    z=rng.normal(size=(N,2,3));z/=np.linalg.norm(z,axis=-1,keepdims=True);return z*amps[:,None,None]
p1=p0+shared[:,None,:]+jitter()
q1=q0+shared[:,None,:]+jitter()
# Independent sweep AABB endpoint hull vs shared-time relative endpoint differences.
def aabb_distance(lo,hi):
    gap=np.maximum(0,np.maximum(lo,-hi))
    return np.sqrt((gap*gap).sum(axis=-1))
p=np.stack((p0,p1),axis=1);q=np.stack((q0,q1),axis=1)
ind=aabb_distance(p.min((1,2))-q.max((1,2)),p.max((1,2))-q.min((1,2)))
diff=p[:,:,:,None,:]-q[:,:,None,:,:]
rel=aabb_distance(diff.min((1,2,3)),diff.max((1,2,3)))
assert np.all(rel+1e-14>=ind)
clear_ind=ind>R;clear_rel=rel>R
# Independent dense sweep reference from exact per-time segment distances.
def dot(a,b):return (a*b).sum(axis=-1)
def point_seg(a,b,c):
    d=c-b;t=np.clip(dot(a-b,d)/np.maximum(dot(d,d),1e-30),0,1)
    return dot(a-(b+t[:,None]*d),a-(b+t[:,None]*d))
def segdist(p,q):
    a,b=p[:,0],p[:,1];c,d=q[:,0],q[:,1]
    u=b-a;v=d-c;k=a-c
    x=dot(u,u);y=dot(v,v);z=dot(u,v);u0=dot(u,k);v0=dot(v,k)
    det=x*y-z*z
    s=np.divide(z*v0-y*u0,det,out=np.zeros_like(det),where=det>1e-20)
    t=np.divide(x*v0-z*u0,det,out=np.zeros_like(det),where=det>1e-20)
    mid=k+s[:,None]*u-t[:,None]*v
    interior=np.where((s>=0)&(s<=1)&(t>=0)&(t<=1)&(det>1e-20),dot(mid,mid),np.inf)
    return np.sqrt(np.minimum.reduce([point_seg(a,c,d),point_seg(b,c,d),point_seg(c,a,b),point_seg(d,a,b),interior]))
mn=np.full(N,np.inf)
for t in np.linspace(0,1,257):
    mn=np.minimum(mn,segdist(p0+(p1-p0)*t,q0+(q1-q0)*t))
sample_hits=mn<R
cuts=[]
for k in range(3):
    sl=slice(k*(N//3),(k+1)*(N//3))
    cuts.append({"relative_motion_max_m":float(amps[sl][0]),
        "independent_clear":int(clear_ind[sl].sum()),"relative_clear":int(clear_rel[sl].sum()),
        "sample_hits":int(sample_hits[sl].sum())})
res={"scope":"linear endpoint motion, capsule axis, no actual solver/rotation/body mesh, dense sampled check not exact CCD",
     "cases":N,"independent_clear":int(clear_ind.sum()),"relative_clear":int(clear_rel.sum()),
     "sampled_hits":int(sample_hits.sum()),"false_clear_relative_sampled":int((clear_rel&sample_hits).sum()),"bins":cuts}
# Constructed Stage6-style endpoint-clear midpoint collision; same hair segment
# translates transversely while sharing shoulder axis alignment.
endpoint=np.hypot(.03,.121);mid=.121
res["constructed_case"]={"endpoint_distance_mm":1000*endpoint,"mid_distance_mm":1000*mid,
                         "target_radius_mm":R*1000,"illustrative_existing_inflated_radius_mm":(R+.52*.002)*1000}
assert endpoint>R+.52*.002 and mid<R
print(json.dumps(res,indent=2))
Path("results.json").write_text(json.dumps(res,indent=2))
