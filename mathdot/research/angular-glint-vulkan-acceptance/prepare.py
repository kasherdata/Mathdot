#!/usr/bin/env python3
"""Independent FP64 angular oracle and FP32 moment/query fixtures."""
import math, struct, pathlib, json
ROOT=pathlib.Path(__file__).resolve().parent
T=2*math.pi
N,Q,FRAMES,CLIPS=210,64,16,4
WIDTHS=[.8,.95,.99,.995,.998]
FAMILIES=["clean2","wide2","woven","swirl","comb5","comb6","comb7","rare","asym6","microjitter","coincident2","almost_comb5"]
TAGGED={"clean2","microjitter","coincident2"}
seed=192837465
def rng():
    global seed
    seed=(1664525*seed+1013904223)&0xffffffff
    return seed/4294967296
def f32(v):return struct.unpack("<f",struct.pack("<f",v))[0]
def angles(family,phase,span,offset,q0,anchors,s):
    out=[]
    for i in range(N):
        u=(i+.5)/N
        v=offset+u*.78+s*.34
        t=phase+.45*s
        w=.03+.94*s
        if family=="clean2":a=t+(-span if u<w else span)
        elif family=="wide2":a=t+(-span if u<w else span)+.22*span*math.sin(3*T*v)
        elif family=="woven":a=t+span*math.sin(T*v)+.6*math.sin(3*T*v+q0)
        elif family=="swirl":a=t+span*math.sin(T*(v+v*v*5))
        elif family in ("comb5","comb6","comb7"):k=int(family[-1]);a=t+(i*k//N)*T/k
        elif family=="rare":a=t+(span*1.3 if v%1<.06+.08*s else .12*span*math.sin(1.5*T*v))
        elif family=="asym6":a=t+anchors[int((v%1)*6)]+.04*math.sin(6*T*v)
        elif family=="microjitter":a=t+.0008*span*math.sin(3.5*T*v)
        elif family=="coincident2":a=t+(-1 if u<w else 1)*.0001*(1.0+span)
        elif family=="almost_comb5":a=t+(i*5//N)*T/5+.015*math.sin(2*T*v)
        else:raise ValueError(family)
        out.append(a)
    return out
def emit():
    cases=bytearray();queries=bytearray();oracle=bytearray();count=0
    widths=list(map(f32,WIDTHS))
    def case(family,clip,frame,a,mom=None):
        nonlocal count
        tag=int(FAMILIES[family] in TAGGED) if family<len(FAMILIES) else 1
        if mom is None:
            mom=[]
            for k in range(1,5):
                mom.extend([math.fsum(math.cos(k*x) for x in a)/N,math.fsum(math.sin(k*x) for x in a)/N])
        cases.extend(struct.pack("<8f4I",*mom,tag,family,clip,frame))
        for q in range(Q):
            phi=f32(T*(q+.371)/Q+.33*(frame+.5)/FRAMES)
            # Direct positive sum with stable sine half-angle; never uses moments/AR.
            ds=None if a is None else [4*math.sin((x-phi)*.5)**2 for x in a]
            for wi,r in enumerate(widths):
                queries.extend(struct.pack("<IffI",count,r,phi,wi))
                if ds is None:ref=-1.0
                else:
                    den=(1-r)**2
                    ref=math.fsum(den/(den+r*d) for d in ds)/N
                oracle.extend(struct.pack("<d",ref))
        count+=1
    for fi,family in enumerate(FAMILIES):
        for clip in range(CLIPS):
            phase=T*rng();span=.12+2.5*rng();offset=rng();q0=rng()
            anchors=[T*rng() for _ in range(6)]
            for frame in range(FRAMES):
                case(fi,clip,frame,angles(family,phase,span,offset,q0,anchors,(frame+.5)/FRAMES))
    for i,m in enumerate([
        [1.2,0,0,0,0,0,0,0],
        [.9,0,-.9,0,0,0,0,0],
        [0,0,0,1.1,0,0,0,0],
        [0,0,0,0,1.15,0,0,0],
    ]):case(len(FAMILIES),i,0,None,m)
    assert count==772 and len(queries)==count*Q*len(WIDTHS)*16
    for name,data in [("cases.bin",cases),("queries.bin",queries),("oracle.bin",oracle)]:
        (ROOT/name).write_bytes(data)
    (ROOT/"manifest.json").write_text(json.dumps({"cases":count,"queries":count*Q*len(WIDTHS),"families":FAMILIES+["invalid"],"tagged":sorted(TAGGED),"widths":WIDTHS,"actual_widths_FP32":widths,"clips":CLIPS,"frames":FRAMES,"directions":Q,"oracle_sample_count":N,"primary_family_count":10},indent=2)+"\n")
if __name__=="__main__":emit()
