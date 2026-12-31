#!/usr/bin/env python3
"""Create only original synthetic GLBs/manifest pairs for the exact orientation lab."""
import argparse
import copy
import json
import math
import struct
from pathlib import Path

def pad(b,c=b"\x00"):
    return b+c*((-len(b))%4)

def pack_glb(doc,raw):
    doc=copy.deepcopy(doc)
    if doc.get("buffers") and "uri" not in doc["buffers"][0]:
        doc["buffers"][0]["byteLength"]=len(raw)
    j=pad(json.dumps(doc,separators=(",",":")).encode(),b" ")
    b=pad(raw)
    total=12+8+len(j)+8+len(b)
    return struct.pack("<4sII",b"glTF",2,total)+struct.pack("<II",len(j),0x4E4F534A)+j+struct.pack("<II",len(b),0x004E4942)+b

def make(base,full_poses=(),indices=(0,1,2),stride=None):
    raw=bytearray()
    views=[];acc=[]
    def add_pos(P):
        nonlocal raw
        raw.extend(b"\x00"*((-len(raw))%4))
        start=len(raw)
        for p in P:
            raw.extend(struct.pack("<3f",*p))
            if stride:raw.extend(b"\x00"*(stride-12))
        v={"buffer":0,"byteOffset":start,"byteLength":len(raw)-start}
        if stride:v["byteStride"]=stride
        views.append(v);a={"bufferView":len(views)-1,"componentType":5126,"count":len(P),"type":"VEC3"}
        rounded=[struct.unpack("<3f",struct.pack("<3f",*p)) for p in P]
        if all(math.isfinite(x) for p in rounded for x in p):
            a["min"]=[min(p[j] for p in rounded) for j in range(3)]
            a["max"]=[max(p[j] for p in rounded) for j in range(3)]
        acc.append(a)
        return len(acc)-1
    b=add_pos(base)
    targets=[]
    for shape in full_poses:
        delta=[tuple(x-y for x,y in zip(p,q)) for p,q in zip(shape,base)]
        targets.append({"POSITION":add_pos(delta)})
    prim={"mode":4,"attributes":{"POSITION":b}}
    if targets:prim["targets"]=targets
    if indices is not None:
        raw.extend(b"\x00"*((-len(raw))%4));start=len(raw)
        raw.extend(struct.pack("<"+"H"*len(indices),*indices))
        views.append({"buffer":0,"byteOffset":start,"byteLength":len(raw)-start})
        acc.append({"bufferView":len(views)-1,"componentType":5123,"count":len(indices),"type":"SCALAR"})
        prim["indices"]=len(acc)-1
    doc={"asset":{"version":"2.0"},"buffers":[{"byteLength":len(raw)}],
         "bufferViews":views,"accessors":acc,"meshes":[{"primitives":[prim]}],
         "nodes":[{"mesh":0}],"scenes":[{"nodes":[0]}],"scene":0}
    return doc,bytes(raw)

def shape(x,y,h=0):
    return [(0,0,0),(x+h,y,0),(-y,x-h,0)]

def manifest(n):
    return {"mesh":0,"primitive":0,"reference_pose":0,
            "poses":[["0"]*n]+[["1" if j==i else "0" for j in range(n)] for i in range(n)]}

