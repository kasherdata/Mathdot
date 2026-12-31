# Fixed-view temporal stability controls and broader source, CPU only.
import sys,json,numpy as np
from witness import camera,run,metric
O,D,L,N,P,K=camera(1)
rng=np.random.default_rng(147)
ids=rng.choice(np.where((K==0)|(K==2)|(K==3))[0],96,replace=False)
D,L,N=D[ids],L[ids],N[ids]
res={}
for half in [.052,.20]:
    ref=[];out={k:[] for k in ["analytic8","march16","march32"]};work=[]
    for f in range(12):
        c=(.17+.20*np.sin(f*.28),.92+.08*np.cos(f*.32))
        a,_,_=run(O,D,L,N,c,(half,half),24,0,0,.065,.052,.55)
        ref.append(a)
        for name,n,s in [("analytic8",8,0),("march16",8,16),("march32",8,32)]:
            x,_,w=run(O,D,L,N,c,(half,half),n,s,0,.065,.052,.55);out[name].append(x)
            if name=="analytic8":work.extend(w.tolist())
    R=np.asarray(ref)
    res[str(half)]={"rays":len(D)*12,"analytic_work":{"mean":float(np.mean(work)),"p95":float(np.quantile(work,.95)),"max":int(np.max(work))},"methods":{k:{"spatial":metric(np.asarray(v),R),"temporal":metric(np.diff(np.asarray(v),axis=0),np.diff(R,axis=0))} for k,v in out.items()}}
print(json.dumps(res,indent=2))
