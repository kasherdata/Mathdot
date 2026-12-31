#!/usr/bin/env python3
"""Independent readback verifier; no shader reimplementation in oracle."""
import math, pathlib, json, struct
ROOT=pathlib.Path(__file__).resolve().parent
M=json.loads((ROOT/"manifest.json").read_text())
Q=M["queries"];C=M["cases"];P=320;W=5
cb=(ROOT/"cases.bin").read_bytes();qb=(ROOT/"queries.bin").read_bytes()
rb=(ROOT/"oracle.bin").read_bytes()
bs=[(ROOT/f"out{i}.bin").read_bytes() for i in range(3)]
assert C==772 and Q==247040 and len(cb)==C*48 and len(qb)==Q*16 and len(rb)==Q*8 and all(len(b)==Q*8 for b in bs)
cases=list(struct.iter_unpack("<8f4I",cb))
ref=[x[0] for x in struct.iter_unpack("<d",rb)]
values=[list(struct.iter_unpack("<ff",b)) for b in bs]
errors=[]
class Stats:
    def __init__(self):self.n=self.nt=0;self.s=self.st=self.mx=0.0
    def add(self,e,old=None):
        self.n+=1;self.s+=e*e;self.mx=max(self.mx,abs(e))
        if old is not None:self.nt+=1;self.st+=(e-old)**2
    def result(self):return {"n":self.n,"nt":self.nt,"rmse":math.sqrt(self.s/max(1,self.n)),"motion":math.sqrt(self.st/max(1,self.nt)),"max":self.mx}
stats=[[[Stats() for _ in range(3)] for _ in range(W)] for _ in range(12)]
total=[[Stats() for _ in range(3)] for _ in range(W)]
accepted=[[0]*W for _ in range(12)]
invalid=untagged=tagged=refused=0
for i,(ci,rho,phi,wi) in enumerate(struct.iter_unpack("<IffI",qb)):
    assert ci==i//P and wi==i%W and math.isfinite(rho) and math.isfinite(phi)
    tag,fi,clip,frame=cases[ci][8:]
    v=[a[i] for a in values]
    for x,a in v:assert math.isfinite(x) and 0<=x<=1 and a in (0,1)
    assert v[0][1]==0
    if not tag:
        assert bs[0][i*8:i*8+8]==bs[1][i*8:i*8+8],("complex parity",i)
        untagged+=1
    else:
        assert bs[1][i*8:i*8+8]==bs[2][i*8:i*8+8],("tag/AR parity",i)
        if v[1][1]==0:
            assert bs[0][i*8:i*8+8]==bs[1][i*8:i*8+8],("guard parity",i)
            refused+=1
        tagged+=1
    if fi==12:
        assert ref[i]==-1 and v[1][1]==0 and v[2][1]==0
        invalid+=1;errors.append(None);continue
    assert 0<=ref[i]<=1
    es=[x-ref[i] for x,_ in v]
    accepted[fi][wi]+=int(v[1][1])
    prior=errors[i-P] if frame>0 else None
    errors.append(es)
    for mode,e in enumerate(es):
        old=prior[mode] if prior is not None else None
        stats[fi][wi][mode].add(e,old)
        if fi<10:total[wi][mode].add(e,old)
family=[]
for fi,name in enumerate(M["families"][:12]):
    family.append({"family":name,"widths":[{"rho":M["widths"][w],"accepted":accepted[fi][w],"methods":[s.result() for s in stats[fi][w]]} for w in range(W)]})
combined=[{"rho":M["widths"][w],"methods":[s.result() for s in total[w]]} for w in range(W)]
violations=[]
for fi in (0,9,10):
    for w in range(W):
        a,b=[stats[fi][w][mode].result() for mode in (0,1)]
        for key in ("rmse","motion"):
            if b[key]>a[key]+1e-6:
                violations.append([M["families"][fi],M["widths"][w],key,a[key],b[key]])
        if accepted[fi][w]==0:violations.append([M["families"][fi],M["widths"][w],"no rational acceptance"])
a,b=combined[3]["methods"][:2]
ratios={k:b[k]/max(a[k],1e-30) for k in ("rmse","motion","max")}
if ratios["rmse"]>.85 or ratios["motion"]>.85 or ratios["max"]>1.0:
    violations.append(["primary rho=.995 aggregate",ratios])
assert invalid==1280 and tagged==62720 and untagged==184320
result={"methods":["Fourier4","authored tag","pure AR4 stress"],"combined_primary":combined,"family":family,"parity":{"invalid":invalid,"tagged":tagged,"complex":untagged,"tagged_refused":refused},"rho995_primary_ratios":ratios,"violations":violations,"passes":not violations}
(ROOT/"verification.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({"passes":not violations,"ratios":ratios,"parity":result["parity"],"violations":violations}))
raise SystemExit(1 if violations else 0)
