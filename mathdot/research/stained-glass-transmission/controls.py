# CPU held-out fixed receiver motion and broad source costs. Original deterministic witness.
import numpy as np,json
from witness import partition,grid,metrics
rng=np.random.default_rng(771)
P=np.c_[rng.uniform(-3.5,3.5,96),np.zeros(96),rng.uniform(.0,3.4,96)]
N=np.tile([0.,1.,0.],(len(P),1))
out={}
for h in [.052,.18,.32]:
    A=(h,h)
    work=[];truth=[];all={k:[] for k in ["joint","map8","map16","direct16","separate"]}
    for frame in range(16):
        C=(.08+.22*np.sin(frame*.32),.90+.12*np.cos(frame*.28))
        r,_,_=partition(P,N,C,A,8)
        j,w,_=partition(P,N,C,A,2)
        truth.append(r);work.extend(w.tolist());all["joint"].append(j)
        all["map8"].append(grid(P,N,C,A,8,"map",512))
        all["map16"].append(grid(P,N,C,A,16,"map",512))
        all["direct16"].append(grid(P,N,C,A,16))
        all["separate"].append(grid(P,N,C,A,16,"separate"))
    ref=np.asarray(truth)
    out[str(h)]={"queries":int(ref.size/3),"work":{"mean":float(np.mean(work)),"p95":float(np.quantile(work,.95)),"max":int(np.max(work))},"methods":{k:{"spatial":metrics(np.asarray(a),ref),"temporal":metrics(np.diff(np.asarray(a),axis=0),np.diff(ref,axis=0))} for k,a in all.items()}}
# Two perfectly anticorrelated half-sheet states, not a real scene: positive power average is zero,
# product of their independently averaged RGB transmissions is .25 per channel.
a=np.array([[1.,1.,1.],[0.,0.,0.]])
b=1-a
out["adversarial"]={"exact_average":(a*b).mean(0).tolist(),"wrong_independent_product":(a.mean(0)*b.mean(0)).tolist()}
print(json.dumps(out,indent=2))
