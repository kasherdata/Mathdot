# Original CPU motion, cost, source mapping and guard controls.
import numpy as np,json,time
from witness import *
configure(1);S=src(1);rng=np.random.default_rng(388)
P,N,A=mirror(32);ids=rng.integers(0,len(P),4096);p=P[ids];n=N[ids]
L=np.c_[rng.uniform(S[0],S[3],len(ids)),rng.uniform(S[1],S[4],len(ids)),np.full(len(ids),S[2])]
s=L-p;r=2*np.sum(s*n,axis=1)[:,None]*n-s
wall=p+r*((WALL-p[:,2])/r[:,2])[:,None]
v=wall-p;back=2*np.sum(v*n,axis=1)[:,None]*n-v
recovered=p+back*((S[2]-p[:,2])/back[:,2])[:,None]
out={"inverse":{"cases":len(ids),"max_position_error":float(np.max(np.abs(recovered-L)))}}
# Exact convex quadrilaterals from each mirror point, sampled forward source must lie within.
corner=np.array([[S[0],S[1],S[2]],[S[3],S[1],S[2]],[S[3],S[4],S[2]],[S[0],S[4],S[2]]])
sv=corner[None,:,:]-p[:,None,:];rr=2*np.sum(sv*n[:,None,:],axis=-1)[...,None]*n[:,None,:]-sv
quad=p[:,None,:]+rr*((WALL-p[:,None,2])/rr[...,2])[...,None]
a=quad[...,:2];b=np.roll(a,-1,axis=1);v=b-a;w=wall[:,None,:2]-a
cross=v[...,0]*w[...,1]-v[...,1]*w[...,0]
out["inverse"]["quad_outside"]=int(np.count_nonzero((np.min(cross,axis=1)<-1e-9)&(np.max(cross,axis=1)>1e-9)))
# Equal-mirror-count CPU timings, no GPU inference. Vary source aperture.
for scale in [1,3,6]:
    sp=S.copy();mid=(S[[0,1]]+S[[3,4]])/2;half=(S[[3,4]]-S[[0,1]])/2*scale
    sp[[0,1]]=mid-half;sp[[3,4]]=mid+half
    ref,_=aperture(96,sp)
    timings={"aperture":[],"photon16":[]};rec={}
    for _ in range(4):
        for name,func in [("aperture",lambda:aperture(32,sp)),("photon16",lambda:photons(32,16,sp,True))]:
            t=time.perf_counter();a,st=func();elapsed=time.perf_counter()-t
            timings[name].append(elapsed);rec[name]={"metrics":metrics(a,ref),"stats":st}
    out["scale"+str(scale)]={"after_warmup_median_seconds":{k:float(np.median(v[1:])) for k,v in timings.items()},"receipts":rec}
# moving source, fixed wall map reference dense-aperture; no screen reprojection needed.
rr=[];aa=[];pp=[]
for f in range(8):
    s=S.copy();s[[0,3]]+=.11*np.sin(f*.45);s[[1,4]]+=.07*np.cos(f*.41)
    rr.append(aperture(96,s)[0]);aa.append(aperture(32,s)[0]);pp.append(photons(32,16,s,True)[0])
R=np.asarray(rr);A0=np.asarray(aa);P0=np.asarray(pp)
def err(a,b):
    return {"rms":float(np.sqrt(np.mean((a-b)**2))),"relative_L2":float(np.linalg.norm(a-b)/np.linalg.norm(b))}
out["motion"]={"frames":8,"aperture32_spatial":err(A0,R),"photon16_spatial":err(P0,R),"aperture32_temporal":err(np.diff(A0,axis=0),np.diff(R,axis=0)),"photon16_temporal":err(np.diff(P0,axis=0),np.diff(R,axis=0))}
# Unsupported grazing/near-graph source: must refuse, not silent zeros.
bad=np.array([1.5,1.2,1.45,1.8,1.5]);_,st=aperture(32,bad);out["grazing_negative"]=st
print(json.dumps(out,indent=2))