def cases():
    base=shape(10000,0,1)
    H,HB=make(base,[shape(-10000,10000,1),shape(-10000,-11000,1)])
    hman=manifest(2)
    many=copy.deepcopy(hman);many["poses"]=[hman["poses"][i%3] for i in range(64)]
    M,MB=make(shape(10,0),[shape(11,1),shape(9,-1)],stride=16)
    Z,ZB=make(shape(20,0),[shape(-10,20),shape(-10,-20)])
    R,RB=make([(0,0,0),(1,0,0),(0,1,0)],[[(0,0,0),(1,0,0),(0,0,1)]],indices=None)
    D,DB=make([(0,0,0),(1,0,0),(2,0,0)],[])
    S,SB=make([(0,0,0),(2**-149,0,0),(0,2**-149,0)],[])
    L,LB=make([(1e20,1e20,0),(1e20+1,1e20,0),(1e20,1e20+1,0)],[])
    N,NB=make([(0,0,0),(float("inf"),0,0),(0,1,0)],[])
    I,IB=make(shape(1,0),[],indices=(0,1,4))
    def edit(doc,fn):
        d=copy.deepcopy(doc);fn(d);return d
    external=edit(H,lambda d:d["buffers"][0].update(uri="not-read.bin"))
    sparse=edit(H,lambda d:d["accessors"][0].update(sparse={"count":1}))
    compressed=edit(H,lambda d:d["meshes"][0]["primitives"][0].update(extensions={"KHR_draco_mesh_compression":{}}))
    bad_access=edit(H,lambda d:d["accessors"][0].update(byteOffset=12))
    bad_view=edit(H,lambda d:d["bufferViews"][0].update(byteLength=2**30))
    bad_count=edit(H,lambda d:d["accessors"][1].update(count=2))
    required=edit(H,lambda d:d.update(extensionsRequired=["EXT_meshopt_compression"]))
    need_position=edit(H,lambda d:d["meshes"][0]["primitives"][0]["targets"][0].clear())
    missing_pos=edit(H,lambda d:d["meshes"][0]["primitives"][0]["attributes"].clear())
    # result type is the expected category, 'reject' is unsupported input.
    return {
        "hidden": (pack_glb(H,HB),hman,"projected_nonpositive"),
        "hidden64": (pack_glb(H,HB),many,"projected_nonpositive"),
        "mild_stride": (pack_glb(M,MB),manifest(2),"projected_positive"),
        "dyadic_weights": (pack_glb(M,MB),{**manifest(2),"poses":[["0","0"],["1/2","1/4"],["1/4","1/2"]]},"projected_positive"),
        "tangent_zero": (pack_glb(Z,ZB),manifest(2),"projected_nonpositive"),
        "rotation_projection_only": (pack_glb(R,RB),manifest(1),"projected_nonpositive"),
        "degenerate": (pack_glb(D,DB),manifest(0),"unknown"),
        "tiny_subnormal": (pack_glb(S,SB),manifest(0),"projected_positive"),
        "lost_input_precision": (pack_glb(L,LB),manifest(0),"unknown"),
        "nonfinite": (pack_glb(N,NB),manifest(0),"reject"),
        "bad_indices": (pack_glb(I,IB),manifest(0),"reject"),
        "external": (pack_glb(external,HB),hman,"reject"),
        "sparse": (pack_glb(sparse,HB),hman,"reject"),
        "compression": (pack_glb(compressed,HB),hman,"reject"),
        "bad_access": (pack_glb(bad_access,HB),hman,"reject"),
        "bad_view": (pack_glb(bad_view,HB),hman,"reject"),
        "target_count": (pack_glb(bad_count,HB),hman,"reject"),
        "required_extension": (pack_glb(required,HB),hman,"reject"),
        "used_target_without_position": (pack_glb(need_position,HB),hman,"reject"),
        "missing_position": (pack_glb(missing_pos,HB),hman,"reject"),
        "truncated": (pack_glb(H,HB)[:-1],hman,"reject"),
        "decimal_weight": (pack_glb(H,HB),{**hman,"poses":[[0.1,0],[1,0],[0,1]]},"reject"),
        "nondyadic_weight": (pack_glb(H,HB),{**hman,"poses":[["1/3",0],[1,0],[0,1]]},"reject")
    }

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",required=True)
    a=p.parse_args()
    out=Path(a.directory);out.mkdir(parents=False,exist_ok=False)
    for name,(glb,man,expected) in cases().items():
        (out/(name+".glb")).write_bytes(glb)
        (out/(name+".json")).write_text(json.dumps(man,indent=2)+"\n",encoding="utf-8")
    (out/"expected.json").write_text(json.dumps({name:row[2] for name,row in cases().items()},indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
