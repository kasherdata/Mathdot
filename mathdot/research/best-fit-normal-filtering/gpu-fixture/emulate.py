"""Independent F32 coordinate and ideal UNORM filtering oracle. No GPU."""
import json,numpy as np
from pathlib import Path
f=json.loads(Path('fixture.json').read_text())
W,H=f['size']; size=np.array([W,H],np.float32)
textures=np.array([np.frombuffer(bytes.fromhex(s),np.uint8).reshape(H,W,4) for s in f['normal_hex']])
off=np.array([[0,0],[-1,0],[1,0],[0,-1],[0,1]],np.float32)
corners=np.array([[0,0],[1,0],[0,1],[1,1]])
def extract(layer,p):
    x,y=np.clip(p,[0,0],[W-1,H-1])
    rgb=textures[layer,y,x,:3].astype(np.float64)/255*2-1
    label= int(x<W/2) if layer==2 else (x//3+y//3)&1 if layer==3 else 0
    return rgb,label
def blend(v,w):
    x,y=w
    return (v[0]*(1-x)+v[1]*x)*(1-y)+(v[2]*(1-x)+v[3]*x)*y
def unit(v):return v/np.linalg.norm(v)
def score(q,v):return np.dot(q,unit(v)) if np.linalg.norm(v)>=.05 else -2.
stats={}; n=accepted=0; mx=0.; mismatch=0; wrong=0
for i,q in enumerate(f['queries']):
    uv=np.array(q['uv'],np.float32); step=np.array(q['step'],np.float32); layer=q['layer']; query=np.array(q['query'])
    pix=uv*size-np.float32(.5); base=np.floor(pix).astype(int); fw=pix-base
    px=(uv+off*step)*size-np.float32(.5); cells=np.floor(px).astype(int); weights=px-cells
    tol=4*np.finfo(np.float32).eps*max(size)
    guard=np.all(np.abs(step*size-1)<=2*np.finfo(np.float32).eps) and np.all(fw>tol) and np.all(fw<1-tol) and np.all(cells==base+off)
    shared={tuple(p):extract(layer,p) for p in {tuple(map(int,p)) for c in cells for p in c+corners}} if guard else {}
    if guard: assert len(shared)==12
    if i%64==63: assert not guard
    raw=[]; chosen=[]; ind=[]; count=0
    for cell,w in zip(cells,weights):
        samples=[extract(layer,p) for p in cell+corners]
        rgb=np.array([v for v,_ in samples]); labels=[l for _,l in samples]
        normals=np.array([unit(v) for v in rgb])
        a=blend(normals,w); rv=score(query,blend(rgb,w)); raw.append(rv)
        coherent=len(set(labels))==1 and np.min(normals@normals.T)>=.5 and np.linalg.norm(a)>=.05
        ind.append(score(query,a) if guard and coherent else rv)
        if guard and coherent:
            b=blend(np.array([unit(shared[tuple(p)][0]) for p in cell+corners]),w)
            mx=max(mx,np.linalg.norm(a-b));chosen.append(score(query,b));count+=1
        else:chosen.append(rv)
    n+=guard;accepted+=count
    rr=int(np.argmax(raw)); cc=int(np.argmax(chosen)); ii=int(np.argmax(ind)); mismatch+=cc!=ii
    assert guard or rr==cc
    s=stats.setdefault(layer,dict(queries=0,guarded=0,accepted=0,raw_matches=0,chosen_matches=0,raw_regret=0.,chosen_regret=0.))
    s['queries']+=1;s['guarded']+=int(guard);s['accepted']+=count;s['raw_matches']+=rr==q['truth'];s['chosen_matches']+=cc==q['truth'];s['raw_regret']+=q['scores'][q['truth']]-q['scores'][rr];s['chosen_regret']+=q['scores'][q['truth']]-q['scores'][cc]
assert n>=200 and accepted>400 and mx<2e-6 and mismatch==0
print(json.dumps(dict(guarded=int(n),accepted=accepted,shared_max=mx,shared_selection_mismatch=mismatch,families=stats),indent=2))
