# Held-out source/material refusal and global interpolation bounds. Original CPU controls.
import numpy as np,json,time
import spectral as s
rng=np.random.default_rng(322)
out={}
for n in [9,17,33]:
    tab,dq,dm=s.table(n);half=tab.astype(np.float16).astype(float)
    B=dq[:,:-1,:-1]*(1.4/(n-1))**2/8+dm[:,:-1,:-1]*(7/(n-1))**2/8
    E=np.abs(half-tab)
    Q=np.maximum.reduce([E[:,di:di+n-1,dj:dj+n-1] for di,dj in [(0,0),(1,0),(0,1),(1,1)]])
    # Explicit model of sample fractional coordinate error <= 1/256 per axis, not hardware spec.
    dx=np.maximum(abs(half[:,1:,:-1]-half[:,:-1,:-1]),abs(half[:,1:,1:]-half[:,:-1,1:]))
    dy=np.maximum(abs(half[:,:-1,1:]-half[:,:-1,:-1]),abs(half[:,1:,1:]-half[:,1:,:-1]))
    G=(dx+dy)/256
    out["global"+str(n)]={"cells_channels":int(B.size),"global_raw_bound":float(B.max()),"global_half_bound":float((B+Q).max()),"modeled_fractional_bound":float((B+Q+G).max()),"all_cells_.001_half":bool(np.max(B+Q)<=.001),"all_cells_.001_fractional_model":bool(np.max(B+Q+G)<=.001)}
# Same optical spectra, unsupported source family and independently slanted panes.
n=4096;a=rng.integers(1,10,n);b=rng.integers(1,10,n);q=rng.uniform(1,2.4,n);m=rng.uniform(1,8,n);p=s.INDEX[a,b]
tab,_,_=s.table(33);nom=s.lookup(tab.astype(np.float16),p,q,m)
ref=s.xyz_dense(p,q,m)
altK=s.K+.10*np.exp(-.5*((s.wl-475)/12)**2)+.20*np.exp(-.5*((s.wl-610)/9)**2)
off=np.exp(-q[:,None]*s.PT[p]-m[:,None]*altK)@s.W
q2=rng.uniform(1,2.4,n)
off_angle=np.exp(-q[:,None]*s.TAU[:,a].T-q2[:,None]*s.TAU[:,b].T-m[:,None]*s.K)@s.W
def metric(a,b):return {"XYZ_RMS":float(np.sqrt(np.mean((a-b)**2))),"XYZ_max":float(np.max(abs(a-b))),"relative_L2":float(np.linalg.norm(a-b)/np.linalg.norm(b))}
out["domain"]={"valid":metric(nom,ref),"unknown_solar_absorption":metric(nom,off),"independent_pane_angles":metric(nom,off_angle),"status":"refuse mismatched source spectral family or unequal pane angles; no reconstruction"}
# Cost proxy: CPU vectorized all 200k positive path queries. Separate table setup not hidden.
n=200000;p=rng.integers(0,len(s.PAIRS),n);q=rng.uniform(1,2.4,n);m=rng.uniform(1,8,n);tab17=s.table(17)[0].astype(np.float16);band9=s.bands(9,"bands");band15=s.bands(15,"bands")
runs={"LUT17":[],"bands9":[],"bands15":[]};checks={}
for rep in range(6):
    for name,func in [("LUT17",lambda:s.lookup(tab17,p,q,m)),("bands9",lambda:band9(p,q,m)),("bands15",lambda:band15(p,q,m))][::(1 if rep%2==0 else -1)]:
        t=time.perf_counter();z=func();runs[name].append(time.perf_counter()-t);checks[name]=float(z.sum())
out["cpu"]={"queries":n,"median_after_warmup_seconds":{k:float(np.median(v[1:])) for k,v in runs.items()},"checksums":checks}
print(json.dumps(out,indent=2))
