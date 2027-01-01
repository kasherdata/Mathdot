import json, numpy as np
d=json.load(open("native.json"))
families={}
counts={"nearest_worse_bitangent":0,"nearest_worse_orth":0,"nearest_worse_spectral":0,"strict_changed":0,"strict_better_than_independent_spectral":0,"sign_mismatch":0}
def normalize(x):
    return x/np.linalg.norm(x,axis=-1,keepdims=True)
for f in d["frames"]:
    n,t=np.array(f["n"]),np.array(f["t"])
    s=f["s"]
    n,t=normalize(n),normalize(t)
    b=normalize(np.cross(n,t))*s
    ref=np.stack([n,t,b],axis=1)
    rows=d["samples"][f["start"]:f["start"]+f["nn"]*f["tt"]]
    ns=normalize(np.array([r[0] for r in rows]))
    ts=normalize(np.array([r[1] for r in rows]))
    bs=normalize(np.cross(ns,ts))*s
    mats=np.stack([ns,ts,bs],axis=2)
    err=mats-ref
    norm=np.linalg.norm(err,axis=1)
    ort=np.abs(np.sum(ns*ts,axis=1))
    spectral=np.linalg.svd(err,compute_uv=False)[:,0]
    sign=np.array([r[2] for r in rows])==s
    counts["sign_mismatch"]+=int(np.sum(~sign))
    independent=np.argmin(np.where(sign,np.sum(norm[:,:2]**2,axis=1),np.inf))
    assert sign[0]
    good=sign & np.all(norm<=norm[0],axis=1) & (ort<=ort[0]) & (spectral<=spectral[0])
    strict=np.argmin(np.where(good,spectral,np.inf))
    counts["nearest_worse_bitangent"]+=int(norm[independent,2]>norm[0,2])
    counts["nearest_worse_orth"]+=int(ort[independent]>ort[0])
    counts["nearest_worse_spectral"]+=int(spectral[independent]>spectral[0])
    counts["strict_changed"]+=int(strict!=0)
    counts["strict_better_than_independent_spectral"]+=int(spectral[strict]<spectral[independent])
    assert good[strict]
    rows2=np.column_stack([norm,ort,spectral])[[0,independent,strict]]
    families.setdefault(f["group"],[]).append(rows2)
    families.setdefault("all",[]).append(rows2)
print(counts)
for k,rows in families.items():
    a=np.array(rows)
    print(k,len(rows))
    print("RMS n,t,b,orth,spectral degrees-equivalent (not exact angular):")
    print(np.sqrt(np.mean(a*a,axis=0))*180/np.pi)
    print("max:")
    print(a.max(axis=0)*180/np.pi)
