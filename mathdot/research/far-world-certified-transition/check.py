"""HLOD correspondence projection bound, budget arithmetic only.
Not a mesh simplifier, native HLOD, screen image or performance measurement.
"""
import json
import numpy as np
rng=np.random.default_rng(20270101)
n=12000
fov=rng.choice([40,60],n)
height=rng.choice([1080,1440,2160],n)
fy=height/(2*np.tan(np.deg2rad(fov/2)))
aspect=16/9
ty=np.tan(np.deg2rad(fov/2)); tx=ty*aspect
cz=rng.uniform(40,700,n)
cx=rng.uniform(-.9,.9,n)*tx*cz
cy=rng.uniform(-.9,.9,n)*ty*cz
h=rng.choice([4,12,24,48],(n,3)).astype(float)
e=rng.choice([.01,.02,.05,.10,.25,.5,1.,2.],n)
C=np.stack([cx,cy,cz],axis=1)
# 64 random points and all 8 cluster AABB corners, unknown but bounded
# pointwise correspondence error from the original projected mesh.
corners=np.array([[i,j,k] for i in (-1,1) for j in (-1,1) for k in (-1,1)])
P=C[:,None,:]+np.concatenate([rng.uniform(-1,1,(n,64,3)),np.broadcast_to(corners,(n,8,3))],axis=1)*h[:,None,:]
Z=P[...,2]; Y=P[...,1]; X=P[...,0]
vis=(Z>e[:,None])&(np.abs(X)<=tx[:,None]*Z)&(np.abs(Y)<=ty[:,None]*Z)
# Sample arbitrary unit directions plus a tangent-gradient adversarial
# direction for every point (rough local maximum projective change).
R=rng.normal(size=P.shape)
R/=np.linalg.norm(R,axis=-1,keepdims=True)
safeZ=np.maximum(Z,1e-9)
q=P[...,:2]/safeZ[...,None]
qnorm=np.linalg.norm(q,axis=-1)
rad=np.where(qnorm[...,None]>1e-12,q/np.maximum(qnorm[...,None],1e-12),np.array([1.,0.]))
gradient=np.concatenate([rad,-qnorm[...,None]],axis=-1)
gradient/=np.linalg.norm(gradient,axis=-1,keepdims=True)
errs=[]
for D in (R,gradient,-gradient):
    Q=P+e[:,None,None]*D
    z2=np.maximum(Q[...,2],1e-9)
    diff=np.linalg.norm(Q[...,:2]/z2[...,None]-q,axis=-1)*fy[:,None]
    errs.append(np.where(vis,diff,0.))
meas=np.maximum.reduce(errs).max(axis=1)
valid=vis.any(axis=1)
# Ordinary center distance and nearest AABB SSE (known HLOD practice);
# closest view-depth variant as additional ordinary comparison.
distance_center=np.linalg.norm(C,axis=1)
distance_box=np.linalg.norm(np.maximum(np.abs(C)-h,0),axis=1)
zmin=cz-h[:,2]
rmax=np.linalg.norm(np.abs(C[:,:2])+h[:,:2],axis=1)
safe=zmin>e
diag=np.sqrt(tx*tx+ty*ty)
slope=np.minimum(rmax/np.maximum(zmin,1e-9),diag)
bound=np.full(n,np.inf)
bound[safe]=fy[safe]*e[safe]*np.sqrt(1+slope[safe]**2)/(zmin[safe]-e[safe])
methods={"center_distance":fy*e/distance_center,
         "nearest_box_distance":fy*e/np.maximum(distance_box,1e-9),
         "nearest_view_depth":fy*e/np.maximum(zmin,1e-9),
         "perspective_correspondence_bound":bound}
assert np.all(meas[valid]<=bound[valid]+1e-9)
out={}
for threshold in (.5,1.,2.):
    d={}
    for k,v in methods.items():
        chosen=valid&(v<=threshold)
        false=chosen&(meas>threshold+1e-9)
        d[k]={"admitted":int(chosen.sum()),"sampled_threshold_violations":int(false.sum()),
              "max_observed_px_among_admitted":float(meas[chosen].max(initial=0))}
    d["sampled_oracle"]={"admitted":int((valid&(meas<=threshold)).sum())}
    out[str(threshold)]=d
# Calculated example, not actual asset or engine timings.
city=[]
for htri in (2000,8000,12000):
    for proxy in (40,80,120,200):
        near=50*htri
        far=3000*proxy
        overlap=far+100*htri
        city.append({"near_house_triangles":htri,"proxy_house_triangles":proxy,
                     "50_near_triangles":near,"3000_proxy_triangles":far,
                     "proxy_with_100_house_overlap_triangles":overlap,
                     "far_within_triangle_proxy":far<=near,
                     "overlap_within_triangle_proxy":overlap<=near})
# Illustrative dynamic-window schedule masks (RGBA channels, BC7 16 bytes/block).
atlas=[]
for side in (512,1024,2048):
    bytes_=sum(((max(1,side>>j)+3)//4)**2*16 for j in range(side.bit_length()))
    atlas.append({"atlas_side":side,"one_BC7_full_mip_chain_bytes":bytes_,
                  "30_clusters_single_map_bytes":bytes_*30,"30_clusters_three_maps_bytes":bytes_*90})
print(json.dumps({"scope":"calculated analytical correspondence bound; no mesh simplification, actual render or visibility guarantee",
    "cases":n,"cases_with_visible_sample":int(valid.sum()),"samples_per_case":72*3,
    "perspective_bound_sampled_violations":int((valid&(meas>bound+1e-9)).sum()),
    "threshold_comparison":out,"illustrative_city_triangle_budget":city,
    "illustrative_atlas_payload":atlas},indent=2))
